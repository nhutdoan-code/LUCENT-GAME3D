// Cánh ong: màng trong, gân sẫm, bắt sáng khi nghiêng. Màu và độ trong lấy từ đỉnh lưới.
Shader "Lucent/InsectWing"
{
    Properties
    {
        _Shine ("Do bat sang", Range(0, 1)) = 0.5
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
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Shine;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half4 color : TEXCOORD2;
                float fogFactor : TEXCOORD3;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, half4 color : COLOR)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.color = half4(color.rgb * color.rgb, color.a);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 v = normalize(GetWorldSpaceViewDir(i.positionWS));
                float3 n = i.normalWS / max(length(i.normalWS), 0.0001);
                n = dot(n, v) < 0.0 ? -n : n;
                Light sun = GetMainLight();
                float3 halfway = sun.direction + v;
                halfway /= max(length(halfway), 0.0001);
                half glint = pow(saturate(dot(n, halfway)), 40.0) * _Shine;
                half3 color = i.color.rgb * (sun.color * 0.7 + SampleSH(n)) + sun.color * glint;
                color = MixFog(clamp(color, 0.0, 4.0), i.fogFactor);
                return half4(color, saturate(i.color.a * 0.75 + glint * 0.5));
            }
            ENDHLSL
        }
    }
}
