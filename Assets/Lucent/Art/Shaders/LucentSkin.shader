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
        _Force ("Luc siet", Range(0, 1)) = 0
        [HideInInspector] _HasRod ("Dang cham quai", Float) = 0
        [HideInInspector] _Rod0 ("Quai 0", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod1 ("Quai 1", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod2 ("Quai 2", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod3 ("Quai 3", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod4 ("Quai 4", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod5 ("Quai 5", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod6 ("Quai 6", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod7 ("Quai 7", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod8 ("Quai 8", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod9 ("Quai 9", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod10 ("Quai 10", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod11 ("Quai 11", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod12 ("Quai 12", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod13 ("Quai 13", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod14 ("Quai 14", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod15 ("Quai 15", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod16 ("Quai 16", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod17 ("Quai 17", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod18 ("Quai 18", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod19 ("Quai 19", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod20 ("Quai 20", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod21 ("Quai 21", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod22 ("Quai 22", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod23 ("Quai 23", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod24 ("Quai 24", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod25 ("Quai 25", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod26 ("Quai 26", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod27 ("Quai 27", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod28 ("Quai 28", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod29 ("Quai 29", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod30 ("Quai 30", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Rod31 ("Quai 31", Vector) = (0, 0, 0, 0)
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
            float _Force;
            float _HasRod;
            float4 _Rod0, _Rod1, _Rod2, _Rod3, _Rod4, _Rod5, _Rod6, _Rod7, _Rod8, _Rod9, _Rod10, _Rod11, _Rod12, _Rod13, _Rod14, _Rod15, _Rod16, _Rod17, _Rod18, _Rod19, _Rod20, _Rod21, _Rod22, _Rod23, _Rod24, _Rod25, _Rod26, _Rod27, _Rod28, _Rod29, _Rod30, _Rod31;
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
            float3 clenchPosition : TEXCOORD5; // siet het suc: dot ngon, gan va co noi len, thit ep bet vao quai
            float3 clenchNormal : TEXCOORD6;
            float3 clenchColor : TEXCOORD7;
        };

        // Chỉ siết khi các ngón đã khép gần hết.
        float Force() { return _Force * _Morph * smoothstep(0.80, 1.0, _Close); }

        // Quai bình là ống cứng: điểm nào rơi vào trong ống thì đẩy ra mặt ống.
        void Around(float3 a, float3 b, float3 p, inout float best, inout float3 from)
        {
            float3 d = b - a, q = a + d * saturate(dot(p - a, d) / dot(d, d));
            float r = distance(p, q);
            if (r < best) { best = r; from = q; }
        }

        bool PushOut(inout float3 p)
        {
            float best = 1.0;
            float3 q = 0.0;
            Around(_Rod0.xyz, _Rod1.xyz, p, best, q);
            Around(_Rod1.xyz, _Rod2.xyz, p, best, q);
            Around(_Rod2.xyz, _Rod3.xyz, p, best, q);
            Around(_Rod3.xyz, _Rod4.xyz, p, best, q);
            Around(_Rod4.xyz, _Rod5.xyz, p, best, q);
            Around(_Rod5.xyz, _Rod6.xyz, p, best, q);
            Around(_Rod6.xyz, _Rod7.xyz, p, best, q);
            Around(_Rod7.xyz, _Rod8.xyz, p, best, q);
            Around(_Rod8.xyz, _Rod9.xyz, p, best, q);
            Around(_Rod9.xyz, _Rod10.xyz, p, best, q);
            Around(_Rod10.xyz, _Rod11.xyz, p, best, q);
            Around(_Rod11.xyz, _Rod12.xyz, p, best, q);
            Around(_Rod12.xyz, _Rod13.xyz, p, best, q);
            Around(_Rod13.xyz, _Rod14.xyz, p, best, q);
            Around(_Rod14.xyz, _Rod15.xyz, p, best, q);
            Around(_Rod15.xyz, _Rod16.xyz, p, best, q);
            Around(_Rod16.xyz, _Rod17.xyz, p, best, q);
            Around(_Rod17.xyz, _Rod18.xyz, p, best, q);
            Around(_Rod18.xyz, _Rod19.xyz, p, best, q);
            Around(_Rod19.xyz, _Rod20.xyz, p, best, q);
            Around(_Rod20.xyz, _Rod21.xyz, p, best, q);
            Around(_Rod21.xyz, _Rod22.xyz, p, best, q);
            Around(_Rod22.xyz, _Rod23.xyz, p, best, q);
            Around(_Rod23.xyz, _Rod24.xyz, p, best, q);
            Around(_Rod24.xyz, _Rod25.xyz, p, best, q);
            Around(_Rod25.xyz, _Rod26.xyz, p, best, q);
            Around(_Rod26.xyz, _Rod27.xyz, p, best, q);
            Around(_Rod27.xyz, _Rod28.xyz, p, best, q);
            Around(_Rod28.xyz, _Rod29.xyz, p, best, q);
            Around(_Rod29.xyz, _Rod30.xyz, p, best, q);
            Around(_Rod30.xyz, _Rod31.xyz, p, best, q);
            float r = _Rod0.w + 0.0003;
            if (best >= r - 0.00001) return false;
            p = q + (p - q) / max(best, 0.0001) * r;
            return true;
        }

        float3 Pressed(float3 p)
        {
            // Ở chỗ quai gập, ra khỏi đoạn này có thể lọt vào đoạn kia, nên thử lại vài lần. Bàn tay ở xa quai thì bỏ qua luôn.
            if (_HasRod < 0.5) return p;
            if (PushOut(p) && PushOut(p) && PushOut(p)) PushOut(p);
            return p;
        }

        // Đi theo đường cong qua tư thế giữa chừng, nên các ngón cuộn lại chứ không ngắn đi.
        void Posed(Hand v, out float3 p, out float3 n)
        {
            float t = _Close * _Morph, a = (1.0 - t) * (1.0 - 2.0 * t), b = 4.0 * t * (1.0 - t), c = t * (2.0 * t - 1.0);
            p = v.positionOS.xyz;
            n = v.normalOS;
            if (t > 0.0)
            {
                p = p * a + v.halfPosition * b + v.gripPosition * c;
                n = n * a + v.halfNormal * b + v.gripNormal * c;
                float f = Force();
                p += (v.clenchPosition - v.gripPosition) * f;
                n = normalize(n + (v.clenchNormal - v.gripNormal) * f);
            }
            p -= n * 0.0012 * smoothstep(-0.020, -0.034, p.z); // lọt hẳn trong cổ áo
            // Phần trên cổ tay đi theo cẳng tay, nên cổ tay gập thật chứ không gãy khúc.
            float4 q = normalize(lerp(float4(0, 0, 0, 1), _WristTurn, smoothstep(0.014, -0.030, p.z)));
            p += 2.0 * cross(q.xyz, cross(q.xyz, p) + q.w * p);
            n += 2.0 * cross(q.xyz, cross(q.xyz, n) + q.w * n);
            p = Pressed(p);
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
                half3 c = lerp(v.color.rgb, v.clenchColor, Force());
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
