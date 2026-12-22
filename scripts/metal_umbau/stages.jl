# H0: where the time of one Metal assembly goes. Reads the engine, changes nothing in it.
#
#   E=~/Desktop/boundary-lab/.venv/lib/python3.13/site-packages/beat_engine     # or <fork>/src/beat_engine
#   julia -t 8 --startup-file=no --project=$E/julia_metal scripts/metal_umbau/stages.jl $E MESH SYMMETRY [hz]
#
# STAGES_SCAN=16x16:512,32x8:512 times the assembly under the engine's existing switches instead.
# STAGES_LOOP_S=20 repeats the plain assembly for that long instead (for `xctrace`).
#
# Reported, median of 5:
#   total        whole assembly, stages not synchronized (what a solve pays)
#   stage *      BLAB_METAL_GATHER_TIMING=1, synchronized after every stage, therefore slower in total
#   pairs *      pair kernel alone on every chunk: as in the engine, without its memory traffic (compute),
#                and only its memory traffic (memory). `write` is the first image, `add` every further one.
#   near *       the memory traffic with a compact block layout
#   pipeline     maxTotalThreadsPerThreadgroup: 1024 means registers to spare, lower means pressure

const ENGINE = abspath(expanduser(ARGS[1]))
const MESH = abspath(expanduser(ARGS[2]))
const SYMMETRY = Symbol(ARGS[3])
const HZ = length(ARGS) > 3 ? parse(Float32, ARGS[4]) : 4000.0f0
const REPEATS = 5

include(joinpath(ENGINE, "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
using LinearAlgebra, Printf, Statistics
const B = BeatEngineCore
const Metal = B.METAL_MODULE
using Metal: thread_position_in_grid_2d
using StaticArrays: SVector

mesh = snap_symmetry_planes(load_gmsh22_with_tags(MESH, 0.001f0), SYMMETRY)
validate_symmetry_fundamental_domain!(mesh, SYMMETRY)
p1 = build_p1_space(mesh)
dp0 = build_dp0_space(mesh)
rule = triangle_rule(Float32, 4)
k = Float32(2pi) * HZ / 343.0f0
singular = build_singular_correction_cache(mesh, 4)
idpp = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, :p1; symmetry_mode=SYMMETRY)
idpd = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, :dp0; symmetry_mode=SYMMETRY)
cache = build_metal_regular_assembly_cache(mesh, p1, dp0, rule; singular_order=4, symmetry_mode=SYMMETRY)
dsingular = build_metal_singular_correction_cache(singular)
identities = B.build_metal_fused_identity_cache(idpp, idpd, Float32)
q = ones(ComplexF32, dp0.global_dof_count, 1)

function assemble(timing=nothing)
    system = assemble_burton_miller_neumann_system_metal(mesh, p1, dp0, q, k, rule;
        device_cache=cache, singular_cache=singular, device_singular_cache=dsingular,
        identity_cache=identities, singular_order=4, symmetry_mode=SYMMETRY, timing=timing)
    Metal.synchronize()
    released = @elapsed release_metal_burton_miller_system!(system)
    timing === nothing || (timing["release"] = released)
end

# --- pair kernel variants, same grid and chunks as the engine ---

