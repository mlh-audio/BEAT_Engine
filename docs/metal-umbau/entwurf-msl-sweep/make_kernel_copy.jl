# Copy the engine and give the copy another pair kernel for whole sweeps. Repository and installation stay untouched.
#
#   julia --startup-file=no make_kernel_copy.jl ENGINE_DIR TARGET_DIR msl|julia
#
#   msl    the Metal Shading Language kernel of ../entwurf-h1-h2/pair_kernel.metal, compiled at first use and encoded
#          into Metal.jl's open batch, so that the order of all launches stays as it is
#   julia  today's kernel with the two things the MSL kernel also has: fast math in the whole kernel (today only in
#          the trial loop) and the rule of the test loop as constants (today read from device buffers)
#
# Only the exterior assembly changes; the coupled one (cram) keeps today's kernel. Both variants may reorder sums, so
# check the pressure with `bench.py check --mode reorder`.

include(joinpath(@__DIR__, "..", "entwurf-h1-h2", "kernel_variants.jl"))

const LAUNCH = "groups=(cld(element_count, tile_x), cld(chunk_count, tile_y)) _metal_fused_pair_blocks_kernel!("

swap(text, old, new, count=1) = _replace_exactly(text, old, new, count)

function fast_julia_source(directory)
    text = pair_kernel_variant_source(directory; suffix="fast", sincos=false, fma=true)
    # every vector sum element by element, because @fastmath does not reach into SVector arithmetic
    text = text[first(findfirst("@inline _metal_fast_packed_trial_fold", text)):end]
    text = swap(text, "test_xi = rule_points[test_q]", "test_xi = _metal_rule_xi(rc, rv, test_q)")
    text = swap(text, "test_eta = rule_points[test_q + Int32(R)]", "test_eta = _metal_rule_eta(rc, rv, test_q)")
    text = swap(text, "test_weight = rule_weights[test_q]", "test_weight = _metal_rule_w(rc, rv, test_q)")
    text = swap(text, "tb1 = one(k) - test_xi - test_eta", "tb1 = Base.@fastmath one(k) - test_xi - test_eta")
    text = swap(text, "test_weight * jac_scale, k,", "Base.@fastmath(test_weight * jac_scale), k,")
    text = swap(text, "(-s_re + inverse_k * a_im)", "Base.@fastmath(-s_re + inverse_k * a_im)")
    text = swap(text, "(-s_im - inverse_k * a_re)", "Base.@fastmath(-s_im - inverse_k * a_re)")
    text = swap(text, "g_total_re += s_re", "g_total_re = Base.@fastmath g_total_re + s_re")
    text = swap(text, "g_total_im += s_im", "g_total_im = Base.@fastmath g_total_im + s_im")
    text = swap(text, "u_re = -d_re + curl_scale * h_im", "u_re = _metal_draft_combine(curl_scale, h_im, d_re)")
    text = swap(text, "u_im = -d_im - curl_scale * h_re", "u_im = _metal_draft_combine(-curl_scale, h_re, d_im)")
    text = swap(text, "normal_product = test_nx", "normal_product = Base.@fastmath test_nx")
    text = swap(text, "jac_scale = T(4)", "jac_scale = Base.@fastmath T(4)")
    text = swap(text, "curl_scale = inverse_k *", "curl_scale = Base.@fastmath inverse_k *")
    text = swap(text, "curl_products = SVector(", "curl_products = Base.@fastmath SVector(")
    text = swap(text, "lhs_re -= curl_products * (inverse_k * g_total_im)",
        "lhs_re = _metal_draft_sum9(curl_products, Base.@fastmath(-(inverse_k * g_total_im)), lhs_re)")
    text = swap(text, "lhs_im += curl_products * (inverse_k * g_total_re)",
        "lhs_im = _metal_draft_sum9(curl_products, Base.@fastmath(inverse_k * g_total_re), lhs_im)")
    return """

    # --- draft, not part of the engine ---
    @inline _metal_draft_muladd(v, s, sum) = Base.@fastmath SVector(sum[1] + v[1] * s, sum[2] + v[2] * s, sum[3] + v[3] * s)
    @inline _metal_draft_combine(c, h, d) = Base.@fastmath SVector(c * h[1] - d[1], c * h[2] - d[2], c * h[3] - d[3])
    @inline _metal_draft_outer_muladd(b, u, sum) = Base.@fastmath SVector(
        sum[1] + b[1] * u[1], sum[2] + b[2] * u[1], sum[3] + b[3] * u[1],
        sum[4] + b[1] * u[2], sum[5] + b[2] * u[2], sum[6] + b[3] * u[2],
        sum[7] + b[1] * u[3], sum[8] + b[2] * u[3], sum[9] + b[3] * u[3])
    @inline _metal_draft_sum9(v, s, sum) = Base.@fastmath SVector(
        sum[1] + v[1] * s, sum[2] + v[2] * s, sum[3] + v[3] * s, sum[4] + v[4] * s, sum[5] + v[5] * s,
        sum[6] + v[6] * s, sum[7] + v[7] * s, sum[8] + v[8] * s, sum[9] + v[9] * s)
    """ * text
