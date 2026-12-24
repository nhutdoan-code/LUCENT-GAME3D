// Đá, gỗ, vữa, ngói: màu lấy từ đỉnh, thêm hạt sần và đốm nhỏ tính theo tọa độ thế giới.
Shader "Lucent/Stone"
{
    Properties
    {
        _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        _Bump ("Do san", Range(0, 1)) = 0.5
        _Grain ("Do min cua hat", Float) = 110
        _GrainDistance ("Thay hat trong khoang (m)", Float) = 4
        _GrainAmount ("Do dam cua hat", Range(0, 1)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half _Bump;
            float _Grain;
            float _GrainDistance;
            half _GrainAmount;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
                half4 color : TEXCOORD3;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, half4 color : COLOR)
            {
                Varyings o;
                half3 c = color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), color.a);
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float Hash(float2 p)
            {
                float3 q = frac(float3(p.xyx) * 0.1031);
                q += dot(q, q.yzx + 33.33);
                return frac((q.x + q.y) * q.z);
            }

            float Noise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x),
                            lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            float Fractal(float2 p)
            {
                return Noise(p) * 0.5 + Noise(p * 2.3 + 5.1) * 0.3 + Noise(p * 5.7 + 9.7) * 0.2;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 n = normalize(i.normalWS);
                // Chiếu hoa văn theo hướng mặt đá quay về nhiều nhất.
                float3 w = abs(n);
                float2 p = w.y > w.x && w.y > w.z ? i.positionWS.xz : (w.x > w.z ? i.positionWS.zy : i.positionWS.xy);
                float close = saturate(1.0 - length(i.positionWS - _WorldSpaceCameraPos) / _GrainDistance) * _GrainAmount;

                float grain = Fractal(p * _Grain);
                float speck = Noise(p * _Grain * 5.6);
                half3 albedo = i.color.rgb * _BaseColor.rgb * lerp(1.0, (0.76 + 0.48 * grain) * (0.86 + 0.28 * speck), close);

                float2 e = float2(0.15 / _Grain, 0);
                float2 slope = float2(Fractal((p + e.xy) * _Grain) - grain, Fractal((p + e.yx) * _Grain) - grain);
                n = normalize(n - (slope.x * float3(1, 0, 0.3) + slope.y * float3(0.3, 0, 1)) * _Bump * 1.6 * close);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 color = albedo * sun.color * sun.shadowAttenuation * saturate(dot(n, sun.direction));
                half3 ambient = albedo * SampleSH(n) * lerp(0.35h, 1.0h, i.color.a);
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ambient *= SampleAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                #endif
                color = MixFog(color + ambient, i.fogFactor);
                return half4(color, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;

            float4 Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL) : SV_POSITION
            {
                float4 clip = TransformWorldToHClip(ApplyShadowBias(
                    TransformObjectToWorld(positionOS.xyz), TransformObjectToWorldNormal(normalOS), _LightDirection));
                #if UNITY_REVERSED_Z
                    clip.z = min(clip.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    clip.z = max(clip.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return clip;
            }

            half4 Frag() : SV_Target { return 0; }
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

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
