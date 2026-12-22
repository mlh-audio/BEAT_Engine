# The fused regular pair kernel in Metal Shading Language: choice, compilation and launch.
#
# BeatEngineMetalPairShader.metal computes the same pair blocks as `_metal_fused_pair_blocks_kernel!`
# and runs faster on an M1 Max (docs/metal-umbau/entscheidungen/003-metal-shader.md). Metal compiles the text at first
# use, once per triangle rule and process. The Julia kernel stays: it takes over when the Metal kernel
# cannot be built, and BLAB_METAL_PAIR_KERNEL selects either one. Only the exterior assembly uses it.
#
# Nothing at the top level of this file needs Metal.jl, so tests/metal_pair_shader_tests.jl can load
# it on a machine without it.

const BEAT_METAL_PAIR_KERNEL_ENV = "BLAB_METAL_PAIR_KERNEL"

const _METAL_PAIR_SHADER_PATH = joinpath(@__DIR__, "BeatEngineMetalPairShader.metal")
include_dependency(_METAL_PAIR_SHADER_PATH)
const _METAL_PAIR_SHADER_TEXT = read(_METAL_PAIR_SHADER_PATH, String)

# Same memory layout as PairParameters in BeatEngineMetalPairShader.metal.
struct MetalPairShaderParameters
    element_count::Int32
    chunk_start::Int32
    chunk_count::Int32
    pair_stride::Int32
    face_count::Int32
    skip_mode::Int32
    k::Float32
    inverse_k::Float32
    sign::NTuple{3,Float32}
    curl_sign::NTuple{3,Float32}
end

# `auto` prefers the Metal kernel and falls back, `msl` fails instead of falling back, `julia` never
# compiles the Metal kernel.
function _metal_pair_kernel_mode()
    text = get(ENV, BEAT_METAL_PAIR_KERNEL_ENV, "auto")
    mode = Symbol(lowercase(strip(text)))
    mode in (:auto, :msl, :julia) ||
        error("$BEAT_METAL_PAIR_KERNEL_ENV must be auto, msl, or julia; got $(repr(text)).")
    return mode
end

# `rule` is the packed tuple (xi..., eta..., weights...) of MetalPackedPairTables.
function _metal_pair_shader_source(rule; accumulate::Bool)
    count = length(rule) ÷ 3
    literals(first) = join((string(Float32(rule[first+q]), "f") for q in 0:count-1), ", ")
    return """
    #define RULE_COUNT $count
    #define RULE_XI $(literals(1))
    #define RULE_ETA $(literals(1 + count))
    #define RULE_WEIGHT $(literals(1 + 2count))
    #define ACCUMULATE $(Int(accumulate))
    """ * _METAL_PAIR_SHADER_TEXT
end

# Unexported parts of Metal.jl that the launch below uses. Metal.jl is pinned to one version; checking
# them before the first launch turns a renamed function into the fallback instead of a failed solve.
const _METAL_PAIR_SHADER_INTERNALS = (:global_queue, :compute_encoder, :set_pipeline!, :record_operation!,
    :maybe_autoflush!, :end_encoder!, :discard_open_cmdbuf!)
const _METAL_PAIR_SHADER_MTL_INTERNALS = (:set_buffer!, :set_bytes!, :append_current_function!)

function _build_metal_pair_shader(rule)
    MTL = Metal.MTL
    for (owner, names) in ((Metal, _METAL_PAIR_SHADER_INTERNALS), (MTL, _METAL_PAIR_SHADER_MTL_INTERNALS)), name in names
        isdefined(owner, name) || error("$owner has no $name.")
    end
    write, add = Metal.ObjectiveC.Foundation.NSAutoreleasePool() do
        map((false, true)) do accumulate
            options = MTL.MTLCompileOptions()
            options.fastMathEnabled = true
            library = MTL.MTLLibrary(Metal.device(), _metal_pair_shader_source(rule; accumulate), options)
            MTL.MTLComputePipelineState(Metal.device(), MTL.MTLFunction(library, "fused_pair_blocks"))
        end
    end
    max_threads = Int(min(write.maxTotalThreadsPerThreadgroup, add.maxTotalThreadsPerThreadgroup))
    return (; write, add, max_threads)
