# The Metal Shading Language pair kernel (BeatEngineMetalPairShader.jl), as far as it can be checked
# without a GPU and without Metal.jl. Run on its own or from runtests.jl.
#
# The kernel text is compiled as C++ behind a small stand-in for metal_stdlib and compared with the
# Julia kernel it replaces, run on the CPU. sin, cos and rsqrt are the host's, not Metal's fast
# versions: this checks the algebra, the indexing and the block layout, not the GPU result.
# `scripts/validate_metal_pair_kernel.jl` compares the two kernels on the GPU.

module MetalPairShaderTests

using Libdl, LinearAlgebra, StaticArrays, Test

const SOURCES = joinpath(@__DIR__, "..", "src")

module Shader
include(joinpath(@__DIR__, "..", "src", "BeatEngineMetalPairShader.jl"))
end

# Windows checkouts have CRLF line ends.
source_text(file) = replace(read(joinpath(SOURCES, file), String), "\r\n" => "\n")

function function_source(file, name)
    text = source_text(file)
    start = first(findfirst(Regex("(@inline )?function " * name * "\\("), text))
    return text[start:last(findnext("\nend\n", text, start))]
end

# The production Julia kernel for the CPU: the grid position becomes the first argument.
module JuliaKernel
using StaticArrays
end
let packed = source_text("BeatEngineMetalPackedPairs.jl"),
    fused = source_text("BeatEngineMetalFusedKernels.jl")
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
    ), "\n")
    text = replace(text, "thread_position_in_grid_2d()" => "GRID", r"blocks_kernel!\(\s*blocks," => "blocks_kernel!(GRID, blocks,")
    Base.include_string(JuliaKernel, text, "julia_pair_kernel")
end

const METAL_STDLIB_FOR_CPU = """
#pragma once
#include <cmath>
#define kernel static
#define device
#define constant const
typedef float float3 __attribute__((ext_vector_type(3)));
typedef float float4 __attribute__((ext_vector_type(4)));
typedef unsigned uint2 __attribute__((ext_vector_type(2)));
namespace metal {
inline float dot(float3 a, float3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline float rsqrt(float x) { return 1.0f / std::sqrt(x); }
// The host's own overloads: libc++ also has sin(float) in the global namespace, so new ones would be ambiguous.
using std::sin;
using std::cos;
}
"""
const CPU_DRIVER = """
extern "C" int parameter_size() { return int(sizeof(PairParameters)); }
extern "C" void run_grid(float* blocks, const float4* points, const float4* normals, const float* areas,
    const float4* curls, const int* faces, const int* elements, const int* offsets, const int* trials,
    const PairParameters* p, unsigned width, unsigned height) {
    for (unsigned y = 0; y < height; ++y)
        for (unsigned x = 0; x < width; ++x)
            fused_pair_blocks(blocks, points, normals, areas, curls, faces, elements, offsets, trials, *p, uint2{x, y});
}
"""

function compile_for_cpu(directory, rule, accumulate)
    write(joinpath(directory, "metal_stdlib"), METAL_STDLIB_FOR_CPU)
    base = joinpath(directory, "pair_$(length(rule))_$(Int(accumulate))")
    write(base * ".cpp", Shader._metal_pair_shader_source(rule; accumulate) * CPU_DRIVER)
    flags = `-std=c++17 -O2 -shared -fPIC -Wno-unknown-attributes -Wno-ignored-attributes`
    run(`clang++ $flags -I$directory $(base * ".cpp") -o $(base * "." * Libdl.dlext)`)
    return Libdl.dlopen(base * "." * Libdl.dlext)
end

float4(v) = (VecElement(Float32(v[1])), VecElement(Float32(v[2])), VecElement(Float32(v[3])), VecElement(0.0f0))

# The same three rules as triangle_rule(Float32, 1 | 2 | 4), as the packed (xi..., eta..., weight...) tuple.
const RULES = (
    (1 / 3, 1 / 3, 0.5),
    (1 / 6, 2 / 3, 1 / 6, 1 / 6, 1 / 6, 2 / 3, 1 / 6, 1 / 6, 1 / 6),
    (0.445948490915965, 0.091576213509771, 0.108103018168070, 0.445948490915965, 0.816847572980459, 0.091576213509771,
        0.445948490915965, 0.091576213509771, 0.445948490915965, 0.108103018168070, 0.091576213509771, 0.816847572980459,
        0.111690794839005, 0.054975871827661, 0.111690794839005, 0.111690794839005, 0.054975871827661, 0.054975871827661),
)

