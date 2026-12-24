// Kính cửa sổ: ban ngày phản chiếu trời, ban đêm sáng đèn ấm từ trong nhà.
Shader "Lucent/WindowGlass"
{
    Properties
    {
        _LampColor ("Mau den", Color) = (1.0, 0.62, 0.28, 1)
        _LampPower ("Do sang den", Range(0, 6)) = 2.2
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _LampColor;
                half _LampPower;
            CBUFFER_END

            float _LucentLamp; // DayCycle đặt: 0 là tắt đèn, 1 là sáng đèn

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                half edge = pow(1.0 - saturate(dot(n, viewDir)), 3.0);
                half3 sky = SampleSH(reflect(-viewDir, n)) * (0.25 + 0.6 * edge);
                half3 color = half3(0.012, 0.014, 0.017) + sky * (1.0 - 0.7 * _LucentLamp);
                // Đèn sáng ở giữa phòng hơn ở mép dưới.
                half glow = 0.65 + 0.35 * saturate(sin(i.positionWS.y * 3.0));
                color += _LampColor.rgb * _LampPower * glow * _LucentLamp;
                return half4(MixFog(color, i.fogFactor), 1);
            }
            ENDHLSL
        }
    }
}
