// Dòng suối nhỏ trong sân: dùng chung cho nền đất, cỏ, nền rừng và mặt nước. Phải khớp với Brook.cs.
#ifndef LUCENT_BROOK_INCLUDED
#define LUCENT_BROOK_INCLUDED

float4 _LucentBrook; // x: 1 khi suối đã có, y: nước sâu bao nhiêu mét, z: độ đục 0..1, w: quãng đường nước đã trôi

float BrookBank(float z) { return 0.62 + 0.09 * sin(z * 1.3) + 0.06 * sin(z * 2.9 + 1.0); }
float BrookBed(float z) { return -0.15 - 0.0034 * (22.4 - z); }

// Khoảng cách có dấu tới tim suối. Ở xa suối, hoặc suối chưa có, trả về 99.
float BrookAcross(float2 p)
{
    if (_LucentBrook.x < 0.5 || p.y > 22.4 || p.y < -9.7) return 99.0;
    float up = max(p.y - 9.0, 0.0), down = max(-p.y, 0.0);
    float center = 4.0 + 0.24 * sin(p.y * 0.62 + 0.8) + 0.12 * sin(p.y * 1.31) + 0.060 * up * up + 0.10 * down * down;
    float k = 0.1488 * cos(p.y * 0.62 + 0.8) + 0.1572 * cos(p.y * 1.31) + 0.12 * up - 0.20 * down;
    return (p.x - center) / sqrt(1.0 + k * k);
}

// Độ cao lòng suối so với mặt sân, số âm.
float BrookHeight(float s, float z)
{
    // Hai đầu thoải dần lên mặt đất, nước chui vào dưới rêu.
    float ends = smoothstep(0.0, 1.1, 22.4 - z) * smoothstep(0.0, 1.1, z + 9.7);
    return BrookBed(z) * ends * (1.0 - smoothstep(0.15, BrookBank(z), abs(s)));
}

float BrookMud(float s, float z)
{
    return smoothstep(0.15, 0.45, sin(z * 0.9 + 0.6)) * smoothstep(0.35, 0.55, s) * (1.0 - smoothstep(1.05, 1.22, s));
}

// Nền phẳng nhường chỗ cho lòng suối khoét thật.
void BrookCut(float2 p) { if (abs(BrookAcross(p)) < 0.80) discard; }

#endif
