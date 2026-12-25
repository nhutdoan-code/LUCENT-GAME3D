// Sương đọng ở lối vào rừng: từng cụm mềm, quay về phía người nhìn, trôi rất chậm.
// Màu đỉnh: đỏ là cỡ / 8 m, xanh lá là độ lệch riêng, xanh dương là độ đậm.
Shader "Lucent/Mist"
{
    Properties
    {
        _Density ("Do dam", Range(0, 1)) = 0.40
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Density;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 uvSeed : TEXCOORD1;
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
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x),
                            lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            Varyings Vert(float4 positionOS : POSITION, float2 corner : TEXCOORD0, float4 data : COLOR)
            {
                Varyings o;
                float3 center = TransformObjectToWorld(positionOS.xyz);
                center.x += 0.5 * sin(_Time.y * 0.11 + data.g * 40.0);
                float3 toEye = _WorldSpaceCameraPos - center;
                toEye.y = 0.0;
                toEye /= max(length(toEye), 0.001);
                float3 side = float3(toEye.z, 0.0, -toEye.x);
                float size = data.r * 8.0;
                o.positionWS = center + side * corner.x * size + float3(0.0, corner.y * size * 0.55, 0.0);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uvSeed = float4(corner, data.g, data.b);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = i.uvSeed.xy;
                float puff = saturate(1.0 - dot(uv, uv));
                clip(puff - 0.02); // ngoài vành thì khỏi tính nhiễu
                float2 flow = uv * 1.4 + i.uvSeed.z * 37.0 + float2(_Time.y * 0.035, _Time.y * 0.012);
                float n = Noise(flow) * 0.62 + Noise(flow * 2.6 + 7.0) * 0.38;
                float alpha = puff * puff * smoothstep(0.42, 0.86, n + puff * 0.22);
                // Tan dần sát mặt đất và sát mắt nên không lộ cạnh tấm.
                alpha *= smoothstep(-0.05, 0.7, i.positionWS.y);
                alpha *= smoothstep(1.0, 6.0, distance(i.positionWS, _WorldSpaceCameraPos));
                alpha *= _Density * i.uvSeed.w;

                Light sun = GetMainLight();
                half3 color = SampleSH(float3(0, 1, 0)) * 0.62 + sun.color * 0.08;
                color = lerp(color, unity_FogColor.rgb, 0.22);
                return half4(color, saturate(alpha));
            }
            ENDHLSL
        }
    }
}
