# Pressure for many displaced versions of one mesh with the engine's own fused CPU assembly, LU and field.
#   julia -t 4 --project=src/beat_engine/julia_local direkt.jl WORKDIR CASE...
# CASE names a file WORKDIR/direkt/CASE.points (metres); the result is WORKDIR/direkt/CASE.druck (observer, frequency).
ENV["BLAB_BEAT_ENGINE_GPU_BACKEND"] = "cpu"
using LinearAlgebra, StaticArrays
include(joinpath(@__DIR__, "..", "..", "..", "..", "src", "beat_engine", "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
const T = Float32
const MODE = Symbol(get(ENV, "SPIEGEL", "xy"))   # "x" for a half mesh
work = ARGS[1]
bin(name, type, columns) = reshape(reinterpret(type, read(joinpath(work, name))), columns, :)
faces = [ntuple(i -> Int(f[i]) + 1, 3) for f in eachcol(bin("faces.bin", Int64, 3))]
tags = Int.(vec(bin("tags.bin", Int64, 1)))
observers = [SVector{3,T}(x...) for x in eachcol(bin("observers.bin", Float64, 3))]
frequencies = vec(bin("frequencies.bin", Float64, 1))

BeatEngineCore.with_phasor_convention(POSITIVE_TIME_PHASOR) do
    for case in ARGS[2:end]
        started = time()
        mesh = BoundaryMesh([SVector{3,T}(p...) for p in eachcol(bin("direkt/$case.points", Float64, 3))], faces, tags)
        p1, dp0, rule = build_p1_space(mesh), build_dp0_space(mesh), triangle_rule(T, 4)
        ident(b) = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, b; symmetry_mode=MODE)
        ipp, ipq = ident(:p1), ident(:dp0)
        singular = build_singular_correction_cache(mesh, 4, collect(eachindex(mesh.faces)))
        cache = build_beat_cpu_assembly_cache(mesh, p1, dp0, rule; singular_order=4, symmetry_mode=MODE)
        field = build_field_evaluation_cache(mesh, rule; symmetry_mode=MODE)
        out = Matrix{ComplexF64}(undef, length(observers), length(frequencies))
        for (i, f) in enumerate(frequencies)
            omega = 2pi * f
            k = T(omega / 343.0)
            q = ComplexF32.(ComplexF64(neumann_scale(1.21, omega)) .* (tags .== 2))
            s = assemble_burton_miller_neumann_system_cpu(mesh, p1, dp0, reshape(q, :, 1), k, rule; identity_p1_p1=ipp,
                identity_p1_dp0=ipq, singular_order=4, singular_cache=singular, cpu_cache=cache, symmetry_mode=MODE,
                regular_kernel=:simd, singular_kernel=BeatEngineCore.beat_cpu_singular_kernel())
            out[:, i] = evaluate_galerkin_field_cpu(observers, mesh, (lu!(s.matrix) \ s.rhs)[:, 1], q, k, field)
        end
        write(joinpath(work, "direkt", "$case.druck"), out)
        println(case, " ", round(time() - started; digits=1), " s")
        flush(stdout)
    end
end
