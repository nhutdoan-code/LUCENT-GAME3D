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

// ---------------------------------------------------------------- Giọt mưa rơi xuống mặt nước
// Số giọt theo phân bố Marshall - Palmer: N(D) = 8000 exp(-4,1 R^-0,21 D), R là mm mưa mỗi giờ.
// Trả về số giọt to hơn D mm rơi xuống 1 m2 mỗi giây; speed là tốc độ rơi của cỡ giọt ấy.
float DropsLargerThan(float mm, float speed)
{
    float perHour = max(40.0 * _LucentRain.x * _LucentRain.x, 0.05), narrow = 4.1 * pow(perHour, -0.21);
    return 8000.0 / narrow * exp(-narrow * mm) * speed;
}

// Mỗi lớp là một lưới ô, mỗi ô lâu lâu hứng một giọt ở chỗ ngẫu nhiên. Lớp 0-2: giọt trên 3 mm; 3-4: 2 tới 3 mm; 5-6: 1 tới 2 mm.
float RainCell(int k) { return k == 0 ? 0.300 : k == 1 ? 0.262 : k == 2 ? 0.337 : k == 3 ? 0.163 : k == 4 ? 0.146 : k == 5 ? 0.087 : 0.079; }
float RainPeriod(int k) { return k < 3 ? 0.62 : k < 5 ? 0.42 : 0.27; }
float2 RainShift(int k) { return float2(0.37, 0.71) * k + float2(3.1, 1.7); }

float RainChance(int k)
{
    if (k < 3) return saturate(DropsLargerThan(3.0, 8.3) / 57.0);
    if (k < 5) return saturate(DropsLargerThan(2.0, 7.3) / 200.0);
    return saturate(DropsLargerThan(1.0, 5.5) / 1090.0);
}

// Giọt vừa rơi vào ô id: chỗ chạm (trong ô, 0..1), đã bao nhiêu giây, to nhỏ 0..1. Trả về false nếu lượt này không có giọt.
bool RainHit(float2 id, int k, float chance, out float2 at, out float age, out float size)
{
    float clock = _LucentRain.w / RainPeriod(k) + RainHash(id + k * 17.0) * 8.0, turn = floor(clock);
    float2 seed = id + float2(turn * 1.7, turn * 2.3) + k * 5.0;
    age = (clock - turn) * RainPeriod(k);
    at = 0.36 + 0.28 * float2(RainHash(seed + 3.0), RainHash(seed + 9.0));
    size = RainHash(seed + 31.0);
    size *= size; // giọt nhỏ nhiều hơn giọt to
    return RainHash(seed + 5.0) < chance;
}

// Sóng tròn sau khi giọt chạm nước. Mỗi bước sóng đi với tốc độ nhóm riêng (trọng lực và sức căng mặt ngoài):
// chậm nhất là 0,178 m/s với sóng dài 4 cm, sóng càng ngắn chạy càng nhanh, nên vòng ngoài mau và mảnh, vòng trong thưa.
// k(u) và pha F(u) khớp từ hệ thức omega^2 = g k + (sigma / rho) k^3. crater: bán kính hố nước, mét. pixel: một điểm ảnh rộng bao nhiêu mét.
float RingSlope(float r, float t, float crater, float pixel)
{
    float slope = 0.0;
    float x = r / max(t, 0.012) - 0.1776;
    if (x > 0.0 && t > 0.03)
    {
        float q = sqrt(x), k = 143.0 + 638.5 * q + 1048.9 * x + 6818.0 * x * x;
        float phase = (-14.80 + x * (143.0 + 425.7 * q + 524.5 * x + 2272.8 * x * x)) * t;
        float c = k * crater * 0.31;
        // Hố rộng thì sinh sóng dài; độ nhớt làm sóng ngắn tắt trước.
        slope = 2.4 * cos(phase) * c * c * exp(-0.55 * c * c) * exp(-2.0e-6 * k * k * t) * sqrt(crater / (r + crater)) * exp(-t * 2.2) * smoothstep(0.0, 0.012, x);
        slope *= smoothstep(2.8, 1.3, k * pixel);
    }
    // Ngay chỗ chạm: mặt nước lõm thành hố rồi dội lên thành gò.
    float w = crater * (0.55 + 6.0 * min(t, 0.08));
    slope += r / w * exp(-r * r / (w * w)) * 2.2 * (t < 0.045 ? smoothstep(0.0, 0.012, t) : -0.8 * smoothstep(0.045, 0.06, t) * smoothstep(0.17, 0.09, t));
    return slope;
}

// Độ dốc mặt nước do mưa. q: tọa độ mét gắn với dòng nước, để vòng sóng trôi theo dòng.
float2 RainOnWater(float2 q, float pixel)
{
    float2 total = 0.0;
    for (int k = 0; k < 7; k++)
    {
        if (k > 4 && pixel > 0.0050 || k > 2 && pixel > 0.010) break;
        float cell = RainCell(k), age, size;
        float2 c = q / cell + RainShift(k), id = floor(c), at;
        if (!RainHit(id, k, RainChance(k), at, age, size)) continue;
        float2 d = (c - id - at) * cell;
        float r = max(length(d), 0.0005);
        float crater = k < 3 ? 0.0085 + 0.0055 * size : k < 5 ? 0.0060 + 0.0020 * size : 0.0036 + 0.0018 * size;
        float inside = smoothstep(0.36 * cell, 0.24 * cell, r), last = smoothstep(RainPeriod(k), RainPeriod(k) * 0.8, age);
        total += d / r * RingSlope(r, age, crater, pixel) * inside * last * (k < 3 ? 1.0 : k < 5 ? 0.75 : 0.5);
    }
    return total;
}

#endif
