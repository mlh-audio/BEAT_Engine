# Compare the draft H1/H2 kernel with the production pair kernel on the CPU, without Metal.
#
#   julia -t auto --project=src/beat_engine/julia_local docs/metal-umbau/entwurf-h1-h2/check_prototype_cpu.jl
#
# Runs every regular pair and mirror image of sample_quarter.msh (:xy, six-point rule) through both
# kernels and compares the gathered N x N matrix and the right-hand-side coefficients, in Float32 and
# with the same source evaluated in Float64. sin, cos and 1/sqrt are Julia's, not Metal's fast versions,
# so this checks the algebra and its rounding, not the GPU result. Singular pairs are left out.

using LinearAlgebra
using StaticArrays

const REPO = normpath(joinpath(@__DIR__, "..", "..", ".."))
const SOURCES = joinpath(REPO, "src", "beat_engine", "julia_local", "src")
const MESH = joinpath(REPO, "src", "beat_engine", "julia_local", "test_meshes", "sample_quarter.msh")
const SPEED_OF_SOUND = 343.0
const SIGNS = ((1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1))
const RULE = (
    0.445948490915965, 0.091576213509771, 0.108103018168070, 0.445948490915965, 0.816847572980459, 0.091576213509771,
    0.445948490915965, 0.091576213509771, 0.445948490915965, 0.108103018168070, 0.091576213509771, 0.816847572980459,
    0.111690794839005, 0.054975871827661, 0.111690794839005, 0.111690794839005, 0.054975871827661, 0.054975871827661,
)

function function_source(file, name)
    text = read(joinpath(SOURCES, file), String)
    start = first(findfirst(Regex("(@inline )?function " * name * "\\("), text))
    return text[start:last(findnext("\nend\n", text, start))]
end

function kernel_source(::Type{T}) where {T}
    packed = read(joinpath(SOURCES, "BeatEngineMetalPackedPairs.jl"), String)
    fused = read(joinpath(SOURCES, "BeatEngineMetalFusedKernels.jl"), String)
    text = join((
        "@inline _metal_fast_cos(x) = cos(x)",
        "@inline _metal_fast_sin(x) = sin(x)",
        "@inline _metal_fast_rsqrt(x) = inv(sqrt(x))",
        "const _METAL_FUSED_COMPONENTS = 24",
        function_source("BeatEngineMetalRegularKernels.jl", "_metal_faces_are_adjacent"),
        function_source("BeatEngineMetalRegularKernels.jl", "_metal_find_pair"),
        function_source("BeatEngineMetalPairKernels.jl", "_metal_pair_is_skipped"),
        function_source("BeatEngineMetalGatherKernels.jl", "_metal_store_block!"),
        packed[first(findfirst("@inline _metal_rule_xi", packed)):end],
        fused[1:first(findfirst("# Fused singular blocks with a load diet", fused))-1],
        read(joinpath(@__DIR__, "prototype_kernels.jl"), String),
    ), "\n")
    # The grid position becomes the first kernel argument.
    text = replace(text, "thread_position_in_grid_2d()" => "GRID", r"blocks_kernel!\(\s*blocks," => "blocks_kernel!(GRID, blocks,")
    T === Float64 || return text
    return replace(text, "Float32" => "Float64", r"(\d)f0" => s"\1e0")
end

module Kernels32
using StaticArrays
end
module Kernels64
using StaticArrays
end
Base.include_string(Kernels32, kernel_source(Float32), "kernels32")
Base.include_string(Kernels64, kernel_source(Float64), "kernels64")

function read_mesh(path)
    lines = readlines(path)
    first_node = findfirst(==("\$Nodes"), lines) + 1
    nodes = [parse.(Float64, split(lines[first_node+i])[2:4]) ./ 1000 for i in 1:parse(Int, lines[first_node])]
    first_element = findfirst(==("\$Elements"), lines) + 1
    faces = NTuple{3,Int}[]
    for i in 1:parse(Int, lines[first_element])
        fields = parse.(Int, split(lines[first_element+i]))
        fields[2] == 2 && push!(faces, Tuple(fields[end-2:end]))
    end
    return nodes, faces
end

float4(::Type{T}, v) where {T} = (VecElement(T(v[1])), VecElement(T(v[2])), VecElement(T(v[3])), VecElement(T(0)))

function packed_geometry(::Type{T}, nodes, faces) where {T}
    points, normals, areas, curls = NTuple{4,VecElement{T}}[], NTuple{4,VecElement{T}}[], T[], NTuple{4,VecElement{T}}[]
    for (a, b, c) in faces
        A, B, C = nodes[a], nodes[b], nodes[c]
        cross_product = cross(B - A, C - A)
        double_area = norm(cross_product)
        push!(areas, double_area / 2)
        push!(normals, float4(T, cross_product / double_area))
        for q in 1:6
            push!(points, float4(T, (1 - RULE[q] - RULE[6+q]) * A + RULE[q] * B + RULE[6+q] * C))
        end
        append!(curls, (float4(T, (C - B) / double_area), float4(T, (A - C) / double_area), float4(T, (B - A) / double_area)))
    end
    return (; points, normals, areas, curls)
