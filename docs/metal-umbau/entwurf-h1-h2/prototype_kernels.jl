# Draft pair kernels for H1 (mirror images in one pass) and H2 (several frequencies per pass).
#
# Not part of the engine. Evaluate this file inside BeatEngineCore on the Mac, or run
# check_prototype_cpu.jl to compare it with the production kernel on the CPU.
#
# The kernel evaluates all mirror images and NF frequencies of a pair and writes its blocks once,
# summed over the images:
#   blocks[base + (24 * (f - 1) + component) * pair_stride], component layout as in production.

# (sign_x, sign_y, determinant) per image, identity first, in the order of `symmetry_transforms`.
@inline _metal_image_signs(::Val{:off}) = ((1.0f0, 1.0f0, 1.0f0),)
@inline _metal_image_signs(::Val{:x}) = ((1.0f0, 1.0f0, 1.0f0), (-1.0f0, 1.0f0, -1.0f0))
@inline _metal_image_signs(::Val{:xy}) =
    ((1.0f0, 1.0f0, 1.0f0), (-1.0f0, 1.0f0, -1.0f0), (1.0f0, -1.0f0, -1.0f0), (-1.0f0, -1.0f0, 1.0f0))
@inline _metal_image_signs(::Val{:ground}) = ((1.0f0, 1.0f0, 1.0f0), (1.0f0, -1.0f0, -1.0f0))

# 1 for a regular pair, 0 for a pair the singular correction covers. Each image has its own list.
# `skip_mode` is 1 when image pairs are corrected and 2 when they are not, as in production.
@inline _metal_image_masks(::Tuple{}, ::Tuple{}, test_index, trial_index, skip_mode) = ()
@inline function _metal_image_masks(offsets::Tuple, trials::Tuple, test_index, trial_index, skip_mode)
    skipped = skip_mode == Int32(1) &&
        _metal_find_pair(offsets[1], trials[1], test_index, trial_index) != 0
    return (skipped ? 0.0f0 : 1.0f0,
        _metal_image_masks(Base.tail(offsets), Base.tail(trials), test_index, trial_index, skip_mode)...)
end

@inline _metal_all_zero(::Tuple{}) = true
@inline _metal_all_zero(masks::Tuple) = masks[1] == 0.0f0 && _metal_all_zero(Base.tail(masks))

# Per image: signs, mirrored trial normal, n . n', mask.
@inline _metal_image_data(::Tuple{}, ::Tuple{}, test_normal, trial_normal) = ()
@inline function _metal_image_data(signs::Tuple, masks::Tuple, test_normal, trial_normal)
    sign_x, sign_y, determinant = signs[1]
    nx, ny, nz = sign_x * trial_normal[1], sign_y * trial_normal[2], trial_normal[3]
    normal_product = test_normal[1] * nx + test_normal[2] * ny + test_normal[3] * nz
    return ((sign_x, sign_y, determinant, nx, ny, nz, normal_product, masks[1]),
        _metal_image_data(Base.tail(signs), Base.tail(masks), test_normal, trial_normal)...)
end

# Everything about a point pair that does not depend on frequency. It must be computed once here:
# the compiler does not merge repeated rsqrt calls.
@inline _metal_pair_geometry(::Tuple{}, point, trial_point, weight, test_normal) = ()
@inline function _metal_pair_geometry(images::Tuple, point, trial_point, weight, test_normal)
    sign_x, sign_y, _, nx, ny, nz, _, mask = images[1]
    Base.@fastmath begin
        dx = trial_point[1] * sign_x - point[1]
        dy = trial_point[2] * sign_y - point[2]
        dz = trial_point[3] - point[3]
        radius2 = dx * dx + dy * dy + dz * dz
        separated = radius2 > 0.0f0
        inv_radius = _metal_fast_rsqrt(separated ? radius2 : 1.0f0)
        scale = inv_radius * (0.07957747154594767f0 * weight) * (separated ? mask : 0.0f0)
        test_dot = -(dx * test_normal[1] + dy * test_normal[2] + dz * test_normal[3]) * inv_radius
        trial_dot = (dx * nx + dy * ny + dz * nz) * inv_radius
    end
    return ((radius2 * inv_radius, inv_radius, scale, test_dot, trial_dot),
        _metal_pair_geometry(Base.tail(images), point, trial_point, weight, test_normal)...)
end

