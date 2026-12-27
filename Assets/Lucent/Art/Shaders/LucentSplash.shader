// Giọt mưa chạm đất: một vòng nước mở ra và vài hạt bắn lên. Tuổi của giọt nằm trong tỉ lệ y của từng vật (0..1).
Shader "Lucent/Splash"
{
    Properties { _Opacity ("Do dam", Range(0, 1)) = 0.5 }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+10" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma multi_compile_instancing
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Opacity;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                half4 kind : COLOR; // đỏ: 0 là vòng nước, 1 là hạt bắn; xanh lá: số ngẫu nhiên
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float4 look : TEXCOORD0; // uv, tuổi, loại
                half4 light : TEXCOORD1;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                float3 center = TransformObjectToWorld(float3(0, 0, 0));
                float3 up = TransformObjectToWorld(float3(0, 1, 0)) - center;
                float size = length(TransformObjectToWorld(float3(1, 0, 0)) - center);
                float age = saturate(length(up));
                float3 p = v.positionOS.xyz;
                if (v.kind.r > 0.5)
                {
                    // Hạt bắn: bay lên rồi rơi xuống, luôn quay mặt về phía mắt.
                    float3 mid = float3(p.x, 0.0, p.z) * (0.4 + 1.5 * age);
                    mid.y = (0.9 + 1.4 * v.kind.g) * 4.0 * age * (1.0 - age);
                    float3 at = center + mid * size;
                    float3 toEye = normalize(_WorldSpaceCameraPos - at);
                    float3 side = normalize(cross(float3(0, 1, 0), toEye)), top = cross(toEye, side);
                    p = at + (side * (v.uv.x - 0.5) + top * (v.uv.y - 0.5)) * size * 0.16;
                }
                else p = center + float3(p.x, 0.0, p.z) * size * (0.25 + 0.85 * age);
                o.positionCS = TransformWorldToHClip(p);
                o.look = float4(v.uv, age, v.kind.r);
                o.light = half4(SampleSH(float3(0, 1, 0)) * 1.1, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float r = length(i.look.xy * 2.0 - 1.0);
                half ring = smoothstep(0.62, 0.86, r) * smoothstep(1.0, 0.90, r);
                half drop = smoothstep(1.0, 0.5, r);
                half alpha = (i.look.w > 0.5 ? drop : ring * 0.8) * (1.0 - i.look.z) * _Opacity;
                return half4(MixFog(i.light.rgb, i.light.a), alpha);
            }
            ENDHLSL
        }
    }
}
