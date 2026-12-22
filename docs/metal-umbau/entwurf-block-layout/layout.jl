# One assembly of ENGINE (the original or a copy from make_copy.py): total, stages and a checksum of the result.
#
#   julia -t 8 --startup-file=no --project=$E/julia_metal layout.jl ENGINE MESH SYMMETRY [hz]

const ENGINE = abspath(expanduser(ARGS[1]))
const MESH = abspath(expanduser(ARGS[2]))
const SYMMETRY = Symbol(ARGS[3])
const HZ = length(ARGS) > 3 ? parse(Float32, ARGS[4]) : 4000.0f0
const REPEATS = 7

include(joinpath(ENGINE, "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
using Printf, SHA, Statistics
const B = BeatEngineCore
const Metal = B.METAL_MODULE

mesh = snap_symmetry_planes(load_gmsh22_with_tags(MESH, 0.001f0), SYMMETRY)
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

function assemble(; timing=nothing, checksum=false)
    system = assemble_burton_miller_neumann_system_metal(mesh, p1, dp0, q, k, rule;
        device_cache=cache, singular_cache=singular, device_singular_cache=dsingular,
        identity_cache=identities, singular_order=4, symmetry_mode=SYMMETRY, timing=timing)
    Metal.synchronize()
    digest = checksum ? bytes2hex(sha256(vcat(
        vec(reinterpret(UInt8, vec(Array(system.matrix)))), vec(reinterpret(UInt8, vec(Array(system.rhs)))))))[1:16] : ""
    release_metal_burton_miller_system!(system)
    return digest
end

digest = assemble(; checksum=true)
totals = [@elapsed(assemble()) for _ in 1:REPEATS]
ENV["BLAB_METAL_GATHER_TIMING"] = "1"
runs = map(1:REPEATS) do _
    timing = Dict{String,Float64}()
    assemble(; timing=timing)
    timing
end
stage(name) = median(run["metal_fused_fused_" * name] for run in runs)
@printf("%-14s total %.4f (%.4f to %.4f)  pairs %.4f  lhs %.4f  rhs %.4f  sha %s\n", basename(ENGINE),
    median(totals), extrema(totals)..., stage("pairs"), stage("lhs"), stage("rhs"), digest)