# A strip of triangles that share vertices with their neighbours, bent so that no two are coplanar.
function geometry(rule, F)
    R = length(rule) ÷ 3
    node(i) = SVector(0.01 * i + 0.1, 0.02 * (i % 2) + 0.05, 0.03 * sin(0.4 * i) + 0.2)
    points, normals, areas, curls = NTuple{4,VecElement{Float32}}[], NTuple{4,VecElement{Float32}}[], Float32[], NTuple{4,VecElement{Float32}}[]
    for face in 1:F
        a, b, c = node(face), node(face + 1), node(face + 2)
        normal = cross(b - a, c - a)
        double_area = norm(normal)
        push!(areas, double_area / 2)
        push!(normals, float4(normal / double_area))
        for q in 1:R
            push!(points, float4((1 - rule[q] - rule[R+q]) * a + rule[q] * b + rule[R+q] * c))
        end
        append!(curls, float4.(((c - b) / double_area, (a - c) / double_area, (b - a) / double_area)))
    end
    return points, normals, areas, curls, Int32[face + v - 1 for face in 1:F, v in 1:3]
end

@testset "Metal pair kernel choice" begin
    withenv("BLAB_METAL_PAIR_KERNEL" => nothing) do
        @test Shader._metal_pair_kernel_mode() === :auto
    end
    for (value, mode) in ("auto" => :auto, "msl" => :msl, "julia" => :julia, " JULIA " => :julia)
        withenv("BLAB_METAL_PAIR_KERNEL" => value) do
            @test Shader._metal_pair_kernel_mode() === mode
        end
    end
    withenv("BLAB_METAL_PAIR_KERNEL" => "off") do
        @test_throws ErrorException Shader._metal_pair_kernel_mode()
    end
end

@testset "Metal pair kernel falls back to the Julia kernel" begin
    rule = Float32.(RULES[1])
    good = (write="write pipeline", add="add pipeline", max_threads=512)
    choose(build; mode="auto", k=1.0f0, tile=(16, 16), cache=Dict{Any,Any}(), warned=Set{String}()) =
        withenv("BLAB_METAL_PAIR_KERNEL" => mode) do
            Shader._metal_pair_shader_for(k, rule, tile; build, cache, warned)
        end

    @test choose(_ -> good) === good
    @test Shader.metal_pair_kernel_status() == (kernel="msl", reason="")

    # Switched off: nothing is compiled.
    @test (@test_logs choose(_ -> error("must not be called"); mode="julia")) === nothing
    @test Shader.metal_pair_kernel_status() == (kernel="julia", reason="selected by BLAB_METAL_PAIR_KERNEL")

    # A failed build is reported once and not repeated for every frequency.
    builds, cache, warned = Ref(0), Dict{Any,Any}(), Set{String}()
    broken(_) = (builds[] += 1; error("no compiler"))
    @test (@test_logs (:warn, r"Julia pair kernel.*no compiler") choose(broken; cache, warned)) === nothing
    @test (@test_logs choose(broken; cache, warned)) === nothing
    @test builds[] == 1
    status = Shader.metal_pair_kernel_status()
    @test status.kernel == "julia" && occursin("no compiler", status.reason)

    # Metal has no Float64, and a pipeline can allow fewer threads than the tile asks for.
    @test (@test_logs (:warn, r"Float32 only") choose(_ -> good; k=1.0)) === nothing
    @test (@test_logs (:warn, r"512 threads") choose(_ -> good; tile=(32, 32), warned)) === nothing
    @test (@test_logs choose(_ -> good; tile=(32, 32), warned)) === nothing
    @test occursin("512", Shader.metal_pair_kernel_status().reason)

    # An explicit request must not be answered by the other kernel.
    @test_throws r"no compiler" choose(broken; mode="msl")
    @test_throws ErrorException choose(_ -> good; mode="msl", tile=(32, 32))

    # A build that failed under `msl` still warns when a later request falls back.
    cache = Dict{Any,Any}()
    @test_throws ErrorException choose(broken; mode="msl", cache)
    @test (@test_logs (:warn, r"no compiler") choose(broken; cache)) === nothing
