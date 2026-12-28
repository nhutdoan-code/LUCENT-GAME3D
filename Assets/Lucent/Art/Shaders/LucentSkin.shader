// Da tay. Mesh lưu ba tư thế: mở (POSITION), giữa chừng (TEXCOORD1, 2), nắm (TEXCOORD3, 4); _Close chạy từ mở sang nắm.
// Alpha của màu đỉnh là độ bóng: da khoảng 0.3, móng tay khoảng 0.85.
Shader "Lucent/Skin"
{
    Properties
    {
        _MainTex ("Van da", 2D) = "gray" {}
        [Normal] _NormalTex ("Van da loi lom", 2D) = "bump" {}
        _Tiling ("So lan lap moi met", Float) = 38
        _NormalStrength ("Do manh van da", Range(0, 2)) = 0.6
        _Close ("Nam lai", Range(0, 1)) = 0
        [Toggle] _Morph ("Co tu the nam", Float) = 1
        _WristTurn ("Co tay gap", Vector) = (0, 0, 0, 1)
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            float _Tiling;
            half _NormalStrength;
            float _Close;
            half _Morph;
            float4 _WristTurn;
        CBUFFER_END

        struct Hand
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            half4 color : COLOR;
            float3 halfPosition : TEXCOORD1;
            float3 halfNormal : TEXCOORD2;
            float3 gripPosition : TEXCOORD3;
            float3 gripNormal : TEXCOORD4;
        };

        // Đi theo đường cong qua tư thế giữa chừng, nên các ngón cuộn lại chứ không ngắn đi.
        void Posed(Hand v, out float3 p, out float3 n)
        {
            float t = _Close * _Morph, a = (1.0 - t) * (1.0 - 2.0 * t), b = 4.0 * t * (1.0 - t), c = t * (2.0 * t - 1.0);
            p = v.positionOS.xyz;
            n = v.normalOS;
            if (t > 0.0)
            {
                p = p * a + v.halfPosition * b + v.gripPosition * c;
                n = normalize(n * a + v.halfNormal * b + v.gripNormal * c);
            }
            p -= n * 0.0012 * smoothstep(-0.020, -0.034, p.z); // lọt hẳn trong cổ áo
            // Phần trên cổ tay đi theo cẳng tay, nên cổ tay gập thật chứ không gãy khúc.
            float4 q = normalize(lerp(float4(0, 0, 0, 1), _WristTurn, smoothstep(0.014, -0.030, p.z)));
            p += 2.0 * cross(q.xyz, cross(q.xyz, p) + q.w * p);
            n += 2.0 * cross(q.xyz, cross(q.xyz, n) + q.w * n);
        }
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
            #include "LucentArm.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalTex);
            SAMPLER(sampler_NormalTex);

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half4 color : TEXCOORD2;
                float4 restFog : TEXCOORD3; // chỗ trên bàn tay mở: vân da dính vào da, không trôi khi nắm lại
                float3 restNormal : TEXCOORD4;
            };

            Varyings Vert(Hand v)
            {
                Varyings o;
                float3 p, n;
                Posed(v, p, n);
                o.positionWS = TransformObjectToWorld(p);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(n);
                half3 c = v.color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), v.color.a);
                o.restFog = float4(v.positionOS.xyz, ComputeFogFactor(o.positionCS.z));
                o.restNormal = v.normalOS;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 n0 = normalize(i.normalWS);
                float3 r = i.restFog.xyz * _Tiling, w = pow(abs(normalize(i.restNormal)), 4.0);
                // Lấy mặt nào quay về phía mình nhiều nhất, trộn hẹp ở chỗ giao.
                w /= w.x + w.y + w.z;
                half3 detail = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, r.zy).rgb * w.x
                             + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, r.xz).rgb * w.y
                             + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, r.xy).rgb * w.z;
                half nail = smoothstep(0.45, 0.80, i.color.a);
                float2 sx = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, r.zy)).xy;
                float2 sy = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, r.xz)).xy;
                float2 sz = UnpackNormal(SAMPLE_TEXTURE2D(_NormalTex, sampler_NormalTex, r.xy)).xy;
                float strength = _NormalStrength * (1.0 - nail);
                float3 n = n0;
                n += BumpFrom(sx * strength * w.x, n0, i.positionWS, r.zy) - n0;
                n += BumpFrom(sy * strength * w.y, n0, i.positionWS, r.xz) - n0;
                n += BumpFrom(sz * strength * w.z, n0, i.positionWS, r.xy) - n0;
                n = normalize(n);

                half3 albedo = i.color.rgb * lerp(detail * 4.6, 1.0, nail * 0.8);
                half wet = Wetness(i.positionWS, n0);
                albedo *= lerp(1.0h, 0.86h, wet);

                float3 v = normalize(GetWorldSpaceViewDir(i.positionWS));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 light = sun.color * sun.shadowAttenuation;
                // Ánh sáng ngấm vào da rồi ló ra: vùng giáp bóng tối ngả đỏ, vân da bớt gắt.
                float soft = dot(normalize(lerp(n, n0, 0.55)), sun.direction), sharp = dot(n, sun.direction);
                half3 through = saturate((float3(soft, lerp(soft, sharp, 0.6), sharp) + float3(0.26, 0.07, 0.03)) / float3(1.26, 1.07, 1.03));
                through *= through * 0.25 + 0.75;

                half ao = 1.0;
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ao = SampleAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                #endif
                float roughness = lerp(lerp(0.52, 0.27, nail), 0.22, wet * 0.8);
                half3 color = albedo * (light * through + SampleSH(n) * lerp(half3(1.0, 1.0, 1.0), half3(1.05, 0.98, 0.95), ao) * ao);
                color += light * Shine(n, v, sun.direction, roughness, 0.030);
                half rim = pow(1.0 - saturate(dot(n, v)), 5.0);
                color += SampleSH(reflect(-v, n)) * (0.028 + 0.35 * rim) * (1.0 - roughness) * ao;
                return half4(MixFog(clamp(color, 0.0, 6.0), i.restFog.w), 1);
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
            float4 Vert(Hand v) : SV_POSITION
            {
                float3 p, n;
                Posed(v, p, n);
                return TransformWorldToHClip(TransformObjectToWorld(p));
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

            Varyings Vert(Hand v)
            {
                Varyings o;
                float3 p, n;
                Posed(v, p, n);
                o.positionCS = TransformWorldToHClip(TransformObjectToWorld(p));
                o.normalWS = TransformObjectToWorldNormal(n);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
