// Draft: the production pair kernel (_metal_fused_pair_blocks_kernel!) in Metal Shading Language.
//
// Not part of the engine. One pass per mirror image, same formulas, inputs and block layout as the Julia
// kernel, so that a comparison measures the compiler path and nothing else.
//
// The host prepends these macros to the source:
//   RULE_COUNT                      points per triangle (1, 3 or 6)
//   RULE_XI, RULE_ETA, RULE_WEIGHT  comma-separated float literals
//   ACCUMULATE                      0: write the blocks, 1: add to them (mirror images)
//   USE_SINCOS                      0: sin and cos separately, 1: one sincos call
//
// Indices stored in the buffers are 1-based, as in Julia.

#include <metal_stdlib>
using namespace metal;

struct PairParameters {
    int element_count;
    int chunk_start;  // 1-based
    int chunk_count;
    int pair_stride;
    int face_count;
    int skip_mode;
    float k;
    float inverse_k;
    float sign[3];
    float curl_sign[3];
};

constant float rule_xi[RULE_COUNT] = {RULE_XI};
constant float rule_eta[RULE_COUNT] = {RULE_ETA};
constant float rule_weight[RULE_COUNT] = {RULE_WEIGHT};

static inline bool faces_share_vertex(device const int* faces, int test, int trial, int face_count) {
    for (int i = 0; i < 3; ++i) {
        const int corner = faces[test + i * face_count];
        for (int j = 0; j < 3; ++j) {
            if (corner == faces[trial + j * face_count]) return true;
        }
    }
    return false;
}

static inline bool in_pair_list(device const int* offsets, device const int* trials, int test, int trial) {
    for (int position = offsets[test] - 1; position < offsets[test + 1] - 1; ++position) {
        if (trials[position] == trial + 1) return true;
    }
    return false;
}

static inline void write_block(device float* blocks, int index, float value) {
#if ACCUMULATE
    blocks[index] += value;
#else
    blocks[index] = value;
#endif
}

