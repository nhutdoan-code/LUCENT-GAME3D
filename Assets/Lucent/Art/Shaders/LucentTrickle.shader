// Nước tràn miệng thùng, chảy thành vệt mỏng dọc thành gỗ. uv.x: ngang vệt 0..1, uv.y: mét tính từ miệng xuống. Đỏ: số riêng.
Shader "Lucent/Trickle"
{
    Properties { _Amount ("Luong nuoc tran", Range(0, 1)) = 0 }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-10" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Offset -1, -1

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"
            #include "LucentClearWater.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Amount;
            CBUFFER_END

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float4 look : TEXCOORD2;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, float4 color : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.look = float4(uv, color.r * 53.0, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float down = i.look.y, seed = i.look.z;
                // Vệt uốn theo thớ gỗ, chỗ rộng chỗ hẹp; từng gợn sóng lăn trượt xuống.
                float middle = 0.5 + 0.13 * SmoothNoise(down * 9.0, seed) + 0.05 * SmoothNoise(down * 26.0, seed + 1.0);
                float wide = (0.13 + 0.07 * SmoothNoise(down * 14.0, seed + 2.0)) * (0.35 + 0.9 * _Amount);
                float roll = SmoothNoise(down * 22.0 - _LucentRain.w * 11.0, seed + 3.0);
                wide *= 1.0 + 0.35 * roll;
                float s = (i.look.x - middle) / max(wide, 0.001);
                half film = saturate((1.0 - abs(s)) * 4.0) * saturate(_Amount * 6.0);
                clip(film - 0.01);
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS), n0 = normalize(i.normalWS);
                float3 side = normalize(cross(float3(0, 1, 0), n0));
                float3 n = normalize(n0 + side * s * 0.55 + float3(0, 0.16 * roll, 0));
                half fresnel = 0.04 + 0.96 * pow(1.0 - saturate(dot(n, v)), 4.0);
                half3 color = Around(reflect(-v, n));
                return half4(MixFog(color, i.look.w), film * saturate(0.16 + fresnel * 0.7 + 0.22 * abs(s)));
            }
            ENDHLSL
        }
    }
}
