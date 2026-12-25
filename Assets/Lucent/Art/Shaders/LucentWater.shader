// Nước suối: gợn sóng trôi theo dòng, phản chiếu trời và bóng rừng, mép nông thì trong.
// uv.x: mét dọc theo suối, uv.y: mét ngang. Màu đỉnh: đỏ là bọt quanh đá, xanh lá là độ sâu.
Shader "Lucent/Water"
{
    Properties
    {
        _DeepColor ("Mau nuoc sau", Color) = (0.055, 0.075, 0.060, 1)
        _FlowSpeed ("Toc do chay (m/s)", Float) = 0.45
        _Ripple ("Do gon", Range(0, 1)) = 0.32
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

            CBUFFER_START(UnityPerMaterial)
                half4 _DeepColor;
                float _FlowSpeed;
                half _Ripple;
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

            // Gợn kéo dài theo dòng chảy; giữa dòng trôi nhanh hơn sát bờ.
            float Waves(float2 uv)
            {
                float t = _Time.y * _FlowSpeed;
                float2 a = float2(uv.x + t, uv.y);
                float2 b = float2(uv.x + t * 0.62 + 3.0, uv.y + 0.10 * sin(uv.x * 1.7 + _Time.y * 0.5));
                return Noise(a * float2(3.2, 6.5)) * 0.50 + Noise(b * float2(7.5, 13.0) + 9.0) * 0.32 + Noise(a * float2(17.0, 27.0) + 4.0) * 0.18;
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

                float h = Waves(uv);
                float hx = Waves(uv + float2(0.03, 0)) - h, hz = Waves(uv + float2(0, 0.03)) - h;
                float calm = saturate(1.0 - away / 26.0);
                float3 n = normalize(float3(-hz * _Ripple * 5.0 * calm, 1.0, -hx * _Ripple * 5.0 * calm));

                half fresnel = 0.03 + 0.97 * pow(1.0 - saturate(dot(n, v)), 5.0);
                float3 r = reflect(-v, n);
                // Giữa rừng: nhìn lên cao thấy trời, nhìn ngang thấy bóng cây.
                half sky = smoothstep(0.42, 0.92, r.y + 0.18 * (Noise(r.xz * 5.0 + 2.0) - 0.5));
                half3 skyLight = SampleSH(float3(0, 1, 0));
                half3 mirror = lerp(skyLight * half3(0.16, 0.20, 0.13), lerp(skyLight, unity_FogColor.rgb, 0.4), sky);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                float3 halfway = sun.direction + v;
                halfway /= max(length(halfway), 0.001);
                half glint = pow(saturate(dot(n, halfway)), 220.0) * 2.2 * sun.shadowAttenuation;

                half depth = i.uvData.w;
                half3 body = _DeepColor.rgb * (skyLight * 1.6 + sun.color * sun.shadowAttenuation * 0.5);
                half3 color = lerp(body, mirror, saturate(fresnel * 1.5 + 0.10)) + sun.color * glint;
                half alpha = lerp(0.30, 0.80, depth);
                alpha = max(alpha, fresnel) * smoothstep(0.0, 0.10, depth);

                // Bọt trắng vỡ vụn quanh đá.
                half foam = i.uvData.z * smoothstep(0.46, 0.70, Noise(float2(uv.x + _Time.y * _FlowSpeed, uv.y) * float2(14.0, 20.0)) * 0.6 + h * 0.5);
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