# Sum over images at one point pair and one frequency.
#   u: coefficient of the trial basis in -D + (i/k) H without the curl term
#   v: -S - (i/k) K'
#   g: Green's function weighted with determinant * (sign_x, sign_y, 1), for the curl term. A mirrored
#      curl only changes signs per axis, so three complex sums replace one curl product per image.
@inline _metal_sum_images(sums, ::Tuple{}, ::Tuple{}, k, inverse_k) = sums
@inline function _metal_sum_images(sums, geometry::Tuple, images::Tuple, k, inverse_k)
    u_re, u_im, v_re, v_im, g = sums
    radius, inv_radius, scale, test_dot, trial_dot = geometry[1]
    sign_x, sign_y, determinant, _, _, _, normal_product, _ = images[1]
    Base.@fastmath begin
        phase = k * radius
        green_re = _metal_fast_cos(phase) * scale
        green_im = _metal_fast_sin(phase) * scale
        grad_re = -green_re * inv_radius - green_im * k
        grad_im = green_re * k - green_im * inv_radius
        u_re += -(grad_re * trial_dot) + normal_product * (k * green_im)
        u_im += -(grad_im * trial_dot) - normal_product * (k * green_re)
        v_re += -green_re + inverse_k * (grad_im * test_dot)
        v_im += -green_im - inverse_k * (grad_re * test_dot)
        weight_x, weight_y, weight_z = determinant * sign_x, determinant * sign_y, determinant
        g = (g[1] + weight_x * green_re, g[2] + weight_x * green_im,
            g[3] + weight_y * green_re, g[4] + weight_y * green_im,
            g[5] + weight_z * green_re, g[6] + weight_z * green_im)
    end
    return _metal_sum_images((u_re, u_im, v_re, v_im, g), Base.tail(geometry), Base.tail(images), k, inverse_k)
end

# One entry per frequency: (g, v_re, v_im, trial-basis sums re, trial-basis sums im).
@inline _metal_add_frequencies(::Tuple{}, geometry, images, ::Tuple{}, ::Tuple{}, basis) = ()
@inline function _metal_add_frequencies(inner::Tuple, geometry, images, ks::Tuple, inverse_ks::Tuple, basis)
    g, v_re, v_im, sum_re, sum_im = inner[1]
    u_re, u_im, v_re, v_im, g =
        _metal_sum_images((0.0f0, 0.0f0, v_re, v_im, g), geometry, images, ks[1], inverse_ks[1])
    Base.@fastmath begin
        sum_re += basis * u_re
        sum_im += basis * u_im
    end
    return ((g, v_re, v_im, sum_re, sum_im),
        _metal_add_frequencies(Base.tail(inner), geometry, images, Base.tail(ks), Base.tail(inverse_ks), basis)...)
end

@inline _metal_multi_trial_fold(inner, context, images, ks, inverse_ks, ::Val{0}, rc, rv::Val{R}) where {R} = inner
@inline function _metal_multi_trial_fold(inner, context, images, ks, inverse_ks, ::Val{Q}, rc, rv::Val{R}) where {Q,R}
    inner = _metal_multi_trial_fold(inner, context, images, ks, inverse_ks, Val(Q - 1), rc, rv)
    point, test_weight, test_normal, points4, trial_index = context
    xi = _metal_rule_xi(rc, rv, Q)
    eta = _metal_rule_eta(rc, rv, Q)
    @inbounds p = points4[(trial_index - Int32(1)) * Int32(R) + Int32(Q)]
    geometry = _metal_pair_geometry(images, point, (p[1].value, p[2].value, p[3].value),
        test_weight * _metal_rule_w(rc, rv, Q), test_normal)
    return _metal_add_frequencies(inner, geometry, images, ks, inverse_ks, SVector(1.0f0 - xi - eta, xi, eta))
end

const _METAL_ZERO_CURL_SUMS = (0.0f0, 0.0f0, 0.0f0, 0.0f0, 0.0f0, 0.0f0)

@inline _metal_inner_zero(::Tuple{}) = ()
@inline _metal_inner_zero(ks::Tuple) =
    ((_METAL_ZERO_CURL_SUMS, 0.0f0, 0.0f0, zero(SVector{3,Float32}), zero(SVector{3,Float32})),
        _metal_inner_zero(Base.tail(ks))...)

@inline _metal_outer_zero(::Tuple{}) = ()
@inline _metal_outer_zero(ks::Tuple) =
    ((zero(SVector{9,Float32}), zero(SVector{9,Float32}), zero(SVector{3,Float32}), zero(SVector{3,Float32}),
        _METAL_ZERO_CURL_SUMS), _metal_outer_zero(Base.tail(ks))...)

@inline _metal_basis_product(b, u) = SVector(
    b[1] * u[1], b[2] * u[1], b[3] * u[1],
    b[1] * u[2], b[2] * u[2], b[3] * u[2],
    b[1] * u[3], b[2] * u[3], b[3] * u[3],
)

# One 3x3 expansion per test point and frequency, after all images are summed.
@inline _metal_expand_test_point(::Tuple{}, ::Tuple{}, basis) = ()
@inline function _metal_expand_test_point(outer::Tuple, inner::Tuple, basis)
    lhs_re, lhs_im, rhs_re, rhs_im, g_total = outer[1]
    g, v_re, v_im, sum_re, sum_im = inner[1]
    Base.@fastmath begin
        lhs_re += _metal_basis_product(basis, sum_re)
        lhs_im += _metal_basis_product(basis, sum_im)
        rhs_re += basis * v_re
        rhs_im += basis * v_im
        g_total = map(+, g_total, g)
    end
    return ((lhs_re, lhs_im, rhs_re, rhs_im, g_total),
        _metal_expand_test_point(Base.tail(outer), Base.tail(inner), basis)...)
