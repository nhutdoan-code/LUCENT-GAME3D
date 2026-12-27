// Cỏ: màu và độ cao lấy từ đỉnh, đung đưa thành từng đợt sóng theo hướng gió của game.
Shader "Lucent/Grass"
{
    Properties
    {
        _Tint ("Tint", Color) = (1, 1, 1, 1)
        _Grow ("Muc do moc", Range(0, 1)) = 1
        _Translucency ("Anh sang xuyen la", Range(0, 1)) = 0.5
        _FadeStart ("Bat dau thap dan (m)", Float) = 0
        _FadeEnd ("Bien mat tai (m), 0 la khong dung", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _Tint;
            float _Grow;
            half _Translucency;
            float _FadeStart;
            float _FadeEnd;
        CBUFFER_END

        #include "LucentBrook.hlsl"
        float4 _LucentWind; // xy: hướng gió, zw: quãng đường gió đã đi

        // Lưới cỏ ghi sẵn tọa độ thế giới. tip: 0 ở gốc, 1 ở ngọn.
        float3 Sway(float3 p, float tip)
        {
            float2 q = p.xz - _LucentWind.zw;
            float gust = sin(q.x * 0.9 + q.y * 0.5) + sin(q.y * 1.1 - q.x * 0.4 + 1.7);
            float flutter = sin((q.x + q.y) * 5.0 + p.x * 9.0);
            float bend = (0.030 + 0.020 * gust + 0.006 * flutter) * tip * tip;
            p.xz += _LucentWind.xy * bend;
            p.y -= abs(bend) * 0.35;
            return p;
        }

        // Cỏ chưa mọc, hoặc lớp cỏ mảnh ở xa người chơi, thì chìm dần xuống đất.
        float SinkDepth(float3 p)
        {
            float sink = (1.0 - _Grow) * 0.45;
            if (_FadeEnd > 0.0)
                sink = max(sink, 0.20 * smoothstep(_FadeStart, _FadeEnd, distance(p.xz, _WorldSpaceCameraPos.xz)));
            // Bên suối cỏ mọc theo dốc bờ; dưới lòng suối và trên bãi bùn thì không có cỏ.
            float s = BrookAcross(p.xz);
            if (abs(s) < 2.3)
            {
                float height = BrookHeight(s, p.z);
                sink += -height + (p.z > 9.8 || p.x > 8.8 ? 0.28 : 0.12) * max(smoothstep(-0.02, 0.025, -height - BrookGrassLine(s, p.z)), smoothstep(0.35, 0.65, BrookMud(s + 0.10 * sin(p.z * 7.0 + 2.0 * sin(p.x * 9.0)), p.z)));
            }
            return sink;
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
            #include "LucentRain.hlsl"

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half4 color : TEXCOORD1;
                float fogFactor : TEXCOORD2;
            };

            Varyings Vert(float4 positionOS : POSITION, half4 color : COLOR)
            {
                Varyings o;
                float3 p = TransformObjectToWorld(positionOS.xyz);
                p.y -= SinkDepth(p);
                o.positionWS = Sway(p, color.a);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                half3 c = color.rgb;
                o.color = half4(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), color.a);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half tip = i.color.a;
                half wet = _LucentRain.y;
                half3 albedo = i.color.rgb * _Tint.rgb * lerp(1.0h, 0.84h, wet);
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS + float3(0, 0.03, 0)));

                // Mặt lá suy ra từ đạo hàm, nên mỗi lá bắt sáng một kiểu; trộn với hướng lên để cả thảm vẫn liền.
                float3 n = cross(ddx(i.positionWS), ddy(i.positionWS));
                n /= max(length(n), 1e-9);
                n *= dot(n, viewDir) < 0.0 ? -1.0 : 1.0;
                n = normalize(n * 0.75 + float3(0, 1.0, 0));
                half diffuse = saturate(dot(n, sun.direction)) * 0.85 + 0.10;
                float3 halfway = sun.direction + viewDir;
                halfway /= max(length(halfway), 0.0001);
                half gloss = pow(saturate(dot(n, halfway)), lerp(26.0, 48.0, wet)) * lerp(0.045, 0.16, wet) * tip;
                half back = pow(saturate(dot(viewDir, -sun.direction)), 3.0) * _Translucency;
                half depth = lerp(0.50h, 1.0h, saturate(tip * 1.6h));

                half3 color = albedo * sun.color * sun.shadowAttenuation * (diffuse + back) * depth;
                color += sun.color * sun.shadowAttenuation * gloss;
                color += albedo * SampleSH(n) * depth;
                color += SampleSH(n) * wet * tip * 0.022h;
                color = MixFog(color, i.fogFactor);
                return half4(color, 1);
            }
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
                float3 p = TransformObjectToWorld(positionOS.xyz);
                p.y -= SinkDepth(p);
                return TransformWorldToHClip(Sway(p, color.a));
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

            float4 Vert(float4 positionOS : POSITION, half4 color : COLOR) : SV_POSITION
            {
                float3 p = TransformObjectToWorld(positionOS.xyz);
                p.y -= SinkDepth(p);
                return TransformWorldToHClip(Sway(p, color.a));
            }

            half4 Frag() : SV_Target { return half4(0, 1, 0, 0); }
            ENDHLSL
        }
    }
}
