// Nước suối: gợn sóng trôi theo dòng, phản chiếu trời và bóng rừng, mép nông thì trong.
// uv.x: mét dọc theo suối, uv.y: mét ngang. Màu đỉnh: đỏ là bọt quanh đá, xanh lá là độ sâu.
Shader "Lucent/Water"
{
    Properties
    {
        _DeepColor ("Mau nuoc sau", Color) = (0.055, 0.075, 0.060, 1)
        _FlowSpeed ("Toc do chay (m/s)", Float) = 0.45
        _Wave ("Do gon", Range(0, 2)) = 1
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
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 uvData : TEXCOORD1;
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
                float2 p = uv + float2(_Time.y * _FlowSpeed * speed, 0.12 * sin(uv.x * 1.3 + _Time.y * 0.4));
                float s, c;
                sincos(turn, s, c);
                float2 d = Slope(float2(p.x * c - p.y * s, p.x * s + p.y * c) * scale + scale.yx) * float2(0.6, 1.0);
                return float2(d.x * c + d.y * s, d.y * c - d.x * s) * height * fade;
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
                if (_LucentRain.x > 0.02 && away < 16.0) d += RainRings(i.positionWS.xz, 0.15).yx * 0.42 * (1.0 - Sheltered(i.positionWS)) * saturate(1.6 - away / 10.0);
                float3 n = normalize(float3(-d.y, 1.0, -d.x));

                half fresnel = 0.03 + 0.97 * pow(1.0 - saturate(dot(n, v)), 5.0);
                float3 r = reflect(-v, n);
                // Giữa rừng: nhìn lên cao thấy trời, nhìn ngang thấy bóng cây.
                half sky = 0.10 + 0.90 * smoothstep(0.45, 1.0, r.y + 0.22 * (Noise(r.xz * 2.2 + 2.0) - 0.5));
                half3 skyLight = SampleSH(float3(0, 1, 0));
                half3 mirror = lerp(skyLight * half3(0.20, 0.24, 0.16), lerp(skyLight, unity_FogColor.rgb, 0.4), sky);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                float3 halfway = sun.direction + v;
                halfway /= max(length(halfway), 0.001);
                half glint = pow(saturate(dot(n, halfway)), 420.0) * 1.3 * sun.shadowAttenuation;

                half depth = i.uvData.w;
                half3 body = _DeepColor.rgb * (skyLight * 1.6 + sun.color * sun.shadowAttenuation * 0.5);
                half3 color = lerp(body, mirror, saturate(fresnel * 1.6 + 0.05)) + sun.color * glint;
                half alpha = lerp(0.25, 0.62, depth);
                alpha = max(alpha, fresnel) * smoothstep(0.0, 0.10, depth);

                // Bọt trắng vỡ vụn quanh đá.
                half foam = i.uvData.z * smoothstep(0.46, 0.70, Noise(float2(uv.x + _Time.y * _FlowSpeed, uv.y) * float2(14.0, 20.0)) * 0.6 + Noise(float2(uv.x + _Time.y * _FlowSpeed * 0.7, uv.y) * float2(5.0, 9.0)) * 0.5);
                half3 foamLight = skyLight * 0.8 + sun.color * sun.shadowAttenuation * 0.6;
                color = lerp(color, foamLight, foam * 0.75);
                alpha = saturate(max(alpha, foam * 0.8 * smoothstep(0.0, 0.10, depth)) + glint);

                color = MixFog(color, i.fogFactor);
                return half4(color, alpha);
            }
            ENDHLSL
        }
    }
}