end

@inline _metal_curl_axis_products(test_curls, trial_curls, axis) = _metal_basis_product(
    (test_curls[1][axis].value, test_curls[2][axis].value, test_curls[3][axis].value),
    (trial_curls[1][axis].value, trial_curls[2][axis].value, trial_curls[3][axis].value),
)

@inline function _metal_face_curls(curls4, face)
    first = (face - Int32(1)) * Int32(3)
    @inbounds return (curls4[first + Int32(1)], curls4[first + Int32(2)], curls4[first + Int32(3)])
end

@inline _metal_store_frequencies!(blocks, base, stride, offset, ::Tuple{}, products, ::Tuple{}) = nothing
@inline function _metal_store_frequencies!(blocks, base, stride, offset, outer::Tuple, products, inverse_ks::Tuple)
    lhs_re, lhs_im, rhs_re, rhs_im, g = outer[1]
    inverse_k = inverse_ks[1]
    px, py, pz = products
    lhs_re -= px * (inverse_k * g[2]) + py * (inverse_k * g[4]) + pz * (inverse_k * g[6])
    lhs_im += px * (inverse_k * g[1]) + py * (inverse_k * g[3]) + pz * (inverse_k * g[5])
    _metal_store_block!(blocks, base, stride, offset, lhs_re)
    _metal_store_block!(blocks, base, stride, offset + Int32(9), lhs_im)
    _metal_store_block!(blocks, base, stride, offset + Int32(18), rhs_re)
    _metal_store_block!(blocks, base, stride, offset + Int32(21), rhs_im)
    return _metal_store_frequencies!(
        blocks, base, stride, offset + Int32(24), Base.tail(outer), products, Base.tail(inverse_ks))
end

@inline function _metal_store_zero_blocks!(blocks, base, stride, components)
    component = Int32(0)
    while component < components
        @inbounds blocks[base + component * stride] = 0.0f0
        component += Int32(1)
    end
    return nothing
end

@inline _metal_xyz(v) = (v[1].value, v[2].value, v[3].value)

# image_offsets / image_trials: one entry per mirror image, without the identity.
function _metal_fused_multi_pair_blocks_kernel!(
    blocks, points4, normals4, areas, curls4, faces, elements, rule_points, rule_weights,
    element_count::Int32, chunk_start::Int32, chunk_count::Int32, pair_stride::Int32,
    ks::NTuple{NF,Float32}, inverse_ks::NTuple{NF,Float32}, face_count::Int32, rc, rv::Val{R},
    image_offsets, image_trials, image_skip_mode::Int32, symmetry::Val,
) where {NF,R}
    position = thread_position_in_grid_2d()
    test_position = Int32(position.x)
    trial_local = Int32(position.y)
    (test_position > element_count || trial_local > chunk_count) && return nothing
    @inbounds test_index = Int32(elements[test_position])
    @inbounds trial_index = Int32(elements[chunk_start + trial_local - Int32(1)])
    base = test_position + element_count * (trial_local - Int32(1))
    masks = (_metal_faces_are_adjacent(faces, test_index, trial_index, face_count) ? 0.0f0 : 1.0f0,
        _metal_image_masks(image_offsets, image_trials, test_index, trial_index, image_skip_mode)...)
    _metal_all_zero(masks) && return _metal_store_zero_blocks!(blocks, base, pair_stride, Int32(24 * NF))
    @inbounds test_normal = _metal_xyz(normals4[test_index])
    @inbounds trial_normal = _metal_xyz(normals4[trial_index])
    images = _metal_image_data(_metal_image_signs(symmetry), masks, test_normal, trial_normal)
    @inbounds jac_scale = 4.0f0 * areas[test_index] * areas[trial_index]
    outer = _metal_outer_zero(ks)
    test_q = Int32(1)
    while test_q <= Int32(R)
        @inbounds xi = rule_points[test_q]
        @inbounds eta = rule_points[test_q + Int32(R)]
        @inbounds point = _metal_xyz(points4[(test_index - Int32(1)) * Int32(R) + test_q])
        @inbounds test_weight = rule_weights[test_q] * jac_scale
        inner = _metal_multi_trial_fold(_metal_inner_zero(ks), (point, test_weight, test_normal, points4, trial_index),
            images, ks, inverse_ks, rv, rc, rv)
        outer = _metal_expand_test_point(outer, inner, SVector(1.0f0 - xi - eta, xi, eta))
        test_q += Int32(1)
    end
    test_curls = _metal_face_curls(curls4, test_index)
    trial_curls = _metal_face_curls(curls4, trial_index)
    products = (_metal_curl_axis_products(test_curls, trial_curls, 1),
        _metal_curl_axis_products(test_curls, trial_curls, 2),
        _metal_curl_axis_products(test_curls, trial_curls, 3))
    return _metal_store_frequencies!(blocks, base, pair_stride, Int32(0), outer, products, inverse_ks)
end