end

const MSL_LAUNCH = raw"""

# --- draft, not part of the engine ---
include("kernel_variants.jl")

const _MSL_PAIR_PIPELINES = Dict{Any,Any}()

function _msl_pair_pipeline(rule, accumulate::Bool)
    get!(_MSL_PAIR_PIPELINES, (rule, accumulate)) do
        options = Metal.MTL.MTLCompileOptions()
        options.fastMathEnabled = true
        source = pair_kernel_metal_source(rule; accumulate, sincos=false)
        library = Metal.MTL.MTLLibrary(Metal.device(), source, options)
        Metal.MTL.MTLComputePipelineState(Metal.device(), Metal.MTL.MTLFunction(library, "fused_pair_blocks"))
    end
end

# Takes the arguments of _metal_fused_pair_blocks_kernel!.
function _msl_pair_blocks!(threads, groups, blocks, points4, normals4, areas, curls4, faces, elements,
        rule_points, rule_weights, element_count, chunk_start, chunk_count, pair_stride, k, inverse_k, face_count,
        ::Val{RC}, ::Val{R}, pair_offsets, trial_indices, skip_mode, sx, sy, sz, cx, cy, cz, ::Val{ACC}) where {RC,R,ACC}
    MTL = Metal.MTL
    pipeline = _msl_pair_pipeline(RC, ACC)
    prod(threads) <= pipeline.maxTotalThreadsPerThreadgroup || error("Threadgroup too large for the Metal kernel.")
    buffers = (blocks, points4, normals4, areas, curls4, faces, elements, pair_offsets, trial_indices)
    queue = Metal.global_queue(Metal.device())
    encoder = Metal.compute_encoder(queue)
    Metal.set_pipeline!(queue, encoder, pipeline)
    for (index, array) in enumerate(buffers)
        address = pointer(array)
        MTL.set_buffer!(encoder, address.buffer, address.offset, index)
    end
    value = Ref(PairParameters(element_count, chunk_start, chunk_count, pair_stride, face_count, skip_mode,
        k, inverse_k, (sx, sy, sz), (cx, cy, cz)))
    GC.@preserve value MTL.set_bytes!(
        encoder, Ptr{Cvoid}(Base.unsafe_convert(Ptr{PairParameters}, value)), sizeof(PairParameters), 10)
    MTL.append_current_function!(encoder, MTL.MTLSize(groups), MTL.MTLSize(threads))
    Metal.record_operation!(queue, buffers...)
    Metal.maybe_autoflush!(queue)
    return nothing
end
"""

function main(engine, target, variant)
    variant in ("msl", "julia") || error("The variant must be msl or julia.")
    ispath(target) && error("$target exists already.")
    cp(engine, target)
    directory = joinpath(target, "julia_local", "src")
    launcher = joinpath(directory, "BeatEngineMetalBurtonMiller.jl")
    kernels = joinpath(directory, "BeatEngineMetalFusedKernels.jl")
    text = read(launcher, String)
    if variant == "msl"
        draft = joinpath(@__DIR__, "..", "entwurf-h1-h2")
        foreach(name -> cp(joinpath(draft, name), joinpath(directory, name)), ("kernel_variants.jl", "pair_kernel.metal"))
        addition = MSL_LAUNCH
        text = swap(text, "Metal.@metal threads=(tile_x, tile_y) " * LAUNCH,
            "_msl_pair_blocks!((tile_x, tile_y), (cld(element_count, tile_x), cld(chunk_count, tile_y)), ")
    else
        addition = fast_julia_source(directory)
        text = swap(text, LAUNCH, replace(LAUNCH, "_metal_fused" => "_metal_fast_fused"))
    end
    write(launcher, text)
    open(io -> write(io, addition), kernels, "a")
    println(target)
end

main(abspath.(expanduser.(ARGS[1:2]))..., ARGS[3])
