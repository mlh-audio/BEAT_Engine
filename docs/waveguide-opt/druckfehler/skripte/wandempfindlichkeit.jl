# How the radiated pressure reacts to small normal shifts of a rigid wall, for every wall triangle at once.
#
#   julia -t 4 --project=src/beat_engine/julia_local wandempfindlichkeit.jl WORKDIR
#
# WORKDIR holds points.bin, faces.bin, tags.bin, observers.bin, near.bin, frequencies.bin, odd.bin from rechnen.py. The Burton-Miller matrix
# is the engine's own. By reciprocity the pressure at x is  p(x) = -int G g dS,  with G the field on the rigid horn of a
# point source at x and g = dp/dn on the piston. A wall shifted by d along its normal (into the air) gives
#   p'(x) = -int d (k^2 p G - grad p . grad G) dS        (first order, rigid wall or flat piston moving as a whole)
# and a piston shifted sideways by s along x gives  p'(x) = -g s int_rim cos(phi) G dl, with G odd in x.
ENV["BLAB_BEAT_ENGINE_GPU_BACKEND"] = "cpu"
using LinearAlgebra, StaticArrays
const ROOT = joinpath(@__DIR__, "..", "..", "..", "..")
include(joinpath(ROOT, "src", "beat_engine", "julia_local", "src", "BeatEngineCore.jl"))
using .BeatEngineCore
const B = BeatEngineCore
const T = Float32
const C = 343.0
const RHO = 1.21
const ORDER = 4
# Share of the averaged gradient, the rest is the constant one per triangle. Their errors at 16 kHz have opposite signs. Set on
# one horn against really moved mesh nodes, then checked on others: see BERICHT.md.
const NODAL = 0.25

work = ARGS[1]
bin(name, type, columns) = reshape(reinterpret(type, read(joinpath(work, name))), columns, :)
points = bin("points.bin", Float64, 3)
faces = bin("faces.bin", Int64, 3) .+ 1
tags = vec(bin("tags.bin", Int64, 1))
observers = bin("observers.bin", Float64, 3)
near = vec(bin("near.bin", Int64, 1)) .+ 1        # observers whose sensitivity is stored
frequencies = vec(bin("frequencies.bin", Float64, 1))
odd = vec(bin("odd.bin", Int64, 1)) .== 1

function prepare(swap::Bool, mode::Symbol)
    vertices = [swap ? SVector{3,T}(p[2], p[1], p[3]) : SVector{3,T}(p...) for p in eachcol(points)]
    order = swap ? (1, 3, 2) : (1, 2, 3)          # a mirrored mesh keeps its normals by turning the triangles
    mesh = BoundaryMesh(vertices, [ntuple(i -> Int(f[order[i]]), 3) for f in eachcol(faces)], Int.(tags))
    p1, dp0, rule = build_p1_space(mesh), build_dp0_space(mesh), triangle_rule(T, ORDER)
    ident(b) = assemble_l2_identity_matrix(mesh, p1, dp0, rule, :p1, b; symmetry_mode=mode)
    return (; mesh, p1, dp0, rule, mode, ipp=ident(:p1), ipq=ident(:dp0),
        singular=build_singular_correction_cache(mesh, ORDER, collect(eachindex(mesh.faces))),
        cache=build_beat_cpu_assembly_cache(mesh, p1, dp0, rule; singular_order=ORDER, symmetry_mode=mode),
        weights=B.p1_symmetry_orbit_weights(mesh, mode))
end

"Rows without the orbit weights, so systems with different images can be combined."
function system(s, q, k)
    r = assemble_burton_miller_neumann_system_cpu(s.mesh, s.p1, s.dp0, q, k, s.rule; identity_p1_p1=s.ipp,
        identity_p1_dp0=s.ipq, singular_order=ORDER, singular_cache=s.singular, cpu_cache=s.cache,
        symmetry_mode=s.mode, regular_kernel=:simd, singular_kernel=B.beat_cpu_singular_kernel())
    return r.matrix ./ s.weights, r.rhs ./ s.weights