end

# Image pairs that share a vertex on the mirror plane; the engine corrects them with singular rules.
function touching_image_pairs(nodes, faces, signs)
    fixed(v) = all(signs[c] == 1 || abs(nodes[v][c]) < 1e-9 for c in 1:3)
    offsets, trials = Int32[1], Int32[]
    for test in faces
        for (index, trial) in enumerate(faces)
            any(v -> v in trial && fixed(v), test) && push!(trials, index)
        end
        push!(offsets, length(trials) + 1)
    end
    return offsets, trials
end

function pair_blocks(run_pair!, ::Type{T}, F, frequency_count) where {T}
    blocks = zeros(T, F * F * 24 * frequency_count)
    Threads.@threads for trial in 1:F
        for test in 1:F
            run_pair!((x=test, y=trial), blocks)
        end
    end
    return blocks
end

function gather(blocks, faces, node_count, offset=0)
    F = length(faces)
    matrix, rhs = zeros(ComplexF64, node_count, node_count), zeros(ComplexF64, node_count, F)
    value(pair, component) = Float64(blocks[pair+(offset+component)*F*F])
    for trial in 1:F, test in 1:F
        pair = test + F * (trial - 1)
        for i in 1:3
            rhs[faces[test][i], trial] += complex(value(pair, 17 + i), value(pair, 20 + i))
            for j in 1:3
                component = i + 3 * (j - 1) - 1
                matrix[faces[test][i], faces[trial][j]] += complex(value(pair, component), value(pair, component + 9))
            end
        end
    end
    return matrix, rhs
end

function setup(kernels, ::Type{T}, nodes, faces) where {T}
    F = Int32(length(faces))
    geometry = packed_geometry(T, nodes, faces)
    face_table = Int32[faces[f][v] for f in 1:F, v in 1:3]
    lists = map(signs -> touching_image_pairs(nodes, faces, signs), SIGNS[2:4])
    offsets, trials = map(first, lists), map(last, lists)
    head = (geometry.points, geometry.normals, geometry.areas, geometry.curls, face_table, Int32.(1:F),
        T[RULE[q+6*(c-1)] for q in 1:6, c in 1:2], T[RULE[12+q] for q in 1:6], F, Int32(1), F, F * F)
    rule = Val(T.(RULE))

    function production(k)
        pair_blocks(T, F, 1) do position, blocks
            for (number, signs) in enumerate(SIGNS)
                list = max(number - 1, 1)
                kernels._metal_fused_pair_blocks_kernel!(position, blocks, head..., k, inv(k), F, rule, Val(6),
                    offsets[list], trials[list], Int32(number > 1), T.(signs)..., T.(prod(signs) .* signs)...,
                    Val(number > 1))
            end
        end
    end
    unrolled(ks...) = pair_blocks(T, F, length(ks)) do position, blocks
        kernels._metal_fused_multi_pair_blocks_kernel!(position, blocks, head..., ks, inv.(ks), F, rule, Val(6),
            offsets, trials, Int32(1), Val(:xy))
    end
    return (; production, unrolled)
end

function main()
    nodes, faces = read_mesh(MESH)
    N = length(nodes)
    single = setup(Kernels32, Float32, nodes, faces)
    double = setup(Kernels64, Float64, nodes, faces)
    relative(a, b) = map((x, y) -> norm(x - y) / norm(y), a, b)
    passed = true
    println("faces $(length(faces)), nodes $N; relative differences as (matrix, right-hand side)")
    for frequency in (1000.0, 8000.0, 16000.0)
        k, k2 = 2pi * frequency / SPEED_OF_SOUND, 2pi * 1.07 * frequency / SPEED_OF_SOUND
        reference = gather(double.production(k), faces, N)
        original = gather(single.production(Float32(k)), faces, N)
        pair = single.unrolled(Float32(k), Float32(k2))
        reference2 = gather(double.production(k2), faces, N)
        rows = (
            "unrolled, Float64 / production, Float64" => relative(gather(double.unrolled(k), faces, N), reference),
            "production, Float32 / Float64" => relative(original, reference),
            "unrolled, Float32 / Float64" => relative(gather(single.unrolled(Float32(k)), faces, N), reference),
            "two frequencies, first, Float32 / Float64" => relative(gather(pair, faces, N), reference),
            "two frequencies, second, Float32 / Float64" => relative(gather(pair, faces, N, 24), reference2),
        )
        println("\n$(Int(frequency)) Hz")
        for (label, difference) in rows
            println("  ", rpad(label, 44), join(string.(round.(difference; sigdigits=2)), "  "))
        end
        passed &= maximum(last(rows[1])) < 1e-12
    end
    passed || error("The draft kernel is not algebraically equal to the production kernel.")
    return nothing
end

main()
