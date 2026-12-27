// Dòng suối nhỏ trong sân: dùng chung cho nền đất, cỏ, nền rừng và mặt nước. Phải khớp với Brook.cs.
#ifndef LUCENT_BROOK_INCLUDED
#define LUCENT_BROOK_INCLUDED

float4 _LucentFlow;  // x: tốc độ trung bình của mặt nước (m/s), y: đồng hồ, z: suối dài bao nhiêu mét
float4 _LucentBrook; // x: 1 khi suối đã có, y: nước sâu bao nhiêu mét, z: độ đục 0..1, w: quãng đường nước đã trôi

float BrookNarrow(float z)
{
    float gate = (z - 10.0) / 1.4;
    return 1.0 - 0.30 * exp(-gate * gate) - 0.34 * smoothstep(5.0, 6.6, -z) - 0.20 * smoothstep(7.3, 8.1, -z) - 0.15 * smoothstep(19.5, 21.0, z);
}

// Từ tim suối ra tới mép cỏ. side: -1 bờ trái, 1 bờ phải.
float BrookBank(float z, float side)
{
    return (1.26 + 0.20 * sin(z * 0.83 + 1.0 + side * 1.3) + 0.09 * sin(z * 2.3 + side * 2.0) + 0.04 * sin(z * 5.3 + side)) * BrookNarrow(z);
}

float BrookMeanBed(float z) { return -0.25 - 0.0034 * (22.4 - z); }
float BrookSurface(float z) { return BrookMeanBed(z) + _LucentBrook.y; }

// Khoảng cách có dấu tới tim suối. Ở xa suối, hoặc suối chưa có, trả về 99.
float BrookAcross(float2 p)
{
    if (_LucentBrook.x < 0.5 || p.y > 22.4 || p.y < -9.7) return 99.0;
    float up = max(p.y - 9.0, 0.0), down = max(-p.y, 0.0);
    float center = 4.12 + 0.34 * sin(p.y * 0.50 + 1.1) + 0.10 * sin(p.y * 1.17) + 0.060 * up * up + 0.105 * down * down;
    float k = 0.170 * cos(p.y * 0.50 + 1.1) + 0.117 * cos(p.y * 1.17) + 0.12 * up - 0.21 * down;
    return (p.x - center) / sqrt(1.0 + k * k);
}

// Độ cao lòng suối so với mặt sân, số âm.
float BrookHeight(float s, float z)
{
    // Hai đầu thoải dần lên mặt đất, nước chui vào dưới rêu.
    float ends = smoothstep(0.0, 1.1, 22.4 - z) * smoothstep(0.0, 1.1, z + 9.7);
    float bank = BrookBank(z, s < 0.0 ? -1.0 : 1.0);
    return (BrookMeanBed(z) - 0.045 * sin(z * 0.9 + 0.4)) * ends * (1.0 - smoothstep(0.40 * bank, bank, abs(s)));
}

float BrookMud(float s, float z)
{
    float o = s - BrookBank(z, 1.0);
    return smoothstep(0.15, 0.45, sin(z * 0.9 + 0.6)) * smoothstep(-0.40, -0.20, o) * (1.0 - smoothstep(0.42, 0.62, o));
}

// Cỏ mọc xuống bờ tới đâu: chỗ chấm nước, chỗ lùi lại để lộ sỏi. Tính theo độ sâu so với mặt sân.
float BrookGrassLine(float s, float z) { return 0.125 + 0.045 * sin(z * 1.9 + (s < 0.0 ? 0.0 : 2.4)) + 0.02 * sin(z * 4.7); }

float BrookBend(float z)
{
    return 0.170 * cos(z * 0.50 + 1.1) + 0.117 * cos(z * 1.17) + 0.12 * max(z - 9.0, 0.0) - 0.21 * max(-z, 0.0);
}

// Nước đập vào đá không đều tay: dâng lên, rút xuống, lâu lâu vỗ mạnh một cái. seed riêng từng hòn. Trung bình khoảng 1.
float BrookSurge(float seed, float side)
{
    float t = _LucentFlow.y * 0.9 + seed * 61.0;
    float swell = 0.5 + 0.5 * sin(t * 4.1 + 1.7 * sin(t * 1.3) + side), chop = 0.5 + 0.5 * sin(t * 9.7 + side * 3.0 + 2.0 * sin(t * 2.9));
    float slap = pow(0.5 + 0.5 * sin(t * 1.57 + 2.0 * sin(t * 0.61 + seed * 17.0)), 6.0);
    return 0.50 + 0.45 * swell + 0.20 * chop + 0.85 * slap * swell;
}

// Nước chạy u m/s bị chặn đứng thì dâng cao u^2 / 2g. Vẽ cao hơn thật một chút để đứng nhìn xuống vẫn thấy.
float BrookRunUp(float u) { return u * u / 19.62 * lerp(3.4, 2.4, saturate((u - 0.35) / 0.35)); }

// Nền phẳng nhường chỗ cho lòng suối khoét thật.
void BrookCut(float2 p) { if (abs(BrookAcross(p)) < 1.80) discard; }

#endif
