// Nền rừng: lá kim khô, rêu và đất lối mòn, phủ ảnh theo tọa độ thế giới.
// Mép tấm nền tan dần vào thảm cỏ nằm dưới, theo mảng loang chứ không theo đường thẳng.
// uv.x là độ phủ: 0 còn là cỏ, 1 là nền rừng. Màu đỉnh không phải màu mà là tỉ lệ: đỏ là lối mòn, xanh lá là rêu, xanh dương là độ sáng tối, alpha là độ che khuất.
Shader "Lucent/ForestGround"
{
    Properties
    {
        _LitterTex ("La kim kho", 2D) = "gray" {}
        [Normal] _LitterNormal ("La kim, loi lom", 2D) = "bump" {}
        _MossTex ("Reu", 2D) = "gray" {}
        [Normal] _MossNormal ("Reu, loi lom", 2D) = "bump" {}
        _DirtTex ("Dat loi mon", 2D) = "gray" {}
        [Normal] _DirtNormal ("Dat, loi lom", 2D) = "bump" {}
        _Brightness ("Do sang", Range(0.5, 2)) = 1.25
        _Bump ("Do manh loi lom", Range(0, 2)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+20" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half _Brightness;
            half _Bump;
        CBUFFER_END
        #include "LucentBrook.hlsl"
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite On

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            TEXTURE2D(_LitterTex);
            SAMPLER(sampler_LitterTex);
            TEXTURE2D(_LitterNormal);
            SAMPLER(sampler_LitterNormal);
            TEXTURE2D(_MossTex);
            TEXTURE2D(_MossNormal);
            TEXTURE2D(_DirtTex);
            TEXTURE2D(_DirtNormal);

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half4 mix : TEXCOORD2;
                float2 fogCover : TEXCOORD3;
            };

            float Hash(float2 q)
            {
                q = frac(q * float2(123.34, 456.21));
                q += dot(q, q + 45.32);
                return frac(q.x * q.y);
            }

            float Noise(float2 q)
            {
                float2 c = floor(q), f = frac(q);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(c), Hash(c + float2(1, 0)), f.x), lerp(Hash(c + float2(0, 1)), Hash(c + float2(1, 1)), f.x), f.y);
            }

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, half4 color : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.mix = color;
                o.fogCover = float2(ComputeFogFactor(o.positionCS.z), uv.x);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.positionWS.xz;
                BrookCut(p);
                // Ảnh lá kim phủ hai lần, lần sau xoay 37 độ, trộn theo mảng nên không lộ ô lặp.
                float2 a = p / 1.6, b = float2(p.x * 0.7986 - p.y * 0.6018, p.x * 0.6018 + p.y * 0.7986) / 2.05 + 0.31;
                half pick = smoothstep(0.35, 0.65, 0.5 + 0.28 * sin(p.x * 1.3 + 1.9 * sin(p.y * 0.8)) + 0.22 * sin(p.y * 1.7 + 1.3 * sin(p.x * 0.6)));
                half3 litter = lerp(SAMPLE_TEXTURE2D(_LitterTex, sampler_LitterTex, a).rgb, SAMPLE_TEXTURE2D(_LitterTex, sampler_LitterTex, b).rgb, pick);
                float2 nb = UnpackNormal(SAMPLE_TEXTURE2D(_LitterNormal, sampler_LitterNormal, b)).xy;
                float2 slope = lerp(UnpackNormal(SAMPLE_TEXTURE2D(_LitterNormal, sampler_LitterNormal, a)).xy,
                                    float2(nb.x * 0.7986 + nb.y * 0.6018, nb.y * 0.7986 - nb.x * 0.6018), pick);

                // Rêu cũng phủ hai cỡ để các đệm rêu không tròn đều nhau.
                half3 moss = lerp(SAMPLE_TEXTURE2D(_MossTex, sampler_LitterTex, p / 1.25).rgb, SAMPLE_TEXTURE2D(_MossTex, sampler_LitterTex, b * 2.7).rgb, 0.45);
                moss *= half3(0.66, 0.74, 0.70);
                float2 mossSlope = UnpackNormal(SAMPLE_TEXTURE2D(_MossNormal, sampler_LitterNormal, p / 1.25)).xy;
                half3 dirt = SAMPLE_TEXTURE2D(_DirtTex, sampler_LitterTex, p).rgb * half3(0.60, 0.55, 0.50);
                float2 dirtSlope = UnpackNormal(SAMPLE_TEXTURE2D(_DirtNormal, sampler_LitterNormal, p)).xy;

                // Rêu trùm từ chỗ trũng của lớp lá lên; lối mòn vẫn lẫn lá kim ở mép.
                half tone = dot(litter, half3(0.3, 0.6, 0.1));
                half mossy = smoothstep(0.32, 0.62, i.mix.g + (0.06 - tone) * 2.2);
                half worn = smoothstep(0.30, 0.75, i.mix.r + (0.05 - tone) * 1.6);
                half3 albedo = lerp(litter, moss, mossy);
                slope = lerp(slope, mossSlope, mossy);
                albedo = lerp(albedo, dirt, worn);
                slope = lerp(slope, dirtSlope, worn);
                albedo *= _Brightness * lerp(0.70, 1.25, i.mix.b);

                half wet = _LucentRain.y;
                albedo *= lerp(1.0h, lerp(0.70h, 0.56h, worn), wet);
                half seen = saturate(1.0 - distance(i.positionWS, _WorldSpaceCameraPos) / 28.0);
                float3 n = normalize(normalize(i.normalWS) + float3(slope.x, 0, slope.y) * _Bump * seen);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 color = albedo * sun.color * saturate(dot(n, sun.direction)) * sun.shadowAttenuation;
                color += albedo * SampleSH(n) * i.mix.a;
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                color += SampleSH(reflect(-v, n)) * wet * i.mix.a * (0.015h + 0.16h * pow(1.0 - saturate(dot(n, v)), 4.0));
                color = MixFog(color, i.fogCover.x);

                // Lá kim sáng nổi lên trước, chỗ tối nhường cho cỏ, nên hai nền cài vào nhau.
                float patches = Noise(p * 1.3) * 0.5 + Noise(p * 3.7 + 5.0) * 0.3 + Noise(p * 11.0) * 0.2;
                half cover = smoothstep(0.38, 0.62, i.fogCover.y * 1.5 - 0.25 + (patches - 0.5) * 0.9 * (1.0 - abs(i.fogCover.y * 2.0 - 1.0)) + (tone - 0.05) * 0.8);
                cover = i.fogCover.y < 0.01 ? 0.0 : cover;
                return half4(color, cover);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Vert(float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half4 Frag() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
