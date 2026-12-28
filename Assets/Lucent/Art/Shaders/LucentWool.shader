// Ống tay áo len. Mesh là ống thẳng: xy là mặt cắt, z từ 0 (cổ tay) tới 1 (vai). Shader uốn ống theo cổ tay, khuỷu và vai.
Shader "Lucent/Wool"
{
    Properties
    {
        _MainTex ("Hoa van dan", 2D) = "gray" {}
        [Normal] _NormalTex ("Mui dan loi lom", 2D) = "bump" {}
        _NormalStrength ("Do manh mui dan", Range(0, 2)) = 0.9
        _Joint ("Gap khuyu, up ngua cang tay, luc nam, luc bap tay", Vector) = (0, 0, 0, 0)
        _Shoulder ("Khop vai", Vector) = (0, 0, 0, 0)
        _Upper ("Huong canh tay tren", Vector) = (0, 0, 0, 1)
        _Chest ("Than nguoi so voi canh tay", Vector) = (0, 0, 0, 1)
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half _NormalStrength;
            float4 _Joint, _Shoulder, _Upper, _Chest;
        CBUFFER_END

        // Khớp với UPPER trong build_hands.py và ArmSolver.cs. Khuỷu ở z = 0, vai ở z = -UPPER.
        #define UPPER 0.290
        #define FORE 0.250

        float3 Turned(float4 q, float3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
        float Bell(float x, float w) { x /= w; return exp(-x * x); }

        // Một điểm trên ống tay áo thẳng -> chỗ của nó khi cánh tay co gập. Trục y phía bắp tay, x phía thân người.
        float3 Worn(float3 p)
        {
            float flex = _Joint.x, twist = _Joint.y, squeeze = _Joint.z, pull = _Joint.w;
            float bent = saturate(flex / 1.9);
            float r = max(length(p.xy), 1e-4);
            float2 way = p.xy / r;
            float a = atan2(way.x, way.y), z = p.z;

            // Bắp tay phồng lên và dồn về phía vai khi co; cơ cẳng tay căng khi nắm chặt.
            float lift = pull * (0.003 + 0.008 * bent) * pow(saturate(way.y), 1.5) * Bell(z + lerp(0.135, 0.155, bent), 0.055);
            lift += pull * 0.003 * pow(saturate(-way.y), 1.5) * Bell(z + 0.17, 0.06);
            lift += squeeze * 0.0055 * pow(saturate(dot(way, float2(0.8, 0.6))), 1.5) * Bell(z - 0.065, 0.045);
            lift += squeeze * 0.0040 * pow(saturate(dot(way, float2(-0.9, 0.3))), 1.5) * Bell(z - 0.055, 0.045);
            // Gập khuỷu: vải dồn nếp ở mặt trong, căng ra ở mỏm khuỷu.
            float inside = saturate(way.y * 0.75 + 0.35);
            lift += bent * 0.0060 * inside * Bell(z, 0.055) * sin(z * 175.0 + 1.1 * cos(a * 2.0) + 0.8);
            lift += bent * 0.0075 * pow(saturate(-way.y), 5.0) * Bell(z - 0.004, 0.020);
            lift -= bent * 0.0030 * pow(saturate(-way.y), 2.0) * (Bell(z - 0.05, 0.022) + Bell(z + 0.05, 0.022));
            // Vài nếp lỏng tự nhiên, nếp xoắn khi úp ngửa cẳng tay, vải dồn trên cổ áo.
            float loose = smoothstep(FORE - 0.045, FORE - 0.085, z);
            lift += loose * 0.0011 * (sin(z * 62.0 + a * 1.0 + 1.0) + 0.7 * sin(z * 104.0 - a * 2.0));
            lift += loose * 0.0013 * abs(twist) * sin(z * 95.0 + a * 2.0 * sign(twist)) * smoothstep(0.0, 0.05, z);
            lift += 0.0022 * Bell(z - (FORE - 0.070), 0.018) * sin(z * 330.0 + 1.5 * sin(a) + sin(a * 2.0));
            p.xy += way * lift;

            // Cẳng tay xoay úp ngửa: hai xương quấn nhau nên xoay dần từ khuỷu xuống cổ tay.
            float s, c;
            sincos(twist * smoothstep(-0.01, FORE - 0.02, z), s, c);
            p.xy = float2(p.x * c + p.y * s, p.y * c - p.x * s);
            // Gập quanh khớp khuỷu.
            sincos(flex * smoothstep(-0.040, 0.040, z), s, c);
            p.yz = float2(p.y * c + p.z * s, p.z * c - p.y * s);
            // Cầu vai: phía thân người giữ theo thân, phía cánh tay theo cánh tay.
            p.z += UPPER;
            float body = 1.0 - smoothstep(-UPPER - 0.035, -UPPER + 0.095, z);
            float4 hold = _Chest * (_Chest.w < 0.0 ? -1.0 : 1.0);
            p = Turned(normalize(lerp(float4(0, 0, 0, 1), hold, body)), p);
            return _Shoulder.xyz + Turned(_Upper, p);
        }

        // Pháp tuyến tính lại từ mặt áo đã uốn, nên nếp gấp và bắp cơ bắt sáng đúng.
        void Bend(float3 tube, float3 n0, out float3 p, out float3 n)
        {
            float3 side = normalize(cross(n0, abs(n0.z) < 0.8 ? float3(0, 0, 1) : float3(0, 1, 0))), along = cross(n0, side);
            p = Worn(tube);
            n = normalize(cross(Worn(tube + side * 0.002) - p, Worn(tube + along * 0.002) - p));
            p = TransformObjectToWorld(p);
            n = TransformObjectToWorldNormal(n);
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
