// Nước suối: gợn sóng trôi theo dòng, phản chiếu trời và bóng rừng, mép nông thì trong.
// uv.x: mét dọc theo suối, uv.y: mét ngang. Màu đỉnh: đỏ là bọt quanh đá, xanh lá là độ sâu.
Shader "Lucent/Water"
{
    Properties
    {
        _DeepColor ("Mau nuoc sau", Color) = (0.055, 0.075, 0.060, 1)
        _FlowSpeed ("Toc do chay (m/s)", Float) = 0.45
        _Wave ("Do gon", Range(0, 2)) = 1
        [Toggle] _Brook ("La suoi trong san", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-50" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _DeepColor;
                float _FlowSpeed;
                half _Wave;
                half _Brook;
            CBUFFER_END
            #include "LucentBrook.hlsl"

            // Quãng nước đã trôi. Suối trong sân lúc nhanh lúc chậm nên phải cộng dồn từ ngoài.
            float Travel() { return _Brook > 0.5 ? _LucentBrook.w : _Time.y * _FlowSpeed; }

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 uvData : TEXCOORD1;
                float bank : TEXCOORD3;
                float fogFactor : TEXCOORD2;
            };

            float Hash(float2 p)
            {
                p = frac(p * float2(123.34, 456.21));
                p += dot(p, p + 45.32);
                return frac(p.x * p.y);
            }

            float Noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            float2 Spin(float2 cell)
            {
                float a = Hash(cell) * 6.2832;
                return float2(cos(a), sin(a));
            }

            // Độ dốc của một lớp sóng tròn trịa, tính thẳng bằng công thức nên không lộ ô vuông.
            float2 Slope(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                float2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f - 1.0) * (f - 1.0);
                float2 ga = Spin(i), gb = Spin(i + float2(1, 0)), gc = Spin(i + float2(0, 1)), gd = Spin(i + float2(1, 1));
                float a = dot(ga, f), b = dot(gb, f - float2(1, 0)), c = dot(gc, f - float2(0, 1)), d = dot(gd, f - float2(1, 1));
                return ga + u.x * (gb - ga) + u.y * (gc - ga) + u.x * u.y * (ga - gb - gc + gd)
                     + du * (u.yx * (a - b - c + d) + float2(b, c) - a);
            }

            // Một lớp gợn: trôi theo dòng, hơi xoay chéo để các lớp không trùng nhau, tan dần ở xa.
            float2 Layer(float2 uv, float2 scale, float turn, float speed, float height, float fade)
            {
                float2 p = uv + float2(Travel() * speed, 0.12 * sin(uv.x * 1.3 + _Time.y * 0.4));
                float s, c;
                sincos(turn, s, c);
                float2 d = Slope(float2(p.x * c - p.y * s, p.x * s + p.y * c) * scale + scale.yx) * float2(0.6, 1.0);
                return float2(d.x * c + d.y * s, d.y * c - d.x * s) * height * fade;
            }

            float4 _LucentPool;   // tâm thùng (xz), bán kính lòng thùng, độ mạnh của dòng đổ 0..1
            float4 _LucentSteps[4]; // chân người chơi vừa bước xuống nước: x, z, bao nhiêu giây trước, mạnh chừng nào
            float4 _LucentImpact; // chỗ nước đổ (xz), năng lượng 0..1, đồng hồ

            // Đám bọt: mỗi ô một bong bóng cỡ ngẫu nhiên, sáng ở viền.
            float Foam(float2 p, float t)
            {
                float2 c = floor(p), f = p - c;
                float best = 0.0;
                for (int y = -1; y <= 1; y++)
                    for (int x = -1; x <= 1; x++)
                    {
                        float2 o = float2(x, y), id = c + o;
                        float life = t * 1.6 + Hash(id) * 9.0, age = frac(life), h = Hash(id + floor(life) * 3.7);
                        float size = (0.22 + 0.42 * h) * smoothstep(0.0, 0.15, age) * step(age, 0.9);
                        float away = length(o + 0.25 + 0.5 * float2(Hash(id + 5.0), Hash(id + 9.0)) - f);
                        best = max(best, smoothstep(size, size - 0.07, away) * (0.35 + 0.65 * smoothstep(size - 0.22, size - 0.04, away)));
                    }
                return best;
            }

            // Sóng tròn lan từ chỗ nước đổ rồi dội lại từ thành thùng. Tần số suy từ bước sóng theo hệ thức của sóng mặt nước:
            // omega^2 = g k + (sigma / rho) k^3.
            float2 PoolWaves(float2 p, out half froth)
            {
                float2 d = p - _LucentImpact.xy;
                float r = max(length(d), 0.004), t = _LucentImpact.w, power = _LucentImpact.z;
                float2 dir = d / r;
                float wall = max(_LucentPool.z - length(p - _LucentPool.xy), 0.0);
                float turn = atan2(d.y, d.x);
                float slope = 0.0, back = 0.0;
                float k = 62.0;
                for (int i = 0; i < 4; i++)
                {
                    float w = sqrt(9.81 * k + 7.28e-5 * k * k * k), c = w / k;
                    // Dòng đổ lúc mạnh lúc yếu, nên từng đợt sóng to nhỏ khác nhau và không tròn hoàn hảo.
                    float gust = 0.35 + 1.1 * Noise(float2((t - r / c) * 5.0 + i * 13.0, turn * 0.9 + i * 3.0));
                    float fade = exp(-r * k * 0.045) / sqrt(1.0 + r * 28.0);
                    slope += cos(k * r - w * t + i * 2.1 + 0.8 * sin(turn * 3.0 + i)) * gust * fade;
                    back += cos(k * (r + 2.0 * wall) - w * t + i * 1.3 + 1.1 * sin(turn * 2.0 - i)) * fade * exp(-wall * 7.0) * 0.6;
                    k *= 1.75;
                }
                float2 inward = (_LucentPool.xy - p) / max(length(_LucentPool.xy - p), 0.01);
                float2 s = (dir * slope + inward * back) * 0.34 * sqrt(power);
                // Ngay dưới dòng đổ nước sôi lên.
                float boil = exp(-r * r / (0.0011 + 0.0030 * power)) * power;
                s += (float2(Noise(p * 95.0 + t * 7.0), Noise(p * 95.0 + 50.0 - t * 8.0)) - 0.5) * 2.6 * boil;
                // Bọt khí bị kéo xuống rồi trồi lên, kết thành đám quanh chỗ đổ: nhiều vòng tròn nhỏ chen nhau.
                float2 drifted = d - dir * 0.012 * frac(t * 0.9);
                float cells = max(Foam(drifted * 95.0, t), 0.8 * Foam(drifted * 190.0 + 7.0, t * 1.3));
                float patch = exp(-r * r / (0.0004 + 0.0022 * power)) * (0.65 + 0.7 * Noise(float2(turn * 1.6, t * 1.7)));
                froth = saturate(patch * 1.5 - 0.12) * power * saturate(0.30 + 0.9 * cells);
                return s;
            }

            // Vòng sóng lan ra từ mỗi bước chân.
            float2 StepWaves(float2 p)
            {
                float2 slope = 0.0;
                for (int k = 0; k < 4; k++)
                {
                    float4 q = _LucentSteps[k];
                    if (q.w <= 0.0 || q.z > 3.0) continue;
                    float2 d = p - q.xy;
                    float r = max(length(d), 0.01), front = r - 0.10 - q.z * 0.34;
                    slope += d / r * sin(front * 46.0) * exp(-front * front * 55.0) * exp(-q.z * 1.3) * q.w * smoothstep(0.0, 0.06, r);
                }
                return slope;
            }

            float2 Ripples(float2 uv, float away)
            {
                float2 d = Layer(uv, float2(0.9, 1.9), 0.25, 1.0, 0.085, saturate(1.0 - away / 45.0));
                d += Layer(uv, float2(2.3, 4.1), -0.35, 0.72, 0.085, saturate(1.0 - away / 26.0));
                d += Layer(uv, float2(5.2, 8.7), 0.45, 1.25, 0.070, saturate(1.0 - away / 13.0));
                d += Layer(uv, float2(11.5, 17.0), -0.20, 0.90, 0.045, saturate(1.0 - away / 6.0));
                return d * _Wave;
            }

            Varyings Vert(float4 positionOS : POSITION, float2 uv : TEXCOORD0, half4 color : COLOR)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uvData = float4(uv, color.r, color.g);
                o.bank = color.b * 0.5 - 0.06; // lòng suối ở đây cao hơn đáy giữa dòng bao nhiêu mét
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = i.uvData.xy;
                float3 toEye = _WorldSpaceCameraPos - i.positionWS;
                float away = length(toEye);
                float3 v = toEye / max(away, 0.001);

                float2 d = Ripples(uv, away);
                half froth = 0.0;
                if (_Brook > 0.5) d += StepWaves(i.positionWS.xz).yx * 0.30;
                bool pool = distance(i.positionWS.xz, _LucentPool.xy) < _LucentPool.z + 0.03;
                float pixel = away * 0.0011 / max(v.y, 0.12), matte = 0.0, lit = 0.0;
                if (_LucentRain.x > 0.02)
                {
                    float open = 1.0 - Sheltered(i.positionWS);
                    // Trong thùng nước đứng yên; ở suối thì vòng sóng bị dòng nước cuốn theo.
                    float2 rings = (pool ? RainOnWater(i.positionWS.xz, pixel).yx : RainOnWater(uv + float2(Travel(), 0.0), pixel)) * 0.40 * open;
                    d += rings;
                    // Sườn sóng ngửa ra xa hứng nhiều ánh trời, sườn quay về phía mắt thì thấy lòng nước tối.
                    lit = clamp(dot(rings, v.zx) * -2.9, -0.45, 1.0);
                    // Nhìn xa không còn thấy từng vòng, chỉ thấy mặt nước lăn tăn mờ đi, mất bóng phản chiếu.
                    matte = open * saturate(_LucentRain.x * 1.3) * smoothstep(0.0015, 0.010, pixel);
                }
                if (pool && _LucentImpact.z > 0.002) d += PoolWaves(i.positionWS.xz, froth).yx;
                float3 n = normalize(float3(-d.y, 1.0, -d.x));

                half fresnel = 0.03 + 0.97 * pow(1.0 - saturate(dot(n, v)), 5.0);
                float3 r = reflect(-v, n);
                // Giữa rừng: nhìn lên cao thấy trời, nhìn ngang thấy bóng cây.
                half sky = 0.10 + 0.90 * smoothstep(0.45, 1.0, r.y + 0.22 * (Noise(r.xz * 2.2 + 2.0) - 0.5));
                // Trong lòng thùng: chỉ nhìn lên thật cao mới thấy trời, thấp hơn là thành gỗ tối.
                // Sân trống nên suối trong sân thấy trời nhiều hơn suối rừng.
                if (_Brook > 0.5) sky = 0.16 + 0.84 * smoothstep(0.16, 0.62, r.y + 0.16 * (Noise(r.xz * 2.6 + 2.0) - 0.5));
                if (pool) sky = 0.06 + 0.94 * smoothstep(0.50, 0.86, r.y);
                sky = lerp(sky, 0.62, matte * 0.75);
                half3 skyLight = SampleSH(float3(0, 1, 0));
                half3 mirror = lerp(skyLight * half3(0.20, 0.24, 0.16), lerp(skyLight, unity_FogColor.rgb, 0.4), sky);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                float3 halfway = sun.direction + v;
                halfway /= max(length(halfway), 0.001);
                half glint = pow(saturate(dot(n, halfway)), 420.0) * 1.3 * sun.shadowAttenuation;

                half depth = i.uvData.w;
                half murk = 0.0;
                if (_Brook > 0.5)
                {
                    float metres = _LucentBrook.y - i.bank;
                    if (metres <= 0.0) discard;
                    depth = saturate(metres / 0.13);
                    murk = _LucentBrook.z * saturate(metres / 0.05);
                }
                half3 body = _DeepColor.rgb * (skyLight * 1.6 + sun.color * sun.shadowAttenuation * 0.5);
                half3 color = lerp(body, mirror, saturate(fresnel * (pool ? 3.0 : 1.6) + 0.05)) + sun.color * glint;
                half alpha = lerp(0.25, 0.62, depth), crest = saturate(lit), trough = saturate(-lit);
                // Nước lũ mang bùn: ngả nâu và khó nhìn thấy đáy.
                color = lerp(color, half3(0.190, 0.128, 0.068) * (skyLight * 1.5 + sun.color * sun.shadowAttenuation * 0.55), murk * (1.0 - saturate(fresnel * 1.3)) * 0.92);
                if (_Brook > 0.5) alpha = lerp(0.16 + 0.34 * depth, 0.92, murk);
                color = lerp(color, lerp(skyLight, unity_FogColor.rgb, 0.5) * 1.1, crest * 0.75) * (1.0 - trough * 0.8);
                alpha = max(max(alpha, fresnel), max(crest * 0.80, trough * 0.75)) * smoothstep(0.0, 0.10, depth);

                // Bọt trắng vỡ vụn quanh đá.
                float grain = _Brook > 0.5 ? 2.6 : 1.0;
                half foam = i.uvData.z * (_Brook > 0.5 ? 0.45 + 0.30 * _LucentBrook.z : 1.0) * smoothstep(0.46, 0.70, Noise(float2(uv.x + Travel(), uv.y) * float2(14.0, 20.0) * grain) * 0.6 + Noise(float2(uv.x + Travel() * 0.7, uv.y) * float2(5.0, 9.0) * grain) * 0.5);
                half3 foamLight = skyLight * 0.8 + sun.color * sun.shadowAttenuation * 0.6;
                color = lerp(color, foamLight, foam * 0.75);
                alpha = saturate(max(alpha, foam * 0.8 * smoothstep(0.0, 0.10, depth)) + glint);

                color = lerp(color, skyLight * 1.15 + sun.color * sun.shadowAttenuation * 0.4, froth * 0.9);
                alpha = saturate(max(alpha, froth * 0.85));

                color = MixFog(color, i.fogFactor);
                return half4(color, alpha);
            }
            ENDHLSL
        }
    }
}
