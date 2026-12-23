# Sound of one horn for several waves entering at the throat, from one matrix per frequency.
#   julia -t 4 --startup-file=no --project=src/beat_engine/julia_local welle.jl WORKDIR...
#
# The engine's own CPU assembly, solver and field evaluation; only the normal velocity per triangle is ours. WORKDIR holds what
# rechnen.py wrote. Result: druck.bin (observer, wave, frequency).
#
# Wave with full angle A: on the flat throat disc (radius a) the air moves as in the field of a point source that lies
# d = a / tan(A / 2) behind the disc, so the edge lags behind the centre. A = 0 is the flat disc of the finder.
#
# Control with a known solution, when WORKDIR holds a file "kontrolle": the whole body, not only the disc, moves as in the field of that
# point source, so the sound outside must be the point source itself. Columns of druck.bin per A: solved, solved with the disc moving
# flat instead (must be wrong, or the control proves nothing), exact.
ENV["BLAB_BEAT_ENGINE_GPU_BACKEND"] = "cpu"
using LinearAlgebra, StaticArrays
include(joinpath(@__DIR__, "..", "..", "..", "..", "src", "beat_engine", "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
const T = Float32
const SOUND, DENSITY = 343.0, 1.21

"""Pressure and its gradient at x for a point source at s, time factor exp(+i omega t)."""
function point_source(x, s, k)
    r = norm(x - s)
    p = cis(-k * r) / r
    return p, -(im * k + 1 / r) * p / r * (x - s)
end

"""dp/dn of a point source on the middle of every triangle."""
point_flux(centres, normals, s, k) = [dot(n, point_source(x, s, k)[2]) for (x, n) in zip(centres, normals)]

"""Normal velocity per triangle, 1 at the centre of the disc."""
function velocity(angle, centres, normals, source, throat, k)
    w = ComplexF64.(source)
    angle == 0 && return w
    s = throat - SVector(0.0, 0.0, RADIUS[] / tand(angle / 2))
    w[source] .= point_flux(centres[source], normals[source], s, k) ./ point_source(throat, s, k)[2][3]
    return w
end
const RADIUS = Ref(0.0)

"""dp/dn on the whole body for the control: the disc gets it from `velocity`, or moves flat with the same mean."""
function control_flux(angle, centres, normals, source, throat, k)
    s = throat - SVector(0.0, 0.0, RADIUS[] / tand(angle / 2))
    q = point_flux(centres, normals, s, k)
    disc = velocity(angle, centres, normals, source, throat, k)[source] .* point_source(throat, s, k)[2][3]
    curved, flat = copy(q), copy(q)
    curved[source] .= disc
    flat[source] .= sum(disc) / length(disc)
    return curved, flat, s
end

function run(work)
    bin(name, type, columns) = reshape(reinterpret(type, read(joinpath(work, "$name.bin"))), columns, :)
    started = time()
    points = [SVector{3,Float64}(p...) for p in eachcol(bin("points", Float64, 3))]
    faces = [ntuple(i -> Int(f[i]) + 1, 3) for f in eachcol(bin("faces", Int64, 3))]
    tags = Int.(vec(bin("tags", Int64, 1)))
    observers = [SVector{3,Float64}(x...) for x in eachcol(bin("observers", Float64, 3))]
    frequencies, angles = vec(bin("frequencies", Float64, 1)), vec(bin("angles", Float64, 1))
    source = tags .== 2
    centres = [sum(points[i] for i in f) / 3 for f in faces]
    normals = [normalize(cross(points[f[2]] - points[f[1]], points[f[3]] - points[f[1]])) for f in faces]
    disc = unique(i for f in faces[source] for i in f)
    throat = SVector(0.0, 0.0, points[disc[1]][3])
    RADIUS[] = maximum(hypot(points[i][1], points[i][2]) for i in disc)
    control = isfile(joinpath(work, "kontrolle"))
    columns = control ? 3 * length(angles) : length(angles)

    mesh = BoundaryMesh([SVector{3,T}(p...) for p in points], faces, tags)
    p1, dp0, rule = build_p1_space(mesh), build_dp0_space(mesh), triangle_rule(T, 4)
    ident(b) = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, b; symmetry_mode=:xy)
    ipp, ipq = ident(:p1), ident(:dp0)
    singular = build_singular_correction_cache(mesh, 4, collect(eachindex(mesh.faces)))
    cache = build_beat_cpu_assembly_cache(mesh, p1, dp0, rule; singular_order=4, symmetry_mode=:xy)
    field = build_field_evaluation_cache(mesh, rule; symmetry_mode=:xy)
    observed = [SVector{3,T}(x...) for x in observers]
    out = Array{ComplexF64}(undef, length(observers), columns, length(frequencies))
    for (i, f) in enumerate(frequencies)
        omega = 2pi * f
        k = omega / SOUND
        scale = ComplexF64(neumann_scale(DENSITY, omega))
        if control
            fluxes = [control_flux(a, centres, normals, source, throat, k) for a in angles]
            for (j, (_, _, s)) in enumerate(fluxes)
                out[:, 3j, i] = [point_source(x, s, k)[1] for x in observers]
            end
            q = reduce(hcat, [hcat(curved, flat) for (curved, flat, _) in fluxes])
            targets = [c for c in 1:columns if c % 3 != 0]
        else
            q = reduce(hcat, [scale .* velocity(a, centres, normals, source, throat, k) for a in angles])
            targets = 1:columns
        end
        q = ComplexF32.(q)
        s = assemble_burton_miller_neumann_system_cpu(mesh, p1, dp0, q, T(k), rule; identity_p1_p1=ipp,
            identity_p1_dp0=ipq, singular_order=4, singular_cache=singular, cpu_cache=cache, symmetry_mode=:xy,
            regular_kernel=:simd, singular_kernel=BeatEngineCore.beat_cpu_singular_kernel())
        p = lu!(s.matrix) \ s.rhs
        for (j, target) in enumerate(targets)
            out[:, target, i] = evaluate_galerkin_field_cpu(observed, mesh, p[:, j], q[:, j], T(k), field; kernel=:simd)
        end
    end
    write(joinpath(work, "druck.bin"), out)
    println(basename(work), " ", length(faces), " Dreiecke, ", round(time() - started; digits=1), " s")
    flush(stdout)
end

BeatEngineCore.with_phasor_convention(POSITIVE_TIME_PHASOR) do
    foreach(run, ARGS)
end