end

"Tested field G + eta dG/dn of the point sources and their images; `sign_x` = -1 for the part odd in x."
function incident(mesh, rule, sources, k, eta, sign_x)
    rhs = zeros(ComplexF32, length(mesh.vertices), size(sources, 2))
    Threads.@threads for j in axes(sources, 2)
        for (e, face) in enumerate(mesh.faces), q in eachindex(rule.points)
            y = SVector{3,Float64}(B.local_to_global(mesh.face_vertices[e], rule.points[q]))
            n = SVector{3,Float64}(mesh.normals[e])
            value = 0.0im
            for sx in (1, -1), sy in (1, -1)
                d = y - SVector(sx * sources[1, j], sy * sources[2, j], sources[3, j])
                r = norm(d)
                green = cis(k * r) / (4pi * r)
                value += (sx == 1 ? 1 : sign_x) * green * (1 + eta * (im * k - 1 / r) * dot(d, n) / r)
            end
            basis = B.p1_values(rule.points[q])
            for i in 1:3
                rhs[face[i], j] += ComplexF32(value * basis[i] * rule.weights[q] * 2 * mesh.areas[e])
            end
        end
    end
    return rhs
end

"""
Surface gradient at the nodes, averaged over the triangles around them (more accurate than one constant value per
triangle). Piston and wall meet at a corner and are averaged apart.
"""
function nodal_gradient(mesh, wall, u)
    parts = Dict{Tuple{Int,Int},Tuple{Float64,SVector{3,ComplexF64}}}()
    for e in wall
        face, v = mesh.faces[e], mesh.face_vertices[e]
        A, n = Float64(mesh.areas[e]), SVector{3,Float64}(mesh.normals[e])
        slope = sum(ComplexF64(u[face[i]]) * cross(n, SVector{3,Float64}(v[mod1(i + 2, 3)] - v[mod1(i + 1, 3)])) for i in 1:3) / (2A)
        for node in face
            area, total = get(parts, (node, mesh.physical_tags[e]), (0.0, zero(SVector{3,ComplexF64})))
            parts[(node, mesh.physical_tags[e])] = (area + A, total + A * slope)
        end
    end
    return Dict(key => SVector{3,ComplexF64}(ntuple(a -> a < 3 && mesh.vertices[key[1]][a] == 0 ? 0.0im : total[a] / area, 3))
        for (key, (area, total)) in parts)
end

function sensitivity(mesh, wall, p, G, k)
    K = Matrix{ComplexF32}(undef, size(G, 2), length(wall))
    gp = nodal_gradient(mesh, wall, p)
    Threads.@threads for j in axes(G, 2)
        gg = nodal_gradient(mesh, wall, view(G, :, j))
        for (column, e) in enumerate(wall)
            face, tag, A = mesh.faces[e], mesh.physical_tags[e], Float64(mesh.areas[e])
            product(a, b) = A / 12 * (sum(sum(a[i] .* b[i]) for i in 1:3) + sum(sum(a) .* sum(b)))
            mass = product(ntuple(i -> ComplexF64(p[face[i]]), 3), ntuple(i -> ComplexF64(G[face[i], j]), 3))
            slope = product(ntuple(i -> gp[(face[i], tag)], 3), ntuple(i -> gg[(face[i], tag)], 3))
            v, n = mesh.face_vertices[e], SVector{3,Float64}(mesh.normals[e])
            edges = ntuple(i -> cross(n, SVector{3,Float64}(v[mod1(i + 2, 3)] - v[mod1(i + 1, 3)])) / (2A), 3)
            flat(u) = sum(ComplexF64(u[face[i]]) * edges[i] for i in 1:3)
            K[j, column] = -(k^2 * mass - NODAL * slope - (1 - NODAL) * A * sum(flat(p) .* flat(view(G, :, j))))
        end
    end
    return K
end