end

if Sys.iswindows() || Sys.which("clang++") === nothing
    @info "clang++ not found: the Metal pair kernel text is not compared with the Julia kernel."
else
    @testset "Metal pair kernel text matches the Julia kernel, $(length(rule) ÷ 3) points" for rule in RULES
        F = Int32(40)
        rule32 = Float32.(rule)
        R = length(rule) ÷ 3
        points, normals, areas, curls, faces = geometry(rule, F)
        # Part of the faces, out of order, the second chunk, and a grid larger than both counts.
        elements = Int32[reverse(3:2:39); 2:2:20]
        element_count, chunk_start, chunk_count = Int32(length(elements)), Int32(12), Int32(13)
        width, height = 32, 16
        stride = Int32(element_count * 15)
        # Pair lists as for a mirror image: some test faces have none, some one, some two.
        trials_by_test = [face % 3 == 0 ? Int32[] : face % 3 == 1 ? Int32[7] : Int32[4, 15] for face in 1:F]
        offsets = Int32[1; 1 .+ cumsum(length.(trials_by_test))]
        trials = reduce(vcat, trials_by_test)
        # The difference is the rounding of k * radius and grows with it: 1.5e-6 here, 6e-6 at 8 kHz.
        k = Float32(2pi * 2000 / 343)
        libraries = map(accumulate -> compile_for_cpu(mktempdir(), rule32, accumulate), (false, true))
        @test ccall(Libdl.dlsym(libraries[1], :parameter_size), Cint, ()) == sizeof(Shader.MetalPairShaderParameters)

        # Every reflection, and skipping by shared vertices (0), by pair list (1) or not at all (2).
        for accumulate in (false, true), skip_mode in Int32.((0, 1, 2)), wavenumber in (k, -k),
            sign in Iterators.product(ntuple(_ -> (1.0f0, -1.0f0), 3)...)

            curl_sign = prod(sign) .* sign
            initial = 1.0f-12   # far below the pair values, so that adding to it loses nothing
            expected = fill(initial, Int(stride) * 24)
            actual = copy(expected)
            for y in 1:height, x in 1:width
                JuliaKernel._metal_fused_pair_blocks_kernel!((; x, y), expected, points, normals, areas, curls, faces,
                    elements, collect(rule32[1:2R]), collect(rule32[2R+1:3R]), element_count, chunk_start, chunk_count,
                    stride, wavenumber, inv(wavenumber), F, Val(rule32), Val(R), offsets, trials, skip_mode, sign...,
                    curl_sign..., Val(accumulate))
            end
            parameters = Shader.MetalPairShaderParameters(
                element_count, chunk_start, chunk_count, stride, F, skip_mode, wavenumber, inv(wavenumber), sign, curl_sign)
            ccall(Libdl.dlsym(libraries[1+accumulate], :run_grid), Cvoid,
                (Ptr{Cfloat}, Ptr{Cvoid}, Ptr{Cvoid}, Ptr{Cfloat}, Ptr{Cvoid}, Ptr{Int32}, Ptr{Int32}, Ptr{Int32},
                    Ptr{Int32}, Ref{Shader.MetalPairShaderParameters}, Cuint, Cuint),
                actual, points, normals, areas, curls, faces, elements, offsets, trials, parameters, width, height)
            for block in (1:9, 10:18, 19:21, 22:24)
                part(values) = Float64.(reshape(values, Int(stride), 24)[1:element_count*chunk_count, block])
                @test norm(part(expected)) > 0
                @test norm(part(actual) - part(expected)) < 5e-6 * norm(part(expected))
            end
            # Skipped pairs are cleared or left alone, and nothing outside the chunk is written.
            for value in (0.0f0, initial)
                @test (actual .== value) == (expected .== value)
            end
        end
    end
end

end
