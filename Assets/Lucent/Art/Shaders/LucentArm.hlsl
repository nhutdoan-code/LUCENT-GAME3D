// Phần tô màu chung cho da tay và ống tay áo.
#ifndef LUCENT_ARM_INCLUDED
#define LUCENT_ARM_INCLUDED

// Độ lồi lõm từ ảnh, hệ trục suy ra từ đạo hàm nên model không cần lưu tangent.
float3 BumpFrom(float2 slope, float3 n0, float3 positionWS, float2 uv)
{
    float3 dpx = ddx(positionWS), dpy = ddy(positionWS);
    float2 dux = ddx(uv), duy = ddy(uv);
    float3 crossY = cross(dpy, n0), crossX = cross(n0, dpx);
    float3 tangent = crossY * dux.x + crossX * duy.x;
    float3 bitangent = crossY * dux.y + crossX * duy.y;
    float scale = rsqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-24));
    scale *= dot(cross(dpx, dpy), n0) < 0.0 ? -1.0 : 1.0;
    return normalize(n0 + (tangent * slope.x + bitangent * slope.y) * scale);
}

// Phản chiếu theo mặt nhám (GGX), trả về cường độ đã nhân góc chiếu.
half Shine(float3 n, float3 v, float3 l, float roughness, float f0)
{
    float3 h = normalize(l + v);
    float a = roughness * roughness, nh = saturate(dot(n, h)), nl = saturate(dot(n, l)), nv = max(dot(n, v), 0.05);
    float d = nh * nh * (a * a - 1.0) + 1.0;
    float k = a * 0.5;
    float shape = a * a / (3.14159 * d * d) / (4.0 * (nl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
    float fresnel = f0 + (1.0 - f0) * pow(1.0 - saturate(dot(l, h)), 5.0);
    return min(shape * fresnel, 8.0) * nl;
}

#endif
