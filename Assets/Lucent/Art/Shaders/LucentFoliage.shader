// Tán cây, dương xỉ, bụi thấp: cành lá cắt theo độ trong suốt của ảnh, ánh sáng xuyên qua lá, đung đưa theo gió.
// Màu đỉnh 128 là giữ nguyên màu ảnh; alpha của màu đỉnh là độ thoáng.
Shader "Lucent/Foliage"
{
    Properties
    {
        _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        _MainTex ("Anh canh la", 2D) = "white" {}
        [Normal] _NormalTex ("Do loi lom", 2D) = "bump" {}
        _Cutoff ("Nguong cat mep la", Range(0, 1)) = 0.4
        _Translucency ("Anh sang xuyen la", Range(0, 1)) = 0.6
        _Sway ("Do dung dua", Range(0, 2)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half _Cutoff;
            half _Translucency;
            float _Sway;
        CBUFFER_END

        TEXTURE2D(_MainTex);
        SAMPLER(sampler_MainTex);
        TEXTURE2D(_NormalTex);
        SAMPLER(sampler_NormalTex);

        float4 _LucentWind; // xy: hướng gió, zw: quãng đường gió đã đi

        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
            float2 uv : TEXCOORD0;
        };

        float3 LeafSway(float3 p, float height, float2 uv)
        {
            float2 q = p.xz * 0.35 - _LucentWind.zw * 0.45;
            float gust = 0.55 + 0.45 * sin(q.x * 1.3 + q.y * 0.9);
            p.xz += _LucentWind.xy * 0.0011 * height * height * gust * _Sway;
            // Mỗi ô ảnh có gốc cành ở đáy: đầu cành rung nhiều hơn gốc.
            float tip = frac(uv.y * 2.0);
            float2 r = p.xz * 1.7 - _LucentWind.zw * 1.5;
            float3 flutter = float3(sin(r.x + p.y * 2.3), 0.7 * sin(r.y * 1.4 + p.y * 1.9), cos(r.y + p.y * 2.6));
            return p + flutter * 0.030 * tip * tip * _Sway;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            AlphaToMask On

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half4 color : TEXCOORD2;
                float3 uvFog : TEXCOORD3;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionWS = LeafSway(TransformObjectToWorld(v.positionOS.xyz), max(v.positionOS.y, 0.0), v.uv);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                half3 c = v.color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), v.color.a);
                o.uvFog = float3(v.uv, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = i.uvFog.xy;
                half4 leaf = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv);
                // Mép lá sắc nét nhưng vẫn được khử răng cưa bởi MSAA.
                half alpha = saturate((leaf.a - _Cutoff) / max(fwidth(leaf.a), 0.0001) + 0.5);
                clip(alpha - 0.02);

                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                float3 soft = i.normalWS / max(length(i.normalWS), 0.0001);
                float3 t = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, uv));

                float3 dpx = ddx(i.positionWS), dpy = ddy(i.positionWS);
                float3 face = cross(dpy, dpx);
                face /= max(length(face), 1e-10);
                face = dot(face, viewDir) < 0.0 ? -face : face;
                float2 dux = ddx(uv), duy = ddy(uv);
                float3 crossY = cross(dpy, face), crossX = cross(face, dpx);
                float3 tangent = crossY * dux.x + crossX * duy.x;
                float3 bitangent = crossY * dux.y + crossX * duy.y;
                float scale = rsqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
                // Ảnh dựng có thể bị lật theo chiều dọc tùy nền tảng, nhân dấu này để không lồi thành lõm.
                scale *= dot(cross(dpx, dpy), face) < 0.0 ? -1.0 : 1.0;
                // Hướng chung của tán giữ ánh sáng mềm, ảnh lồi lõm thêm chi tiết từng lá kim.
                float3 n = normalize(soft + (tangent * t.x + bitangent * t.y) * scale * 0.8);

                half3 albedo = saturate(leaf.rgb * i.color.rgb * _BaseColor.rgb * 4.6);
                half ao = saturate(i.color.a * 1.08);
                half wet = _LucentRain.y;
                albedo *= lerp(1.0h, 0.84h, wet);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS + _MainLightPosition.xyz * 0.10));
                half3 light = sun.color * sun.shadowAttenuation;
                half facing = dot(n, sun.direction);
                half front = saturate((facing + 0.25) / 1.25);
                half through = pow(saturate(dot(viewDir, -sun.direction)), 3.0) * _Translucency;
                half3 color = albedo * light * front * lerp(0.45h, 1.0h, ao);
                color += albedo * half3(1.25, 1.15, 0.55) * light * through * ao;
                color += albedo * SampleSH(n) * lerp(0.25h, 1.0h, ao);

                float3 halfway = sun.direction + viewDir;
                halfway /= max(length(halfway), 0.0001);
                color += light * pow(saturate(dot(n, halfway)), lerp(20.0, 40.0, wet)) * lerp(0.05, 0.15, wet) * ao;
                color += SampleSH(n) * wet * ao * 0.018h;
                return half4(MixFog(clamp(color, 0.0, 6.0), i.uvFog.z), alpha);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.uv = v.uv;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                float3 p = LeafSway(TransformObjectToWorld(v.positionOS.xyz), max(v.positionOS.y, 0.0), v.uv);
                float4 clip = TransformWorldToHClip(ApplyShadowBias(p, o.normalWS, _LightDirection));
                #if UNITY_REVERSED_Z
                    clip.z = min(clip.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    clip.z = max(clip.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.positionCS = clip;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.uv = v.uv;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                float3 p = LeafSway(TransformObjectToWorld(v.positionOS.xyz), max(v.positionOS.y, 0.0), v.uv);
                o.positionCS = TransformWorldToHClip(p);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                return 0;
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.uv = v.uv;
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                float3 p = LeafSway(TransformObjectToWorld(v.positionOS.xyz), max(v.positionOS.y, 0.0), v.uv);
                o.positionCS = TransformWorldToHClip(p);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff);
                return half4(normalize(i.normalWS), 0);
            }
            ENDHLSL
        }
    }
}
