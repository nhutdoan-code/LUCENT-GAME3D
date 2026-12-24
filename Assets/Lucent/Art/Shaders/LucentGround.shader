// Mặt đất: hai màu trộn theo nhiễu, sần nhẹ, có lối đi đất nện và vùng đất trọc quanh cây. Tính theo tọa độ thế giới nên không cần ảnh.
Shader "Lucent/Ground"
{
    Properties
    {
        _BaseColor ("Mau chinh", Color) = (0.30, 0.36, 0.18, 1)
        _SecondColor ("Mau phu", Color) = (0.36, 0.34, 0.20, 1)
        _FarColor ("Mau khi nhin xa", Color) = (0.36, 0.45, 0.22, 1)
        _FarAmount ("Dung mau xa", Range(0, 1)) = 0
        _PathColor ("Mau loi di", Color) = (0.50, 0.42, 0.32, 1)
        _PathAmount ("Co loi di", Range(0, 1)) = 0
        _PatchColor ("Mau dat quanh cay", Color) = (0.36, 0.27, 0.19, 1)
        _Patch ("Vung dat quanh cay: x, z, ban kinh", Vector) = (0, 0, 0, 0)
        _Scale ("Do min", Float) = 3
        _Bump ("Do san", Range(0, 1)) = 0.4
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _SecondColor;
            half4 _FarColor;
            half4 _PathColor;
            half4 _PatchColor;
            float4 _Patch;
            half _FarAmount;
            half _PathAmount;
            float _Scale;
            half _Bump;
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

            // Phải khớp với GrassGenerator.PathCenter.
            float PathCenter(float z)
            {
                float beyondGate = max(z - 10.0, 0.0);
                return -2.0 + 0.10 * sin(z * 0.9) + 0.010 * beyondGate * beyondGate;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.positionWS.xz + i.positionWS.y * 0.37;
                float distanceToEye = length(i.positionWS - _WorldSpaceCameraPos);
                // Chi tiết nhỏ mờ dần theo khoảng cách để không nhấp nháy.
                float detail = saturate(1.0 - distanceToEye / 14.0);

                float broad = Fractal(p * _Scale * 0.22);
                float fine = Fractal(p * _Scale * 4.0);
                half3 albedo = lerp(_BaseColor.rgb, _SecondColor.rgb, smoothstep(0.35, 0.65, broad));
                albedo *= lerp(1.0, 0.65 + 0.7 * fine, detail);
                albedo = lerp(albedo, _FarColor.rgb * (0.82 + 0.36 * broad), _FarAmount * smoothstep(10.0, 40.0, distanceToEye));

                // Đất trọc quanh cây bồ công anh, mép loang lổ.
                float toPatch = length(i.positionWS.xz - _Patch.xy) + (Fractal(p * 3.3 / max(_Patch.z, 0.01)) - 0.5) * _Patch.z * 0.6;
                float onPatch = (1.0 - smoothstep(_Patch.z * 0.75, _Patch.z * 1.15, toPatch)) * step(0.01, _Patch.z);
                float close = saturate(1.0 - distanceToEye / 5.0);
                float crumbs = Noise(p * 85.0) * 0.6 + Noise(p * 210.0) * 0.4;
                half3 patchColor = _PatchColor.rgb * (0.72 + 0.56 * fine) * lerp(1.0, 0.70 + 0.60 * crumbs, close);
                albedo = lerp(albedo, patchColor, onPatch);

                float width = 0.60 + 0.20 * (Noise(p * 1.7) - 0.5);
                float fromPath = abs(i.positionWS.x - PathCenter(i.positionWS.z));
                float onPath = (1.0 - smoothstep(width - 0.08, width + 0.16, fromPath)) * step(-8.0, i.positionWS.z) * _PathAmount;
                float pebble = smoothstep(0.72, 0.80, Noise(p * 26.0)) * detail;
                half3 pathColor = _PathColor.rgb * (0.78 + 0.44 * fine) + pebble * 0.07;
                albedo = lerp(albedo, pathColor, onPath);

                float3 n = normalize(i.normalWS);
                float2 e = float2(0.02 / _Scale, 0);
                float2 slope = float2(Fractal((p + e.xy) * _Scale * 4.0) - fine, Fractal((p + e.yx) * _Scale * 4.0) - fine);
                n = normalize(n - float3(slope.x, 0, slope.y) * _Bump * 5.0 * detail);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 color = albedo * sun.color * sun.shadowAttenuation * saturate(dot(n, sun.direction));
                half3 ambient = albedo * SampleSH(n);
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
