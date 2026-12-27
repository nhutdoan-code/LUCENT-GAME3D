// Dòng nước rơi: từ máng xuống thùng, từ bình tưới xuống gốc cây.
// uv.y: mét dọc theo tia. Màu đỉnh: đỏ là quãng đường đã rơi (0..1), xanh lá là số riêng của từng tia.
Shader "Lucent/Pour"
{
    Properties
    {
        _Amount ("Luong nuoc", Range(0, 1)) = 1
        _Floor ("Do cao mat nuoc hung", Float) = -100
        _From ("Dau tia da roi toi", Range(0, 1)) = 1
        _Until ("Duoi tia con lai tu", Range(0, 1)) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+5" "RenderPipeline" = "UniversalPipeline" }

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
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Amount;
                float _Floor;
                half _From;
                half _Until;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float4 look : TEXCOORD2; // mét dọc tia, quãng đã rơi, số riêng, sương
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, half4 color : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                // Càng rơi xa tia càng lăn tăn và phình thắt.
                float beat = sin(uv.y * 34.0 - _LucentRain.w * 62.0 + color.g * 40.0) * 0.5 + sin(uv.y * 71.0 - _LucentRain.w * 97.0) * 0.3;
                float3 p = TransformObjectToWorld(positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                p += o.normalWS * (0.0035 * beat * color.r - 0.006 * (1.0 - _Amount)) * step(0.004, _Floor + 100.0);
                o.positionWS = p;
                o.positionCS = TransformWorldToHClip(p);
                o.look = float4(uv.y, color.r, color.g, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                clip(i.positionWS.y - _Floor);
                clip(min(_From - i.look.y, i.look.y - _Until));
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                float3 n = normalize(i.normalWS);
                half fresnel = 0.05 + 0.95 * pow(1.0 - saturate(abs(dot(n, v))), 3.0);
                // Nước ít thì tia đứt thành từng giọt.
                half beads = 0.5 + 0.5 * sin(i.look.x * 46.0 - _LucentRain.w * 74.0 + i.look.z * 30.0);
                half keep = smoothstep(0.0, 0.25, beads + _Amount * 1.6 - 0.75 - i.look.y * 0.35);
                Light sun = GetMainLight();
                float3 halfway = normalize(sun.direction + v);
                half3 color = SampleSH(reflect(-v, n)) * 1.15 + sun.color * pow(saturate(dot(n, halfway)), 60.0) * 0.6;
                half alpha = saturate(0.20 + fresnel * 0.75) * keep * saturate(_Amount * 8.0);
                return half4(MixFog(color, i.look.w), alpha);
            }
            ENDHLSL
        }
    }
}
