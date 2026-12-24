// Cây to và rừng xa: pháp tuyến hướng ra khỏi tán nên ánh sáng mềm, lá và cành đung đưa theo gió.
// Kênh alpha của màu: 255 là thân và cành, nhỏ hơn là lá (đồng thời là độ thoáng).
Shader "Lucent/Tree"
{
    Properties
    {
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Translucency ("Anh sang xuyen la", Range(0, 1)) = 0.45
        _Sway ("Do dung dua", Range(0, 2)) = 1
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _Tint;
            half _Translucency;
            float _Sway;
        CBUFFER_END

        float4 _LucentWind; // xy: hướng gió, zw: quãng đường gió đã đi

        float3 TreeSway(float3 p, float height, half alpha)
        {
            float2 root = float2(unity_ObjectToWorld._m03, unity_ObjectToWorld._m23);
            float2 q = root - _LucentWind.zw * 0.35;
            float gust = 0.6 + 0.4 * sin(q.x * 0.5 + q.y * 0.35);
            // Càng cao càng ngả nhiều.
            float bend = 0.0018 * height * height * gust * _Sway;
            p.xz += _LucentWind.xy * bend;
            // Lá rung riêng từng chỗ, thân cành thì không.
            float leaf = step(alpha, 0.95);
            float2 r = p.xz * 2.3 - _LucentWind.zw * 1.6;
            p += float3(sin(r.x + p.y * 3.1), 0.6 * sin(r.y * 1.3 + p.y * 2.2), cos(r.y + p.y * 2.7)) * 0.018 * leaf * _Sway;
            return p;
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
                float3 normal = v.normalOS;
                float3 rigid = TransformObjectToWorld(v.positionOS.xyz);
                o.positionWS = TreeSway(rigid, max(v.positionOS.y, 0.0), v.color.a);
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

                half3 albedo = i.color.rgb * _Tint.rgb;
                half ao = i.color.a;

                float3 toSun = _MainLightPosition.xyz;
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS + toSun * 0.12));
                half3 light = sun.color * sun.shadowAttenuation;
                half leaf = step(ao, 0.95h);

                float facing = dot(n, toSun);
                half front = lerp(saturate(facing), saturate((facing + 0.35) / 1.35), leaf);
                half through = pow(saturate(dot(viewDir, -toSun)), 2.0) * _Translucency * leaf;
                half3 color = albedo * light * (front + through) * lerp(0.45h, 1.0h, ao);
                color += albedo * SampleSH(n) * lerp(0.30h, 1.0h, ao);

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
                half4 color : COLOR;
            };

            float4 Vert(Attributes v) : SV_POSITION
            {
                float3 p = TreeSway(TransformObjectToWorld(v.positionOS.xyz), max(v.positionOS.y, 0.0), v.color.a);
                float4 clip = TransformWorldToHClip(ApplyShadowBias(p, TransformObjectToWorldNormal(v.normalOS), _LightDirection));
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

            float4 Vert(float4 positionOS : POSITION, half4 color : COLOR) : SV_POSITION
            {
                return TransformWorldToHClip(TreeSway(TransformObjectToWorld(positionOS.xyz), max(positionOS.y, 0.0), color.a));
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

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, half4 color : COLOR)
            {
                Varyings o;
                o.positionCS = TransformWorldToHClip(TreeSway(TransformObjectToWorld(positionOS.xyz), max(positionOS.y, 0.0), color.a));
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target { return half4(normalize(i.normalWS), 0); }
            ENDHLSL
        }
    }
}