# The engine's arithmetic, but nothing is written (the store can never happen, the compiler cannot know).
function compute_only!(blocks, points4, normals4, areas, elements, rule_points, rule_weights,
        element_count::Int32, chunk_start::Int32, chunk_count::Int32, k, inverse_k, rc, rv::Val{R}, never) where {R}
    position = thread_position_in_grid_2d()
    x, y = Int32(position.x), Int32(position.y)
    (x > element_count || y > chunk_count) && return nothing
    @inbounds i = Int32(elements[x])
    @inbounds j = Int32(elements[chunk_start + y - Int32(1)])
    @inbounds tn, rn = normals4[i], normals4[j]
    T = Float32
    np = tn[1].value * rn[1].value + tn[2].value * rn[2].value + tn[3].value * rn[3].value
    @inbounds jac = 4.0f0 * areas[i] * areas[j]
    context = (k, 0.07957747154594767f0, jac, tn[1].value, tn[2].value, tn[3].value, rn[1].value, rn[2].value,
        rn[3].value, SVector(1.0f0, 1.0f0, 1.0f0), points4, i, j, inverse_k, inverse_k * k * k * np)
    acc = (zero(SVector{9,T}), zero(SVector{9,T}), zero(SVector{3,T}), zero(SVector{3,T}), 0.0f0, 0.0f0)
    a, b, c, d, e, f = B._metal_fused_packed_test_loop(acc, context, rule_points, rule_weights, rc, rv)
    total = sum(a) + sum(b) + sum(c) + sum(d) + e + f
    if total == never
        @inbounds blocks[x] = total
    end
    return nothing
end

function memory_only!(blocks, element_count::Int32, chunk_count::Int32, stride::Int32, value, ::Val{ACC}) where {ACC}
    position = thread_position_in_grid_2d()
    x, y = Int32(position.x), Int32(position.y)
    (x > element_count || y > chunk_count) && return nothing
    base = x + element_count * (y - Int32(1))
    c = Int32(0)
    while c < Int32(24)
        if ACC
            @inbounds blocks[base + c * stride] += value
        else
            @inbounds blocks[base + c * stride] = value
        end
        c += Int32(1)
    end
    return nothing
end

# The same traffic with the 24 components of 32 neighbouring pairs next to each other (3 KB) instead of
# 24 streams that are megabytes apart.
function memory_near!(blocks, element_count::Int32, chunk_count::Int32, value, ::Val{ACC}) where {ACC}
    position = thread_position_in_grid_2d()
    x, y = Int32(position.x), Int32(position.y)
    (x > element_count || y > chunk_count) && return nothing
    pair = x - Int32(1) + element_count * (y - Int32(1))
    base = (pair >> 5) * Int32(24 * 32) + (pair & Int32(31)) + Int32(1)
    c = Int32(0)
    while c < Int32(24)
        if ACC
            @inbounds blocks[base + c * Int32(32)] += value
        else
            @inbounds blocks[base + c * Int32(32)] = value
        end
        c += Int32(1)
    end
    return nothing
end

pipeline_of(f, args) = Metal.mtlfunction(f, Tuple{map(a -> typeof(Metal.mtlconvert(a)), args)...}).pipeline
dispatch(f, args, tile, groups) = (Metal.@metal threads=tile groups=groups f(args...); nothing)

call_of(::Val{:engine}, acc, g) = (B._metal_fused_pair_blocks_kernel!, (
    g.blocks, g.packed.points4, g.packed.normals4, cache.areas, g.packed.curls4, cache.faces, g.tables.elements,
    cache.rule_points, cache.rule_weights, Int32(g.n), Int32(g.start), Int32(g.count), Int32(g.n * g.width),
    Float32(k), inv(Float32(k)), Int32(cache.face_count), Val(g.packed.rule), Val(cache.rule_count),
    cache.vertex_offsets, cache.incident_elements, Int32(0), 1.0f0, 1.0f0, 1.0f0, 1.0f0, 1.0f0, 1.0f0, acc))
call_of(::Val{:compute}, acc, g) = (compute_only!, (
    g.blocks, g.packed.points4, g.packed.normals4, cache.areas, g.tables.elements, cache.rule_points,
    cache.rule_weights, Int32(g.n), Int32(g.start), Int32(g.count), Float32(k), inv(Float32(k)),
    Val(g.packed.rule), Val(cache.rule_count), 1.2345678f30))
call_of(::Val{:memory}, acc, g) =
    (memory_only!, (g.blocks, Int32(g.n), Int32(g.count), Int32(g.n * g.width), 1.0f0, acc))
