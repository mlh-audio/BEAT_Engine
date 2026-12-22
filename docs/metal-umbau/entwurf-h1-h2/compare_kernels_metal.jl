# Time the draft pair kernels against the production kernel, one kernel at a time. Mac only, nothing
# else on the GPU. Written without access to a GPU: the first run on the Mac is also its first test.
#
#   julia -t auto --startup-file=no --project=src/beat_engine/julia_metal \
#       docs/metal-umbau/entwurf-h1-h2/compare_kernels_metal.jl
#
#   BLAB_COMPARE_MESH       mesh path (default: bundled sample for the symmetry)
#   BLAB_COMPARE_SCALE      mesh scale to metres (default 0.001)
#   BLAB_COMPARE_SYMMETRY   off | x | xy (default xy)
#   BLAB_COMPARE_FREQUENCY  Hz (default 2000)
#   BLAB_COMPARE_ROUNDS     interleaved rounds after one warm-up round (default 7)
#   BLAB_COMPARE_SAMPLE_MS  minimum length of one timed sample (default 100)
#
# Each sample evaluates the first chunk of trial elements for all images, several times in a row. The
# gather and singular kernels are not included. Samples are host times around submit and completion.

using LinearAlgebra
using Printf
using Statistics

include(joinpath(@__DIR__, "..", "..", "..", "src", "beat_engine", "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
include("kernel_variants.jl")

const BEC = BeatEngineCore
const Metal = BEC.METAL_MODULE
Metal === nothing && error("Metal.jl did not load. Use the julia_metal project.")
const MTL = Metal.MTL
const SOURCES = joinpath(@__DIR__, "..", "..", "..", "src", "beat_engine", "julia_local", "src")

Base.include(BEC, joinpath(@__DIR__, "prototype_kernels.jl"))
for (suffix, sincos, fma) in (("fma", false, true), ("sincos", true, false), ("fma_sincos", true, true))
    # The helper functions of the FMA variants are defined twice with the same text.
    Base.include_string(BEC, pair_kernel_variant_source(SOURCES; suffix, sincos, fma), "pair_kernel_$suffix")
end

function metal_pipelines(rule, sincos; fast=true)
    options = MTL.MTLCompileOptions()
    options.fastMathEnabled = fast
    return map((false, true)) do accumulate
        library = MTL.MTLLibrary(Metal.device(), pair_kernel_metal_source(rule; accumulate, sincos), options)
        MTL.MTLComputePipelineState(Metal.device(), MTL.MTLFunction(library, "fused_pair_blocks"))
    end
end

function run_metal_source!(pipelines, buffers, transforms, parameters, groups, threads, repeats)
    Metal.synchronize()
    command_buffer = MTL.MTLCommandBuffer(Metal.global_queue(Metal.device()).queue)
    MTL.MTLComputeCommandEncoder(command_buffer) do encoder
        for _ in 1:repeats, (number, transform) in enumerate(transforms)
            MTL.set_function!(encoder, pipelines[number > 1 ? 2 : 1])
            for (index, array) in enumerate((buffers..., transform[1], transform[2]))
                pointer_ = pointer(array)
                MTL.set_buffer!(encoder, pointer_.buffer, pointer_.offset, index)
            end
            value = Ref(parameters[number])
            GC.@preserve value MTL.set_bytes!(
                encoder, Ptr{Cvoid}(Base.unsafe_convert(Ptr{PairParameters}, value)), sizeof(PairParameters), 10)
            MTL.append_current_function!(encoder, MTL.MTLSize(groups), MTL.MTLSize(threads))
        end
    end
    MTL.commit!(command_buffer)
    MTL.wait_completed(command_buffer)
    command_buffer.status == MTL.MTLCommandBufferStatusCompleted ||
        error("The Metal source kernel failed: $(command_buffer.error)")
    return nothing
end

function main()
    Metal.functional() || error("Metal.functional() is false.")
    symmetry = Symbol(get(ENV, "BLAB_COMPARE_SYMMETRY", "xy"))
    default_mesh = get(Dict(:off => "sample_detailed.msh", :x => "sample_half.msh", :xy => "sample_quarter.msh"), symmetry) do
        error("BLAB_COMPARE_SYMMETRY must be off, x or xy.")
    end
    path = get(ENV, "BLAB_COMPARE_MESH", joinpath(SOURCES, "..", "test_meshes", default_mesh))
    scale = parse(Float32, get(ENV, "BLAB_COMPARE_SCALE", "0.001"))
    k = Float32(2pi) * parse(Float32, get(ENV, "BLAB_COMPARE_FREQUENCY", "2000")) / 343.0f0
    rounds = parse(Int, get(ENV, "BLAB_COMPARE_ROUNDS", "7"))
    sample_seconds = parse(Float64, get(ENV, "BLAB_COMPARE_SAMPLE_MS", "100")) / 1000

    mesh = snap_symmetry_planes(load_gmsh22_with_tags(path, scale), symmetry)
    validate_symmetry_fundamental_domain!(mesh, symmetry)
    cache = build_metal_regular_assembly_cache(mesh, build_p1_space(mesh), build_dp0_space(mesh),
        triangle_rule(Float32, 4); singular_order=4, symmetry_mode=symmetry)
    packed = BEC._metal_packed_pair_tables_for(cache)
    tables = BEC._metal_fused_gather_tables(cache)
    element_count = length(cache.element_indices)
    chunk_count = min(tables.chunk_size, element_count)
    stride = Int32(element_count * tables.chunk_size)
    threads = BEC._metal_atomic_tile()
    groups = (cld(element_count, threads[1]), cld(chunk_count, threads[2]))
    blocks = Metal.MtlArray{Float32}(undef, 2 * 24 * Int(stride))

    # As in assemble_burton_miller_neumann_system_metal: pair list, skip mode, signs.
    transforms = Any[(cache.vertex_offsets, cache.incident_elements, Int32(0), (1, 1, 1), 1)]
    for (transform, image) in zip(cache.image_transforms, cache.image_singular_caches)
        push!(transforms, (image.pair_offsets, image.trial_indices, Int32(1), Tuple(transform.signs), transform.determinant))
    end
    parameters = [PairParameters(element_count, 1, chunk_count, stride, cache.face_count, skip_mode, k, inv(k),
        signs, determinant .* signs) for (_, _, skip_mode, signs, determinant) in transforms]

    geometry = (packed.points4, packed.normals4, cache.areas, packed.curls4, cache.faces, tables.elements)
    head = (blocks, geometry..., cache.rule_points, cache.rule_weights,
        Int32(element_count), Int32(1), Int32(chunk_count), stride)
    rule = (Int32(cache.face_count), Val(packed.rule), Val(cache.rule_count))
    max_threads = Dict{String,Int}()

    function per_image(label, kernel)
        launches = map(enumerate(transforms)) do (number, (offsets, trials, skip_mode, signs, determinant))
            arguments = (head..., k, inv(k), rule..., offsets, trials, skip_mode, Float32.(signs)...,
                Float32.(determinant .* signs)..., Val(number > 1))
            host_kernel = Metal.@metal launch=false kernel(arguments...)
            max_threads[label] = min(get(max_threads, label, typemax(Int)), host_kernel.maxthreads)
            () -> host_kernel(arguments...; threads, groups)
        end
        return label => function (repeats)
            for _ in 1:repeats, launch in launches
                launch()
            end
            Metal.synchronize()
        end
    end

    function all_images(label, ks)
        images = @view transforms[2:end]
        arguments = (head..., ks, inv.(ks), rule..., Tuple(image[1] for image in images),
            Tuple(image[2] for image in images), Int32(1), Val(symmetry))
        host_kernel = Metal.@metal launch=false BEC._metal_fused_multi_pair_blocks_kernel!(arguments...)
        max_threads[label] = host_kernel.maxthreads
        return label => function (repeats)
            for _ in 1:repeats
                host_kernel(arguments...; threads, groups)
            end
            Metal.synchronize()
        end
    end

    function metal_source(label, sincos; fast=true, separate=false)
        pipelines = metal_pipelines(packed.rule, sincos; fast)
        max_threads[label] = minimum(pipeline -> Int(pipeline.maxTotalThreadsPerThreadgroup), pipelines)
        # One command buffer per image pass, to rule out that the submission makes the difference.
        separate && return label => repeats -> for _ in 1:repeats, number in eachindex(transforms)
            run_metal_source!(number > 1 ? pipelines[[2, 2]] : pipelines, (blocks, geometry...),
                transforms[number:number], parameters[number:number], groups, threads, 1)
        end
        return label => repeats ->
            run_metal_source!(pipelines, (blocks, geometry...), transforms, parameters, groups, threads, repeats)
    end

    variants = [
        per_image("Julia, production", BEC._metal_fused_pair_blocks_kernel!),
        per_image("Julia, FMA", BEC._metal_fma_fused_pair_blocks_kernel!),
        per_image("Julia, sincos", BEC._metal_sincos_fused_pair_blocks_kernel!),
        per_image("Julia, FMA + sincos", BEC._metal_fma_sincos_fused_pair_blocks_kernel!),
        metal_source("Metal source", false),
        metal_source("Metal source, sincos", true),
        metal_source("Metal source, no fast math", false; fast=false),
        metal_source("Metal source, separate", false; separate=true),
        all_images("Julia, H1", (k,)),
        all_images("Julia, H1 + 2 frequencies", (k, 1.07f0 * k)),
    ]

    # Warm up, compare the first frequency's blocks and choose the repeats per sample.
    # Columns beyond the last trial element are never written, so only the used ones are compared.
    function current_blocks()
        host = reshape(Array(blocks)[1:24*Int(stride)], element_count, tables.chunk_size, 24)
        return Float64.(host[:, 1:chunk_count, :])
    end
    last(variants[1])(1)
    reference = current_blocks()
    difference = Dict{String,Float64}()
    for (label, run!) in variants
        run!(1)
        difference[label] = norm(current_blocks() - reference) / norm(reference)
    end
    run_production! = last(variants[1])
    repeats = max(1, ceil(Int, sample_seconds / @elapsed(run_production!(1))))

    samples = Dict(label => Float64[] for (label, _) in variants)
    for round in 1:rounds
        # Alternate the direction so that thermal drift does not favour one end of the list.
        for (label, run!) in (isodd(round) ? variants : reverse(variants))
            push!(samples[label], 1000 * @elapsed(run!(repeats)) / repeats)
        end
    end

    println("mesh=$(basename(path)) symmetry=$symmetry faces=$(cache.face_count) chunk=$chunk_count ",
        "rule=$(cache.rule_count) rounds=$rounds repeats=$repeats device=$(Metal.device().name)")
    @printf("%-28s %9s %19s %7s %10s %12s\n", "kernel", "median ms", "range ms", "ratio", "difference", "max threads")
    baseline = median(samples["Julia, production"])
    for (label, _) in variants
        times = samples[label]
        frequencies = endswith(label, "2 frequencies") ? 2 : 1
        @printf("%-28s %9.3f %9.3f-%9.3f %7.3f %10.1e %12d\n", label, median(times), minimum(times), maximum(times),
            frequencies * baseline / median(times), difference[label], max_threads[label])
    end
    println("ratio: production time over kernel time, per frequency. difference: relative, against production.")
    return nothing
end

main()
