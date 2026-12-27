// Bầu trời của Lucent: dải màu, mặt trời, mặt trăng, sao và mây. DayCycle điều khiển mọi tham số.
Shader "Lucent/Sky"
{
    Properties
    {
        _Zenith ("Dinh troi", Color) = (0.20, 0.42, 0.78, 1)
        _Horizon ("Chan troi", Color) = (0.68, 0.80, 0.90, 1)
        _SunColor ("Mau mat troi", Color) = (1, 0.95, 0.85, 1)
        _CloudColor ("Mau may", Color) = (1, 1, 1, 1)
        _SunDir ("Huong mat troi", Vector) = (0, 1, 0, 0)
        _MoonDir ("Huong mat trang", Vector) = (0, 1, 0, 0)
        _Night ("Dem", Range(0, 1)) = 0
        _CloudCover ("Luong may", Range(0, 1)) = 0.45
        _Overcast ("Troi u am", Range(0, 1)) = 0
        _CloudOffset ("May troi (xy) va bien dang (z)", Vector) = (0, 0, 0, 0)
    }

    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" "RenderPipeline" = "UniversalPipeline" }
        Cull Off
        ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _Zenith;
                float4 _Horizon;
                float4 _SunColor;
                float4 _CloudColor;
                float4 _SunDir;
                float4 _MoonDir;
                float _Night;
                float _CloudCover;
                float _Overcast;
                float4 _CloudOffset;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 dir : TEXCOORD0;
            };

            Varyings Vert(float4 positionOS : POSITION)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(positionOS.xyz);
                o.dir = positionOS.xyz;
                return o;
            }

            float Hash2(float2 p)
            {
                float3 q = frac(float3(p.xyx) * 0.1031);
                q += dot(q, q.yzx + 33.33);
                return frac((q.x + q.y) * q.z);
            }

            float Hash3(float3 p)
            {
                p = frac(p * 0.1031);
                p += dot(p, p.zyx + 31.32);
                return frac((p.x + p.y) * p.z);
            }

            float Noise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = lerp(Hash2(i), Hash2(i + float2(1, 0)), f.x);
                float b = lerp(Hash2(i + float2(0, 1)), Hash2(i + float2(1, 1)), f.x);
                return lerp(a, b, f.y);
            }

            float Clouds(float2 p)
            {
                float sum = 0.0;
                float amp = 0.5;
                for (int k = 0; k < 5; k++)
                {
                    sum += Noise(p) * amp;
                    p = float2(p.x * 1.6 + p.y * 1.2, p.y * 1.6 - p.x * 1.2) + 7.3 + _CloudOffset.z;
                    amp *= 0.5;
                }
                return sum;
            }

            float Stars(float3 dir)
            {
                float3 p = dir * 90.0;
                float3 cell = floor(p);
                float pick = Hash3(cell);
                if (pick < 0.965) return 0.0;
                float3 center = 0.3 + 0.4 * float3(Hash3(cell + 11.0), Hash3(cell + 23.0), Hash3(cell + 37.0));
                float d = length(p - cell - center);
                return (1.0 - smoothstep(0.0, 0.22, d)) * (0.3 + 0.7 * Hash3(cell + 5.0));
            }

            float4 Frag(Varyings i) : SV_Target
            {
                float3 dir = normalize(i.dir);
                float up = saturate(dir.y);
                float3 color = lerp(_Horizon.rgb, _Zenith.rgb, pow(up, 0.7));

                float aboveHorizon = smoothstep(-0.02, 0.04, dir.y);
                float sunDot = saturate(dot(dir, _SunDir.xyz));
                // Mây mưa dày: không còn thấy mặt trời, mặt trăng, sao.
                float clearSky = 1.0 - _Overcast;
                float day = (1.0 - _Night) * clearSky;
                float night = _Night * clearSky;
                color += _SunColor.rgb * (pow(sunDot, 6.0) * 0.12 + pow(sunDot, 90.0) * 0.35) * day;

                float moonDot = dot(dir, _MoonDir.xyz);
                color += float3(0.16, 0.22, 0.36) * pow(saturate(moonDot), 60.0) * 0.5 * night;
                color += Stars(dir) * night * smoothstep(0.03, 0.3, dir.y) * 0.9;

                float3 discs = _SunColor.rgb * smoothstep(0.99975, 0.99990, sunDot) * 6.0 * day;
                float moon = smoothstep(0.99968, 0.99978, moonDot);
                float craters = 0.75 + 0.35 * Noise(dir.xy * 70.0);
                discs += float3(0.95, 0.97, 1.0) * moon * craters * 1.3 * night;
                color += discs * aboveHorizon;

                float2 plane = dir.xz / (up + 0.18) * 1.1;
                float density = Clouds(plane - _CloudOffset.xy);
                float edge = lerp(0.78, 0.30, _CloudCover);
                float cloud = smoothstep(edge, edge + 0.28, density) * smoothstep(0.02, 0.22, dir.y);
                float3 lit = _CloudColor.rgb * lerp(1.0, 0.78, smoothstep(edge + 0.1, edge + 0.45, density));
                lit += _SunColor.rgb * pow(sunDot, 12.0) * 0.25 * day;
                color = lerp(color, lit, cloud * lerp(0.88, 0.97, _Overcast));

                return float4(color, 1.0);
            }
            ENDHLSL
        }
    }
}
