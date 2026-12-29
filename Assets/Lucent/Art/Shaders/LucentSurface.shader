// Gỗ, đá, vỏ cây, nền rừng: màu đỉnh nhân với ảnh bề mặt chi tiết, kèm độ lồi lõm.
// Ảnh chi tiết có trung bình là xám 128, nên giữ nguyên tông màu của model.
Shader "Lucent/Surface"
{
    Properties
    {
        _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        _MainTex ("Anh chi tiet", 2D) = "gray" {}
        [Normal] _NormalTex ("Do loi lom", 2D) = "bump" {}
        _NormalStrength ("Do manh loi lom", Range(0, 2)) = 1
        _Smoothness ("Do bong", Range(0, 1)) = 0.2
        _Porous ("Hut nuoc, khong bong khi uot", Float) = 0
        _PlotDamp ("Dat luong am: thap, cao, cho chia, bat", Vector) = (0, 0, 0, 0)
        [Toggle] _Triplanar ("Phu anh theo toa do the gioi", Float) = 0
        _Tiling ("So lan lap moi met (khi phu theo the gioi)", Float) = 1.5
        [Toggle] _InBrook ("Da nam trong suoi", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half _NormalStrength;
            half _Smoothness;
            half _Triplanar;
            half _Porous;
            float _Tiling;
            half _InBrook;
            float4 _PlotDamp;
        CBUFFER_END
        #include "LucentBrook.hlsl"
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalTex);
            SAMPLER(sampler_NormalTex);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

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
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                half3 c = v.color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), v.color.a);
                o.uvFog = float3(v.uv, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 n0 = i.normalWS / max(length(i.normalWS), 0.0001);
                float3 n;
                half3 detail;

                if (_Triplanar > 0.5)
                {
                    float3 w = pow(abs(n0), 4.0);
                    w /= w.x + w.y + w.z;
                    float3 p = i.positionWS * _Tiling;
                    detail = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, p.zy).rgb * w.x
                           + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, p.xz).rgb * w.y
                           + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, p.xy).rgb * w.z;
                    float2 a = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, p.zy)).xy * w.x;
                    float2 b = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, p.xz)).xy * w.y;
                    float2 c = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, p.xy)).xy * w.z;
                    n = normalize(n0 + (float3(0, a.y, a.x) + float3(b.x, 0, b.y) + float3(c.x, c.y, 0)) * _NormalStrength);
                }
                else
                {
                    detail = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uvFog.xy).rgb;
                    float3 t = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, i.uvFog.xy));
                    // Hệ trục tiếp tuyến suy ra từ đạo hàm, nên model không cần lưu tangent.
                    float3 dpx = ddx(i.positionWS), dpy = ddy(i.positionWS);
                    float2 dux = ddx(i.uvFog.xy), duy = ddy(i.uvFog.xy);
                    float3 crossY = cross(dpy, n0), crossX = cross(n0, dpx);
                    float3 tangent = crossY * dux.x + crossX * duy.x;
                    float3 bitangent = crossY * dux.y + crossX * duy.y;
                    float scale = rsqrt(max(max(dot(tangent, tangent), dot(bitangent, bitangent)), 1e-20));
                    // Ảnh dựng có thể bị lật theo chiều dọc tùy nền tảng, nhân dấu này để không lồi thành lõm.
                    scale *= dot(cross(dpx, dpy), n0) < 0.0 ? -1.0 : 1.0;
                    n = normalize(n0 + (tangent * t.x + bitangent * t.y) * scale * _NormalStrength);
                }

                half3 albedo = saturate(i.color.rgb * _BaseColor.rgb * detail * 4.6);
                // Gỗ, đá ngấm nước thì sẫm lại và bóng lên.
                half wet = Wetness(i.positionWS, n0), under = 0.0, film = 0.0;
                // Đất trong luống được tưới: x, y là độ ẩm hai nửa luống, z là chỗ chia đôi. Khô thì loang lổ từ chỗ cao trước.
                if (_PlotDamp.w > 0.5)
                {
                    float2 w2 = i.positionWS.xz;
                    float patchy = 0.5 + 0.25 * sin(w2.x * 19.0 + 2.0 * sin(w2.y * 13.0)) + 0.25 * sin(w2.y * 23.0 + 1.7 * sin(w2.x * 17.0));
                    float damp = lerp(_PlotDamp.x, _PlotDamp.y, smoothstep(-0.07, 0.07, w2.y - _PlotDamp.z + 0.05 * (patchy - 0.5)));
                    wet = max(wet, saturate(damp * 1.7 - patchy * 0.7));
                }
                if (_InBrook > 0.5)
                {
                    // Phần chìm và viền vừa bị nước liếm thì sẫm màu, phần khô ở trên thì nhạt.
                    float above = i.positionWS.y - BrookSurface(i.positionWS.z);
                    // Mặt đón dòng: nước trườn lên rồi chảy rút xuống thành vệt, nên ướt cao hơn và luôn loáng nước.
                    float bend = BrookBend(i.positionWS.z), across = BrookAcross(i.positionWS.xz);
                    float faces = saturate(dot(n0.xz, float2(bend, 1.0) / sqrt(1.0 + bend * bend)) * 1.25 + 0.10);
                    float inWater = step(abs(across), 1.8) * smoothstep(0.01, 0.05, BrookSurface(i.positionWS.z) - BrookHeight(across, i.positionWS.z));
                    float3 w3 = i.positionWS;
                    float fingers = 0.75 + 0.35 * sin(w3.x * 61.0 + 2.0 * sin(w3.z * 37.0)) * sin(w3.z * 53.0 + 1.7 * sin(w3.x * 43.0));
                    float run = BrookRunUp(_LucentFlow.x * 1.45) * faces * inWater * fingers;
                    float now = run * BrookSurge(frac(floor(w3.x * 1.7) * 0.37 + floor(w3.z * 1.7) * 0.61), 0.0);
                    wet = max(wet, 1.0 - smoothstep(0.008 + run * 1.9, 0.030 + run * 2.3, above));
                    film = smoothstep(now + 0.004, now * 0.5, above) * step(0.0, above) * smoothstep(0.001, 0.004, run);
                    under = smoothstep(0.004, -0.004, above);
                }
                albedo *= lerp(1.0h, 0.60h - 0.08h * _Porous, wet);
                half smoothness = lerp(_Smoothness, max(_Smoothness, 0.52h), wet * (1.0h - _Porous)); // đất hút nước: sẫm đi chứ không bóng
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 light = sun.color * sun.shadowAttenuation;
                half lambert = saturate(dot(n, sun.direction));

                float3 halfway = sun.direction + viewDir;
                halfway /= max(length(halfway), 0.0001);
                half gloss = pow(saturate(dot(n, halfway)), exp2(3.0 + 6.0 * smoothness)) * smoothness * 0.5;

                half ambientAo = lerp(0.35h, 1.0h, i.color.a);
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ambientAo *= SampleAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                #endif
                half3 color = light * lambert * (albedo + gloss) + albedo * SampleSH(n) * ambientAo;
                half rim = pow(1.0 - saturate(dot(n, viewDir)), 4.0);
                if (film > 0.0)
                {
                    // Màng nước mỏng phủ trên đá: nhẵn, bắt sáng trời, mép trên có viền sáng.
                    float3 m = normalize(n0 + (n - n0) * 0.25);
                    half shine = 0.05 + 0.95 * pow(1.0 - saturate(dot(m, viewDir)), 3.0);
                    color = lerp(color, SampleSH(float3(0, 1, 0)) * 0.95, film * saturate(shine * 0.75 + 0.10));
                    color += light * pow(saturate(dot(m, halfway)), 300.0) * film * 0.8;
                }
                color += SampleSH(reflect(-viewDir, n)) * wet * (1.0h - _Porous) * (1.0h - under) * (0.025h + 0.42h * rim) * ambientAo;
                return half4(MixFog(clamp(color, 0.0, 6.0), i.uvFog.z), 1);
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
            #pragma target 3.5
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
            #pragma target 3.5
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
