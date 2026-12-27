// Mưa và độ ướt, dùng chung cho mọi shader của Lucent. RainSky.cs ghi các giá trị này mỗi khung hình.
#ifndef LUCENT_RAIN_INCLUDED
#define LUCENT_RAIN_INCLUDED

float4 _LucentRain; // x: mưa lớn chừng nào, y: độ ướt, z: vũng nước đầy chừng nào, w: đồng hồ riêng của mưa

float _LucentBed;   // đất quanh gốc bồ công anh ướt chừng nào, theo thanh Nước của cây

float RainHash(float2 p)
{
    float3 q = frac(float3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return frac((q.x + q.y) * q.z);
}

// Dưới mái nhà thì khô: 1 là được che. Phải khớp với RainSpots.Sheltered và build_environment.house().
float Sheltered(float3 p)
{
    float house = step(abs(p.x + 2.0), 4.20) * step(-18.1, p.z) * step(p.z, -8.35) * step(p.y, 6.28 - 0.8693 * abs(p.x + 2.0));
    float wing = step(-10.05, p.x) * step(p.x, -5.5) * step(abs(p.z + 13.0), 3.05) * step(p.y, 4.92 - 0.8693 * abs(p.z + 13.0));
    return max(house, wing);
}

// Mặt quay xuống ít ướt hơn mặt hứng mưa.
half Wetness(float3 p, float3 n) { return _LucentRain.y * (1.0 - Sheltered(p)) * saturate(0.62 + 0.55 * n.y); }

// Độ dốc mặt nước do các vòng tròn giọt mưa tạo ra.
float2 RainRings(float2 p, float cell)
{
    float2 slope = 0.0;
    for (int k = 0; k < 3; k++)
    {
        float2 q = p / cell + k * float2(0.37, 0.71);
        float2 id = floor(q);
        float clock = _LucentRain.w * 1.15 + RainHash(id + k * 17.0);
        float turn = floor(clock), age = clock - turn;
        float2 center = 0.28 + 0.44 * float2(RainHash(id + turn * 1.7 + 3.0), RainHash(id + turn * 2.3 + 9.0));
        float2 d = frac(q) - center;
        float r = max(length(d), 0.001);
        float away = r - age * 0.30;
        float falls = step(RainHash(id + turn * 3.1 + 5.0), 0.25 + 0.75 * _LucentRain.x) * step(0.02, _LucentRain.x);
        slope += d / r * sin(away * 70.0) * exp(-away * away * 700.0) * (1.0 - age) * (1.0 - age) * falls * step(r, 0.28 + 0.02);
    }
    return slope;
}

#endif