end

const _metal_pair_shader_lock = ReentrantLock()
const _metal_pair_shaders = Dict{Any,Any}()   # packed rule -> pipelines, or the reason there are none
const _metal_pair_kernel_warned = Set{String}()   # fallback reasons already reported
const _metal_pair_kernel_status = Ref((kernel="julia", reason="no exterior assembly yet"))

"""
    metal_pair_kernel_status()

The pair kernel of the most recent fused exterior assembly in this process: `kernel` is `"msl"` or
`"julia"`, `reason` says why it is the Julia kernel.
"""
metal_pair_kernel_status() = lock(() -> _metal_pair_kernel_status[], _metal_pair_shader_lock)

# The Metal pipelines for one assembly, or `nothing` for the Julia kernel. A failed build is kept, so
# that a sweep does not compile again at every frequency, and each fallback reason warns once.
function _metal_pair_shader_for(k, rule, tile; build=_build_metal_pair_shader, cache=_metal_pair_shaders,
    warned=_metal_pair_kernel_warned)
    mode = _metal_pair_kernel_mode()
    lock(_metal_pair_shader_lock) do
        reason = ""
        if mode === :julia
            reason = "selected by $BEAT_METAL_PAIR_KERNEL_ENV"
        elseif !(k isa Float32)
            reason = "the Metal kernel is Float32 only"
        else
            shader = get!(cache, rule) do
                try
                    build(rule)
                catch exception
                    exception isa InterruptException && rethrow()
                    sprint(showerror, exception)
                end
            end
            if shader isa String
                reason = "the Metal kernel could not be built: $shader"
            elseif prod(tile) > shader.max_threads
                reason = "the Metal kernel allows $(shader.max_threads) threads per group, $(prod(tile)) requested"
            else
                _metal_pair_kernel_status[] = (kernel="msl", reason="")
                return shader
            end
        end
        mode === :msl && error("$BEAT_METAL_PAIR_KERNEL_ENV=msl, but $reason.")
        if mode === :auto && !(reason in warned)
            push!(warned, reason)
            @warn "Using the slower Julia pair kernel: $reason."
        end
        _metal_pair_kernel_status[] = (kernel="julia", reason=reason)
        return nothing
    end
end

# Encode one launch into Metal.jl's open command buffer, as `Metal.@metal` does (Metal.launch), so the
# order relative to the gather kernels stays as it is. `buffers` follow the kernel's buffer indices.
function _launch_metal_pair_shader!(pipeline, threads, groups, buffers::Tuple, parameters::MetalPairShaderParameters)
    MTL = Metal.MTL
    Metal.ObjectiveC.Foundation.NSAutoreleasePool() do
        queue = Metal.global_queue(Metal.device())
        try
            encoder = Metal.compute_encoder(queue)
            Metal.set_pipeline!(queue, encoder, pipeline)
            for (index, array) in enumerate(buffers)
                address = pointer(array)
                MTL.set_buffer!(encoder, address.buffer, address.offset, index)
            end
            value = Ref(parameters)
            GC.@preserve value MTL.set_bytes!(
                encoder, Ptr{Cvoid}(Base.unsafe_convert(Ptr{MetalPairShaderParameters}, value)),
                sizeof(MetalPairShaderParameters), length(buffers) + 1,
            )
            MTL.append_current_function!(encoder, MTL.MTLSize(groups), MTL.MTLSize(threads))
        catch
            # As Metal.launch: keep earlier launches of the batch, drop an otherwise empty one.
            Metal.end_encoder!(queue)
            if queue.nops == 0 && queue.cmdbuf !== nothing
                Metal.discard_open_cmdbuf!(queue, queue.cmdbuf)
            end
            rethrow()
        end
        # Metal.jl's profiler reads the name and sizes.
        operation = (kind=:kernel, name="fused_pair_blocks", threadgroups=MTL.MTLSize(groups), threads=MTL.MTLSize(threads))
        Metal.record_operation!(queue, buffers...; op=operation)
        Metal.maybe_autoflush!(queue)
    end
    return nothing
end