call_of(::Val{:near}, acc, g) = (memory_near!, (g.blocks, Int32(g.n), Int32(g.count), 1.0f0, acc))

function pair_kernels(variant, acc; launch=true)
    tables = B._metal_fused_gather_tables(cache)
    packed = B._metal_packed_pair_tables_for(cache)
    n = length(cache.element_indices)
    width = tables.chunk_size
    blocks = Metal.MtlArray{Float32}(undef, 24 * (n * width + 32))
    tile = B._metal_atomic_tile()
    seconds = @elapsed begin
        for chunk in 1:tables.chunk_count
            start = (chunk - 1) * width + 1
            count = min(width, n - start + 1)
            f, args = call_of(variant, acc, (; blocks, packed, tables, n, start, count, width))
            launch || return pipeline_of(f, args)
            dispatch(f, args, tile, (cld(n, tile[1]), cld(count, tile[2])))
        end
        Metal.synchronize()
    end
    Metal.unsafe_free!(blocks)
    return seconds
end

middle(f) = (f(); median(f() for _ in 1:REPEATS))

assemble()
if haskey(ENV, "STAGES_LOOP_S")
    stop = time() + parse(Float64, ENV["STAGES_LOOP_S"])
    println("LOOP pid=$(getpid())")
    flush(stdout)
    # STAGES_LOOP_KERNEL=engine|compute|memory runs only the pair kernel; assemble by default
    kernel = get(ENV, "STAGES_LOOP_KERNEL", "")
    step = isempty(kernel) ? assemble : () -> pair_kernels(Val(Symbol(kernel)), Val(haskey(ENV, "STAGES_LOOP_ADD")))
    while time() < stop
        step()
    end
    exit()
end

# STAGES_SCAN=16x16:512,32x8:512  whole assembly under the engine's existing switches, as
# BLAB_METAL_ATOMIC_TILE:BLAB_METAL_GATHER_BUDGET_MB. The default is 16x16:512.
if haskey(ENV, "STAGES_SCAN")
    settings = split.(split(ENV["STAGES_SCAN"], ","), ":")
    for (tile, mb) in settings
        ENV["BLAB_METAL_ATOMIC_TILE"] = tile
        ENV["BLAB_METAL_GATHER_BUDGET_MB"] = mb
        cache.fused_gather_tables[] = nothing
        @printf("tile %-6s budget %5s MB  total %.4f\n", tile, mb, middle(() -> @elapsed assemble()))
        flush(stdout)
    end
    exit()
end

n = length(cache.element_indices)
images = 1 + length(cache.image_transforms)
tables = B._metal_fused_gather_tables(cache)
@printf("mesh %s  symmetry %s  %g Hz  nodes %d  faces %d  images %d  chunks %d x %d\n",
    basename(MESH), SYMMETRY, HZ, p1.global_dof_count, n, images, tables.chunk_count, tables.chunk_size)
@printf("total %.4f\n", middle(() -> @elapsed assemble()))
ENV["BLAB_METAL_GATHER_TIMING"] = "1"
runs = map(1:REPEATS) do _
    timing = Dict{String,Float64}()
    timing["sum"] = @elapsed assemble(timing)
    timing
end
delete!(ENV, "BLAB_METAL_GATHER_TIMING")
for key in sort(collect(keys(first(runs))))
    value = median(run[key] for run in runs)
    value >= 5e-4 && !occursin("info", key) && @printf("stage %-34s %.4f\n", replace(key, "metal_fused_" => ""), value)
end
flush(stdout)
for (label, variant, acc) in (("engine write", :engine, false), ("engine add", :engine, true),
        ("compute", :compute, false), ("memory write", :memory, false), ("memory add", :memory, true),
        ("near write", :near, false), ("near add", :near, true))
    pipeline = pair_kernels(Val(variant), Val(acc); launch=false)
    @printf("pairs %-14s %.4f   pipeline maxThreads %d width %d\n", label,
        middle(() -> pair_kernels(Val(variant), Val(acc))),
        pipeline.maxTotalThreadsPerThreadgroup, pipeline.threadExecutionWidth)
    flush(stdout)
