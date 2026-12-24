// Vật liệu thực vật cho Lucent: màu lấy từ đỉnh lưới, ánh sáng xuyên qua cánh,
// và khép cánh hoa bằng tham số _Close. Lưới phải có trục Y hướng lên, gốc ở đế hoa.
Shader "Lucent/Plant"
{
    Properties
    {
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Close ("Khep canh (0 no, 1 khep)", Range(0, 1)) = 0
        _Translucency ("Anh sang xuyen canh", Range(0, 1)) = 0.55
        _Gloss ("Do bong", Range(0, 1)) = 0.15
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _Tint;
            float _Close;
            half _Translucency;
            half _Gloss;
        CBUFFER_END

        // Gập mọi điểm về phía trục giữa: góc so với phương đứng nhỏ lại, khoảng cách tới đế giữ nguyên.
        void FoldFlower(inout float3 position, inout float3 normal)
        {
            const float baseHeight = -0.0015;
            float radius = length(position.xz);
            if (_Close <= 0.0001 || radius < 0.00001) return;

            float2 outward = position.xz / radius;
            float height = position.y - baseHeight;
            float reach = sqrt(radius * radius + height * height);
            float angle = atan2(radius, height);
            float folded = angle * lerp(1.0, 0.2, _Close);

            position.xz = outward * (sin(folded) * reach);
            position.y = baseHeight + cos(folded) * reach;

            float turn = angle - folded;
            float s = sin(turn);
            float c = cos(turn);
            float normalOut = dot(normal.xz, outward);
            float2 normalSide = normal.xz - outward * normalOut;
            float newOut = normalOut * c - normal.y * s;
            normal.y = normalOut * s + normal.y * c;
            normal.xz = normalSide + outward * newOut;
        }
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
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                // centroid: tránh giá trị sai ở mép tam giác, gây chấm sáng li ti.
                centroid float3 normalWS : TEXCOORD1;
                centroid half4 color : TEXCOORD2;
                float fogFactor : TEXCOORD3;
            };

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 position = v.positionOS.xyz;
                float3 normal = v.normalOS;
                FoldFlower(position, normal);
                o.positionWS = TransformObjectToWorld(position);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normal);
                // Màu đỉnh được ghi dạng sRGB, đổi sang tuyến tính.
                half3 c = v.color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), v.color.a);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                float3 n = i.normalWS / max(length(i.normalWS), 0.0001);
                n = dot(n, viewDir) < 0.0 ? -n : n;

                half3 albedo = i.color.rgb * _Tint.rgb;
                half ao = i.color.a;

                // Bản đồ bóng quá thô cho vật vài cm, nên lấy mẫu lệch về phía mặt trời
                // để hoa vẫn nhận bóng nhà, bóng cây mà không tự đổ bóng lốm đốm.
                float3 toSun = _MainLightPosition.xyz;
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS + toSun * 0.08));
                half3 light = sun.color * sun.shadowAttenuation;

                float facing = dot(n, toSun);
                half front = saturate((facing + 0.25) / 1.25);
                half through = saturate(0.3 - facing * 0.7) * _Translucency;
                half directAo = lerp(0.55h, 1.0h, ao);
                half ambientAo = lerp(0.35h, 1.0h, ao);

                half3 color = albedo * light * (front + through) * directAo;
                color += albedo * SampleSH(n) * ambientAo;

                float3 halfway = toSun + viewDir;
                halfway /= max(length(halfway), 0.0001);
                color += light * pow(saturate(dot(n, halfway)), 24.0) * _Gloss * 0.35 * saturate(facing) * ao;

                // Chặn giá trị hỏng hoặc quá sáng trước khi qua hiệu ứng bloom.
                color = clamp(color, 0.0, 4.0);
                color = MixFog(color, i.fogFactor);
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
            // Shadows.hlsl dùng LerpWhiteTo, hàm này nằm trong CommonMaterial.hlsl.
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            float4 Vert(Attributes v) : SV_POSITION
            {
                float3 position = v.positionOS.xyz;
                float3 normal = v.normalOS;
                FoldFlower(position, normal);
                float4 clip = TransformWorldToHClip(ApplyShadowBias(
                    TransformObjectToWorld(position), TransformObjectToWorldNormal(normal), _LightDirection));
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

            float4 Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL) : SV_POSITION
            {
                float3 position = positionOS.xyz;
                float3 normal = normalOS;
                FoldFlower(position, normal);
                return TransformObjectToHClip(position);
            }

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
                float3 position = positionOS.xyz;
                float3 normal = normalOS;
                FoldFlower(position, normal);
                o.positionCS = TransformObjectToHClip(position);
                o.normalWS = TransformObjectToWorldNormal(normal);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