kernel void fused_pair_blocks(
    device float* blocks [[buffer(0)]],
    device const float4* points [[buffer(1)]],
    device const float4* normals [[buffer(2)]],
    device const float* areas [[buffer(3)]],
    device const float4* curls [[buffer(4)]],
    device const int* faces [[buffer(5)]],
    device const int* elements [[buffer(6)]],
    device const int* pair_offsets [[buffer(7)]],
    device const int* singular_trials [[buffer(8)]],
    constant PairParameters& p [[buffer(9)]],
    uint2 position [[thread_position_in_grid]])
{
    const int test_position = int(position.x);
    const int trial_local = int(position.y);
    if (test_position >= p.element_count || trial_local >= p.chunk_count) return;
    const int test = elements[test_position] - 1;
    const int trial = elements[p.chunk_start - 1 + trial_local] - 1;
    const int base = test_position + p.element_count * trial_local;

    const bool skipped = p.skip_mode == 0
        ? faces_share_vertex(faces, test, trial, p.face_count)
        : p.skip_mode == 1 && in_pair_list(pair_offsets, singular_trials, test, trial);
    if (skipped) {
#if !ACCUMULATE
        for (int component = 0; component < 24; ++component) blocks[base + component * p.pair_stride] = 0.0f;
#endif
        return;
    }

    const float k = p.k;
    const float inverse_k = p.inverse_k;
    const float3 sign = float3{p.sign[0], p.sign[1], p.sign[2]};
    const float3 curl_sign = float3{p.curl_sign[0], p.curl_sign[1], p.curl_sign[2]};
    const float3 test_normal = normals[test].xyz;
    const float3 trial_normal = normals[trial].xyz * sign;
    const float jac_scale = 4.0f * areas[test] * areas[trial];
    const float curl_scale = inverse_k * k * k * dot(test_normal, trial_normal);

    float3 lhs_re[3] = {float3{0.0f, 0.0f, 0.0f}, float3{0.0f, 0.0f, 0.0f}, float3{0.0f, 0.0f, 0.0f}};
    float3 lhs_im[3] = {float3{0.0f, 0.0f, 0.0f}, float3{0.0f, 0.0f, 0.0f}, float3{0.0f, 0.0f, 0.0f}};
    float3 rhs_re = float3{0.0f, 0.0f, 0.0f};
    float3 rhs_im = float3{0.0f, 0.0f, 0.0f};
    float g_total_re = 0.0f;
    float g_total_im = 0.0f;

    // As in Julia, only the trial loop is unrolled.
#pragma clang loop unroll(disable)
    for (int test_q = 0; test_q < RULE_COUNT; ++test_q) {
        const float3 test_basis =
            float3{1.0f - rule_xi[test_q] - rule_eta[test_q], rule_xi[test_q], rule_eta[test_q]};
        const float3 point = points[test * RULE_COUNT + test_q].xyz;
        const float test_scale = rule_weight[test_q] * jac_scale;
        float s_re = 0.0f, s_im = 0.0f, a_re = 0.0f, a_im = 0.0f;
        float3 d_re = float3{0.0f, 0.0f, 0.0f};
        float3 d_im = float3{0.0f, 0.0f, 0.0f};
        float3 h_re = float3{0.0f, 0.0f, 0.0f};
        float3 h_im = float3{0.0f, 0.0f, 0.0f};

#pragma clang loop unroll(full)
        for (int q = 0; q < RULE_COUNT; ++q) {
            const float3 offset = points[trial * RULE_COUNT + q].xyz * sign - point;
            const float radius2 = dot(offset, offset);
            if (radius2 > 0.0f) {
                const float3 trial_basis = float3{1.0f - rule_xi[q] - rule_eta[q], rule_xi[q], rule_eta[q]};
                const float inv_radius = rsqrt(radius2);
                const float phase = k * (radius2 * inv_radius);
                const float scale = inv_radius * 0.07957747154594767f * (test_scale * rule_weight[q]);
#if USE_SINCOS
                float cosine;
                const float sine = sincos(phase, cosine);
#else
                const float cosine = cos(phase);
                const float sine = sin(phase);
#endif
                const float green_re = cosine * scale;
                const float green_im = sine * scale;
                const float grad_re = -green_re * inv_radius - green_im * k;
                const float grad_im = green_re * k - green_im * inv_radius;
                const float test_dot = -dot(offset, test_normal) * inv_radius;
                const float trial_dot = dot(offset, trial_normal) * inv_radius;
                s_re += green_re;
                s_im += green_im;
                a_re += grad_re * test_dot;
                a_im += grad_im * test_dot;
                d_re += trial_basis * (grad_re * trial_dot);
                d_im += trial_basis * (grad_im * trial_dot);
                h_re += trial_basis * green_re;
                h_im += trial_basis * green_im;
            }
        }

        rhs_re += test_basis * (-s_re + inverse_k * a_im);
        rhs_im += test_basis * (-s_im - inverse_k * a_re);
        g_total_re += s_re;
        g_total_im += s_im;
        const float3 u_re = curl_scale * h_im - d_re;
        const float3 u_im = -curl_scale * h_re - d_im;
        for (int column = 0; column < 3; ++column) {
            lhs_re[column] += test_basis * u_re[column];
            lhs_im[column] += test_basis * u_im[column];
        }
    }

    for (int column = 0; column < 3; ++column) {
        const float3 trial_curl = curls[trial * 3 + column].xyz * curl_sign;
        for (int row = 0; row < 3; ++row) {
            const float curl_product = dot(curls[test * 3 + row].xyz, trial_curl);
            const int component = row + 3 * column;
            write_block(blocks, base + component * p.pair_stride,
                lhs_re[column][row] - curl_product * (inverse_k * g_total_im));
            write_block(blocks, base + (component + 9) * p.pair_stride,
                lhs_im[column][row] + curl_product * (inverse_k * g_total_re));
        }
    }
    for (int row = 0; row < 3; ++row) {
        write_block(blocks, base + (row + 18) * p.pair_stride, rhs_re[row]);
        write_block(blocks, base + (row + 21) * p.pair_stride, rhs_im[row]);
    }
}
