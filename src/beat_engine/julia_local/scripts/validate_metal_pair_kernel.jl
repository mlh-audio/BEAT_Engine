# GPU gate for the Metal source pair kernel: the exterior system assembled with it against the one
# assembled with the Julia pair kernel, on the same caches. Both sum the same terms in Float32, so the
# tolerance is rounding, as in validate_metal_fused_burton_miller.jl. Also checked: two assemblies with
# the Metal kernel are bit-identical, and a failed build falls back to the Julia kernel.
#
#   julia -t auto --startup-file=no --project=src/beat_engine/julia_metal \
#       src/beat_engine/julia_local/scripts/validate_metal_pair_kernel.jl
#
#   BLAB_VALIDATE_SYMMETRY       comma-separated arms of off | x | xy | ground (default all)
#   BLAB_VALIDATE_ORDERS         comma-separated regular quadrature orders (default 1,2,4: 1, 3 and 6 points)
#   BLAB_VALIDATE_FREQUENCY_HZ   default 2000
#   BLAB_VALIDATE_TOLERANCE      relative, for matrix, right-hand side and pressure (default 5e-6)
#
# `shader_build_s` is the time this process needed to compile the kernel. macOS keeps compiled shaders
# on disk, so the first run after a change of the kernel text shows the full cost and later runs less.

using LinearAlgebra, Random

include(joinpath(@__DIR__, "..", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
const BEC = BeatEngineCore

const MESHES = Dict(:off => "sample.msh", :ground => "sample.msh", :x => "sample_half.msh", :xy => "sample_quarter.msh")

list(name, default) = strip.(split(get(ENV, name, default), ","))
relative(actual, reference) = norm(actual - reference) / norm(reference)

function validate_arm(symmetry, order, frequency, tolerance)
    mesh = load_gmsh22_with_tags(joinpath(@__DIR__, "..", "test_meshes", MESHES[symmetry]), 0.001f0)
    mesh = snap_symmetry_planes(mesh, symmetry)
    validate_symmetry_fundamental_domain!(mesh, symmetry)
    p1, dp0 = build_p1_space(mesh), build_dp0_space(mesh)
    rule = triangle_rule(Float32, order)
    k = Float32(2pi) * frequency / 343.0f0
    singular = build_singular_correction_cache(mesh, 4)
    identity(column) = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, column; symmetry_mode=symmetry)
    identity_p1_p1, identity_p1_dp0 = identity(:p1), identity(:dp0)
    cache = build_metal_regular_assembly_cache(mesh, p1, dp0, rule; singular_order=4, symmetry_mode=symmetry)
    device_singular = build_metal_singular_correction_cache(singular)
    Random.seed!(20261222)
    neumann = randn(ComplexF32, dp0.global_dof_count, 2)

    function assemble(mode)
        withenv("BLAB_METAL_PAIR_KERNEL" => mode) do
            system = assemble_burton_miller_neumann_system_metal(
                mesh, p1, dp0, neumann, k, rule; device_cache=cache, singular_cache=singular,
                device_singular_cache=device_singular, identity_p1_p1, identity_p1_dp0,
                singular_order=4, symmetry_mode=symmetry,
            )
            BEC.METAL_MODULE.synchronize()
            result = (matrix=Array(system.matrix), rhs=Array(system.rhs))
            release_metal_burton_miller_system!(system)
            return result, BEC.metal_pair_kernel_status().kernel
        end
    end

    failures = String[]
    check(condition, text) = condition || push!(failures, text)
    reference, kernel = assemble("julia")
    check(kernel == "julia", "BLAB_METAL_PAIR_KERNEL=julia ran $kernel")
    shader, kernel = assemble("msl")
    check(kernel == "msl", "BLAB_METAL_PAIR_KERNEL=msl ran $kernel")
    check(assemble("msl")[1] == shader, "two assemblies with the Metal kernel differ")

    # As if the build had failed: the default mode must give exactly the Julia kernel's system.
    packed_rule = BEC._metal_packed_pair_tables_for(cache).rule
    pipelines = BEC._metal_pair_shaders[packed_rule]
    BEC._metal_pair_shaders[packed_rule] = "failure injected by the validation script"
    fallback, kernel = assemble("auto")
    BEC._metal_pair_shaders[packed_rule] = pipelines
    check(kernel == "julia" && fallback == reference, "the fallback does not reproduce the Julia kernel's system")
    check(assemble("auto")[2] == "msl", "the default does not select the Metal kernel")

    solve(system) = lu(system.matrix) \ system.rhs
    differences = (matrix=relative(shader.matrix, reference.matrix), rhs=relative(shader.rhs, reference.rhs),
        pressure=relative(solve(shader), solve(reference)))
    for (name, value) in pairs(differences)
        check(value <= tolerance, "$name differs by $value")
    end
    release_metal_singular_correction_cache!(device_singular)
    release_metal_regular_assembly_cache!(cache)
    println("symmetry=$symmetry points=$(length(rule.weights)) faces=$(length(mesh.faces)) ",
        join(("$name=$(round(value; sigdigits=2))" for (name, value) in pairs(differences)), " "),
        " max_threads=$(pipelines.max_threads) ", isempty(failures) ? "pass" : "FAIL: " * join(failures, "; "))
    return isempty(failures)
end

function main()
    metal = BEC.METAL_MODULE
    metal === nothing && error("Metal.jl did not load. Run this script with the julia_metal project.")
    metal.functional() || error("Metal.functional() is false.")
    println("device=$(metal.device().name) macOS=$(metal.macos_version())")
    flat(rule) = Tuple(Float32[first.(rule.points); last.(rule.points); rule.weights])
    println("shader_build_s=$(round(@elapsed(BEC._build_metal_pair_shader(flat(triangle_rule(Float32, 4)))); digits=3))")
    frequency = parse(Float32, get(ENV, "BLAB_VALIDATE_FREQUENCY_HZ", "2000"))
    tolerance = parse(Float64, get(ENV, "BLAB_VALIDATE_TOLERANCE", "5e-6"))
    passed = [validate_arm(Symbol(symmetry), parse(Int, order), frequency, tolerance)
              for symmetry in list("BLAB_VALIDATE_SYMMETRY", "off,x,xy,ground")
              for order in list("BLAB_VALIDATE_ORDERS", "1,2,4")]
    println("RESULT=", all(passed) ? "pass" : "fail")
    return all(passed) ? 0 : 1
end

exit(main())
