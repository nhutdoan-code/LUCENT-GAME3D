// Nước trong nhìn từ ngoài: tia nước, giọt nước, bong bóng.
// Giọt nước là một thấu kính tròn: bẻ cong tia nhìn nên trong giọt thấy cảnh vật lộn ngược.
// Cảnh vật chung quanh được tính gọn: trời phía trên, rừng ngang tầm mắt, đất phía dưới.
#ifndef LUCENT_CLEAR_WATER_INCLUDED
#define LUCENT_CLEAR_WATER_INCLUDED

half3 Around(float3 d)
{
    half3 up = SampleSH(float3(0, 1, 0));
    half3 sky = lerp(up, unity_FogColor.rgb, 0.6) * 1.45;
    float turn = atan2(d.x, d.z);
    float trees = 0.30 + 0.10 * sin(turn * 5.0) + 0.07 * sin(turn * 13.0 + 1.0) + 0.04 * sin(turn * 31.0);
    half3 c = lerp(up * half3(0.17, 0.21, 0.16), sky, smoothstep(trees - 0.05, trees + 0.12, d.y));
    return lerp(up * half3(0.24, 0.26, 0.20), c, smoothstep(-0.10, 0.03, d.y));
}

// v: hướng tới mắt, n: mặt nước quay về phía mắt.
// a là độ đục: nhìn thẳng qua giữa giọt thì gần như trong suốt, càng ra mép ánh sáng càng bị bẻ nên càng rõ.
half4 ThroughWater(float3 v, float3 n, Light sun)
{
    float3 across = n - v * dot(n, v);
    float b = min(length(across), 0.985);
    float bend = 2.0 * (asin(b) - asin(b * 0.75)); // chiết suất của nước 1,33
    float3 seen = -v * cos(bend) - across / max(b, 0.001) * sin(bend);
    half fresnel = 0.02 + 0.98 * pow(1.0 - saturate(dot(n, v)), 5.0);
    half3 c = lerp(Around(seen) * 0.97, Around(reflect(-v, n)), fresnel);
    float3 halfway = normalize(sun.direction + v);
    half glint = pow(saturate(dot(n, halfway)), 180.0);
    return half4(c + sun.color * glint * 1.6, saturate(0.16 + 0.95 * b * b + fresnel + glint));
}

float SmoothNoise(float x, float seed)
{
    float i = floor(x), f = x - i;
    f = f * f * (3.0 - 2.0 * f);
    return lerp(RainHash(float2(i, seed)), RainHash(float2(i + 1.0, seed)), f) * 2.0 - 1.0;
}

#endif