"Edges between piston and wall: node pairs, length, cosine of the azimuth."
function rim(mesh)
    owner = Dict{Tuple{Int,Int},Int}()
    edges = Tuple{Int,Int}[]
    for pass in (2, 1), e in eachindex(mesh.faces)
        mesh.physical_tags[e] == pass || continue
        f = mesh.faces[e]
        for (a, b) in ((f[1], f[2]), (f[2], f[3]), (f[3], f[1]))
            pass == 2 ? (owner[minmax(a, b)] = e) : haskey(owner, minmax(a, b)) && push!(edges, (a, b))
        end
    end
    return map(edges) do (a, b)
        va, vb = Float64.(mesh.vertices[a]), Float64.(mesh.vertices[b])
        m = (va + vb) / 2
        (a, b, norm(va - vb), m[1] / hypot(m[1], m[2]))
    end
end

BeatEngineCore.with_phasor_convention(POSITIVE_TIME_PHASOR) do
    even = prepare(false, :xy)
    mirrored = any(odd) ? prepare(true, :x) : nothing    # images in y only
    mesh = even.mesh
    wall = [e for e in eachindex(mesh.faces) if mesh.centroids[e][3] > -0.2 &&
        max(mesh.centroids[e][1], mesh.centroids[e][2]) < 0.2049 && mesh.normals[e][3] > -0.5]
    write(joinpath(work, "wall.bin"), Int64.(wall .- 1))
    edge = rim(mesh)
    println("Rand ", length(edge), " Kanten, Umfang ", 4e3 * sum(x[3] for x in edge), " mm")
    source = tags .== 2
    outside = [i for i in eachindex(mesh.vertices) if mesh.vertices[i][1] != 0]
    for (index, f) in enumerate(frequencies)
        out = joinpath(work, "f$(lpad(index, 2, '0')).bin")
        isfile(out) && continue
        started = time()
        omega = 2pi * f
        k = T(omega / C)
        ks, eta = Float64(outgoing_wavenumber(k)), ComplexF64(burton_miller_coupling(k))
        g = ComplexF64(neumann_scale(RHO, omega))
        q = reshape(ComplexF32.(g .* source), :, 1)
        A, b = system(even, q, k)
        assembled = time() - started
        factor = lu(A)
        p = factor \ b
        G = factor \ incident(mesh, even.rule, observers, ks, eta, 1)
        direct = -g .* vec(sum(sum(G[mesh.faces[e][i], :] for i in 1:3) .* (mesh.areas[e] / 3) for e in findall(source)))
        engine = evaluate_galerkin_field_cpu([SVector{3,T}(x...) for x in eachcol(observers)], mesh, p[:, 1], q[:, 1], k,
            build_field_evaluation_cache(mesh, even.rule; symmetry_mode=:xy))
        K = sensitivity(mesh, wall, p[:, 1], G[:, near], ks)
        disc = -g .* vec(sum((G[a, near] .+ G[c, near]) .* (l / 2) for (a, c, l, _) in edge))
        side = zeros(ComplexF64, length(near))
        if odd[index]
            Ay, _ = system(mirrored, q, k)
            Ao = 2 .* Ay .- A
            Go = zeros(ComplexF32, length(mesh.vertices), length(near))
            Go[outside, :] = lu(Ao[outside, outside]) \ incident(mesh, even.rule, observers[:, near], ks, eta, -1)[outside, :]
            side = -g .* vec(sum((Go[a, :] .+ Go[c, :]) .* (l / 2 * cosine) for (a, c, l, cosine) in edge))
        end
        open(out * ".part", "w") do io
            write(io, ComplexF64.(engine), ComplexF64.(direct), ComplexF64.(disc), ComplexF64.(side), K)
        end
        mv(out * ".part", out; force=true)
        println("$(round(Int, f)) Hz: $(round(assembled; digits=1)) s Matrix, $(round(time() - started; digits=1)) s gesamt, ",
            "Umkehrsatz ", maximum(abs.(direct .- engine)) / maximum(abs.(engine)))
        flush(stdout)
    end
end
