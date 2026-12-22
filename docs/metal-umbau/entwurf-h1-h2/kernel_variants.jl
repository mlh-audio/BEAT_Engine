# Shared by check_prototype_cpu.jl and compare_kernels_metal.jl: Julia variants of the production pair
# kernel, derived from the engine's own source text, and the macros for pair_kernel.metal.

# Every fixed text must occur exactly `count` times, so an engine change cannot silently drop a variant.
function _replace_exactly(text, pattern, replacement, count)
    found = length(collect(eachmatch(pattern isa Regex ? pattern : Regex("\\Q" * pattern * "\\E"), text)))
    found == count || error("Expected $count matches of $(repr(pattern)) in the engine source, found $found.")
    return replace(text, pattern => replacement)
end

# Source of the packed trial fold, the test loop and the pair kernel under new names.
#   sincos: one FastMath.sincos_fast call instead of separate sin and cos
#   fma:    fused multiply-add for the 3-vector sums, which the engine writes without fast-math flags
function pair_kernel_variant_source(source_directory; suffix, sincos::Bool, fma::Bool)
    packed = read(joinpath(source_directory, "BeatEngineMetalPackedPairs.jl"), String)
    fused = read(joinpath(source_directory, "BeatEngineMetalFusedKernels.jl"), String)
    fold_start = first(findfirst("@inline _metal_packed_trial_fold", packed))
    kernel_start = first(findfirst("@inline function _metal_fused_packed_test_loop", fused))
    kernel_stop = first(findfirst("@inline function _metal_add_block!", fused)) - 1
    text = packed[fold_start:end] * "\n" * fused[kernel_start:kernel_stop]
    for name in ("_metal_packed_trial_fold", "_metal_packed_trial_term", "_metal_fused_packed_test_loop",
        "_metal_fused_pair_blocks_kernel!")
        text = replace(text, name => replace(name, "_metal" => "_metal_" * suffix; count=1))
    end
    if sincos
        text = _replace_exactly(text, "green_re = _metal_fast_cos(phase) * green_scale",
            "sine, cosine = Base.FastMath.sincos_fast(phase)\n        green_re = cosine * green_scale", 1)
        text = _replace_exactly(text, "green_im = _metal_fast_sin(phase) * green_scale", "green_im = sine * green_scale", 1)
    end
    if fma
        text = _replace_exactly(text, r"([dh]_(?:re|im)) \+= rb \* (.+)",
            s"\1 = _metal_draft_muladd(rb, \2, \1)", 4)
        text = _replace_exactly(text, r"(rhs_(?:re|im)) \+= test_basis \* (.+)",
            s"\1 = _metal_draft_muladd(test_basis, \2, \1)", 2)
        text = _replace_exactly(text, r"(lhs_(?:re|im)) \+= SVector\(\n.*\n.*\n.*\n\s*\)",
            s"\1 = _metal_draft_outer_muladd(test_basis, @U@\1, \1)", 2)
        text = replace(text, "@U@lhs_re" => "u_re", "@U@lhs_im" => "u_im")
        text = """
        @inline _metal_draft_muladd(v, s, sum) =
            SVector(muladd(v[1], s, sum[1]), muladd(v[2], s, sum[2]), muladd(v[3], s, sum[3]))
        @inline _metal_draft_outer_muladd(b, u, sum) = SVector(
            muladd(b[1], u[1], sum[1]), muladd(b[2], u[1], sum[2]), muladd(b[3], u[1], sum[3]),
            muladd(b[1], u[2], sum[4]), muladd(b[2], u[2], sum[5]), muladd(b[3], u[2], sum[6]),
            muladd(b[1], u[3], sum[7]), muladd(b[2], u[3], sum[8]), muladd(b[3], u[3], sum[9]))
        """ * text
    end
    return text
end

# `rule` is the packed tuple (xi..., eta..., weights...).
function pair_kernel_metal_source(rule; accumulate::Bool, sincos::Bool)
    count = length(rule) ÷ 3
    literals(first) = join((string(Float32(rule[first+q]), "f") for q in 0:count-1), ", ")
    return join((
        "#define RULE_COUNT $count",
        "#define RULE_XI $(literals(1))",
        "#define RULE_ETA $(literals(1 + count))",
        "#define RULE_WEIGHT $(literals(1 + 2count))",
        "#define ACCUMULATE $(Int(accumulate))",
        "#define USE_SINCOS $(Int(sincos))",
        read(joinpath(@__DIR__, "pair_kernel.metal"), String),
    ), "\n")
end

# Same memory layout as PairParameters in pair_kernel.metal.
struct PairParameters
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