end

# --- optional: a draft of the H1/H2 kernel against today's one, all images, real mirror transforms ---
# STAGES_PROTOTYPE=<prototype_kernels.jl from docs/metal-umbau/entwurf-h1-h2>
if haskey(ENV, "STAGES_PROTOTYPE")
    Base.include(B, abspath(expanduser(ENV["STAGES_PROTOTYPE"])))

    function all_images(; frequencies=0, launch=true, chunks=tables.chunk_count, keep=false)
        packed = B._metal_packed_pair_tables_for(cache)
        size_ = tables.chunk_size
        stride = Int32(n * size_)
        blocks = Metal.MtlArray{Float32}(undef, 24 * n * size_ * max(frequencies, 1))
        tx, ty = B._metal_atomic_tile()
        images_ = collect(zip(cache.image_transforms, cache.image_singular_caches))
        # k, then a neighbouring frequency
        ks = ntuple(i -> Float32(k) * (1.0f0 + 0.05f0 * (i - 1)), max(frequencies, 1))
        seconds = @elapsed begin
            for chunk in 1:chunks
                start = (chunk - 1) * size_ + 1
                count_ = min(size_, n - start + 1)
                groups = (cld(n, tx), cld(count_, ty))
                shared = (blocks, packed.points4, packed.normals4, cache.areas, packed.curls4, cache.faces,
                    tables.elements, cache.rule_points, cache.rule_weights, Int32(n), Int32(start), Int32(count_), stride)
                if frequencies == 0   # today: one dispatch per image
                    for image in 0:length(images_)
                        transform = image == 0 ?
                            (cache.vertex_offsets, cache.incident_elements, Int32(0), ntuple(_ -> 1.0f0, 6)...) :
                            let (t, c) = images_[image]
                                (c.pair_offsets, c.trial_indices, Int32(1), Float32.(t.signs)...,
                                    Float32.(t.determinant .* t.signs)...)
                            end
                        dispatch(B._metal_fused_pair_blocks_kernel!, (
                            shared..., ks[1], inv(ks[1]), Int32(cache.face_count), Val(packed.rule),
                            Val(cache.rule_count), transform..., Val(image > 0)), (tx, ty), groups)
                    end
                else
                    args = (shared..., ks, inv.(ks), Int32(cache.face_count), Val(packed.rule), Val(cache.rule_count),
                        Tuple(c.pair_offsets for (_, c) in images_), Tuple(c.trial_indices for (_, c) in images_),
                        Int32(1), Val(SYMMETRY))
                    f = B._metal_fused_multi_pair_blocks_kernel!
                    launch || return pipeline_of(f, args)
                    dispatch(f, args, (tx, ty), groups)
                end
            end
            Metal.synchronize()
        end
        result = keep ? Array(blocks)[1:(24 * n * size_)] : nothing
        Metal.unsafe_free!(blocks)
        return keep ? result : seconds
    end

    today = middle(() -> all_images())
    @printf("all images today          %.4f\n", today)
    reference = all_images(; chunks=1, keep=true)
    for frequencies in 1:2
        pipeline = all_images(; frequencies=frequencies, launch=false)
        seconds = middle(() -> all_images(; frequencies=frequencies)) / frequencies
        blocks = all_images(; frequencies=frequencies, chunks=1, keep=true)
        @printf("prototype %d frequencies   %.4f per frequency  %.2fx  maxThreads %d  blocks differ by %.1e\n",
            frequencies, seconds, today / seconds, pipeline.maxTotalThreadsPerThreadgroup,
            norm(blocks - reference) / norm(reference))
        flush(stdout)
    end
end
