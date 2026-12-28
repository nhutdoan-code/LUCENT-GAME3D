// Ống tay áo len. Mesh là ống thẳng: xy là mặt cắt, z từ 0 (cổ tay) tới 1 (vai). Shader uốn ống theo cổ tay, khuỷu và vai.
Shader "Lucent/Wool"
{
    Properties
    {
        _MainTex ("Hoa van dan", 2D) = "gray" {}
        [Normal] _NormalTex ("Mui dan loi lom", 2D) = "bump" {}
        _NormalStrength ("Do manh mui dan", Range(0, 2)) = 0.9
        _Wrist ("Co tay", Vector) = (0, 0, 0, 0)
        _Elbow ("Khuyu", Vector) = (0, 0, -0.25, 0)
        _Shoulder ("Vai", Vector) = (0, 0, -0.55, 0)
        _Neck ("Goc vai", Vector) = (0, 0, -0.65, 0)
        _Back ("Huong cang tay", Vector) = (0, 0, -1, 0)
        _Dorsal ("Huong mu ban tay", Vector) = (0, 1, 0, 0)
        _Size ("Ti le", Float) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half _NormalStrength;
            float4 _Wrist, _Elbow, _Shoulder, _Neck, _Back, _Dorsal;
            float _Size;
        CBUFFER_END

        void Curve(float3 p0, float3 t0, float3 p1, float3 t1, float t, out float3 p, out float3 d)
        {
            float a = t * t, b = a * t;
            p = p0 * (2.0 * b - 3.0 * a + 1.0) + t0 * (b - 2.0 * a + t) + p1 * (3.0 * a - 2.0 * b) + t1 * (b - a);
            d = p0 * (6.0 * a - 6.0 * t) + t0 * (3.0 * a - 4.0 * t + 1.0) + p1 * (6.0 * t - 6.0 * a) + t1 * (3.0 * a - 2.0 * t);
        }

        void Bend(float3 tube, float3 tubeNormal, out float3 p, out float3 n)
        {
            float3 lower = _Elbow.xyz - _Wrist.xyz, upper = _Shoulder.xyz - _Elbow.xyz;
            float l = length(lower), u = length(upper), t = tube.z;
            float3 turn = normalize(lower / l + upper / u) * min(l, u);
            float3 center, along;
            float3 last = _Neck.xyz - _Shoulder.xyz, round = normalize(upper / u + last / length(last)) * length(last);
            if (t < 0.42) Curve(_Wrist.xyz, _Back.xyz * l, _Elbow.xyz, turn, t / 0.42, center, along);
            else if (t < 0.86) Curve(_Elbow.xyz, turn, _Shoulder.xyz, round, (t - 0.42) / 0.44, center, along);
            else Curve(_Shoulder.xyz, round, _Neck.xyz, last, (t - 0.86) / 0.14, center, along);
            along = normalize(along);
            float3 side = normalize(cross(_Dorsal.xyz, -along)), up = cross(-along, side);
            p = center + (side * tube.x + up * tube.y) * _Size;
            n = normalize(side * tubeNormal.x + up * tubeNormal.y + along * tubeNormal.z);
        }
        ENDHLSL

        Cull Off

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
            #include "LucentArm.hlsl"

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
                float4 uvFogAo : TEXCOORD2;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                Bend(v.positionOS.xyz, v.normalOS, o.positionWS, o.normalWS);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.uvFogAo = float4(v.uv, ComputeFogFactor(o.positionCS.z), v.color.a);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 n0 = normalize(i.normalWS), v = normalize(GetWorldSpaceViewDir(i.positionWS));
                half3 albedo = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uvFogAo.xy).rgb;
                float2 slope = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, i.uvFogAo.xy)).xy;
                float3 n = BumpFrom(slope * _NormalStrength, n0, i.positionWS, i.uvFogAo.xy);

                // Len thấm nước thì sẫm hẳn, sợi xẹp xuống nên mất lớp lông tơ.
                half wet = Wetness(i.positionWS, n0);
                albedo *= lerp(1.0h, 0.52h, wet);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 light = sun.color * sun.shadowAttenuation;
                half lambert = saturate((dot(n, sun.direction) + 0.15) / 1.15);
                half ao = i.uvFogAo.w;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ao *= SampleAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                #endif
                half3 sky = SampleSH(n) * ao;
                half3 color = albedo * (light * lambert * lerp(0.6h, 1.0h, i.uvFogAo.w) + sky);
                // Lông tơ bắt sáng ở mép áo.
                half fuzz = pow(1.0 - saturate(dot(n0, v)), 3.0) * (1.0 - 0.8 * wet);
                color += (albedo * 0.6 + 0.04) * fuzz * (light * saturate(dot(n0, sun.direction) * 0.5 + 0.5) * 0.45 + sky * 0.8);
                color += light * Shine(n, v, sun.direction, 0.55, 0.03) * wet;
                return half4(MixFog(clamp(color, 0.0, 6.0), i.uvFogAo.z), 1);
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
            float4 Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL) : SV_POSITION
            {
                float3 p, n;
                Bend(positionOS.xyz, normalOS, p, n);
                return TransformWorldToHClip(p);
            }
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
                float3 p;
                Bend(positionOS.xyz, normalOS, p, o.normalWS);
                o.positionCS = TransformWorldToHClip(p);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
