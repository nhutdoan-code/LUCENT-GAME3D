// Dấu chân in trên đất ẩm: lưới có gờ đất nổi thật, ảnh có nền trong suốt tan vào mặt đất.
// Màu đỉnh: đỏ và xanh lá là hướng đi, alpha là độ rõ của từng dấu.
Shader "Lucent/Track"
{
    Properties
    {
        _MainTex ("Dau chan", 2D) = "black" {}
        [Normal] _NormalTex ("Do loi lom", 2D) = "bump" {}
        _Strength ("Do ro", Range(0, 1)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+30" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite On
            Offset -1, -1

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalTex);
            SAMPLER(sampler_NormalTex);
            CBUFFER_START(UnityPerMaterial)
                half _Strength;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 uvAhead : TEXCOORD1;
                half2 fade : TEXCOORD2;
            };

            Varyings Vert(float4 positionOS : POSITION, float2 uv : TEXCOORD0, half4 color : COLOR)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uvAhead = float4(uv, color.rg * 2.0 - 1.0);
                o.fade = half2(color.a, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half4 mark = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uvAhead.xy);
                clip(mark.a - 0.02);
                float3 t = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, i.uvAhead.xy));
                float2 ahead = i.uvAhead.zw;
                float2 side = float2(ahead.y, -ahead.x);
                float2 slope = side * t.x + ahead * t.y;
                float3 n = normalize(float3(slope.x, max(t.z, 0.2), slope.y));

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 color = mark.rgb * (sun.color * sun.shadowAttenuation * saturate(dot(n, sun.direction)) + SampleSH(n));
                // Chỉ đáy dấu chân, nơi đất sẫm và ướt, mới hơi bóng.
                half wet = saturate(1.0 - dot(mark.rgb, half3(0.4, 0.4, 0.2)) * 22.0);
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                color += SampleSH(reflect(-v, n)) * (0.02 + 0.5 * pow(1.0 - saturate(dot(n, v)), 5.0)) * wet;
                color = MixFog(color, i.fade.y);
                return half4(color, mark.a * i.fade.x * _Strength);
            }
            ENDHLSL
        }
    }
}
