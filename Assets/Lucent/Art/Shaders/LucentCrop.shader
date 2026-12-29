// Cây trong luống: mỗi lá, hoa, quả nhớ chỗ mọc, ngày sinh và ngày rụng (build_garden.py ghi sẵn trong model).
// _Growth đi từ 0 (vừa trồng) tới 1 (trưởng thành), cây lớn liên tục trên card đồ họa, không tráo model và không tốn CPU.
// Phần ánh sáng giống LucentFoliage; thêm độ bóng cho vỏ quả.
Shader "Lucent/Crop"
{
    Properties
    {
        _BaseColor ("Tint", Color) = (1, 1, 1, 1)
        _MainTex ("Anh canh la", 2D) = "gray" {}
        [Normal] _NormalTex ("Do loi lom", 2D) = "bump" {}
        _Cutoff ("Nguong cat mep la", Range(0, 1)) = 0.4
        _Translucency ("Anh sang xuyen la", Range(0, 1)) = 0.6
        _Sway ("Do dung dua", Range(0, 2)) = 1
        _Gloss ("Vo qua bong", Range(0, 1)) = 0
        _Growth ("Da lon toi dau", Range(0, 1)) = 1
        _Small ("Co cay luc moi moc", Range(0.05, 1)) = 0.3
        _Full ("Lon het co luc", Range(0.1, 1)) = 0.7
        _Aging ("La vang di luc cuoi vu", Range(0, 1)) = 0
        _Flat ("Dat phang: la khong chui xuong dat", Range(0, 1)) = 0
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
            half _Gloss;
            float _Growth;
            float _Small;
            float _Full;
            float _Aging;
            float _Flat;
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
            float4 pivotBirth : TEXCOORD1; // xyz: chỗ mọc ra, w: ngày sinh + 10 * độ rung (mỗi nấc 0,25 mm)
            float4 rootEnd : TEXCOORD2;    // xyz: gốc cây, w: ngày rụng + 10 * loại
        };

        // Loại: 0 lá, 1 thân dài dần, 2 quả dâu, 3 quả lý chua, 4 hoa và cuống, 5 đứng yên (cọc, rơm), 6 quả đậu, 7 đài quả, 8 lá sẽ ngả vàng khi già, 9 hạt trên quả dâu.
        struct Organ { float3 p; float size; float kind; float age; float birth; float flex; };

        Organ Grow(Attributes v)
        {
            Organ o;
            o.p = v.positionOS.xyz;
            o.kind = floor(v.rootEnd.w * 0.1 + 0.001);
            o.size = 1.0;
            float loose = floor((v.pivotBirth.w + 1.0) * 0.1);
            o.birth = v.pivotBirth.w - loose * 10.0;
            o.age = _Growth - o.birth;
            o.flex = 0.0;
            if (o.kind > 4.5 && o.kind < 5.5) return o;
            float end = v.rootEnd.w - o.kind * 10.0;
            float span = o.kind < 0.5 || (o.kind > 7.5 && o.kind < 8.5) ? 0.14 : o.kind < 1.5 ? 0.018 : o.kind > 3.5 && o.kind < 4.5 ? 0.05 : 0.22;
            float whole = lerp(_Small, 1.0, smoothstep(0.0, _Full, _Growth));
            float own = smoothstep(0.0, span, o.age) * (1.0 - smoothstep(end - 0.04, end, _Growth));
            if (o.kind > 0.5 && o.kind < 1.5) own *= lerp(_Translucency < 0.01 ? 0.38 : 0.80, 1.0, smoothstep(0.0, 0.35, o.age)); // chồi non mảnh, già thì to ra
            o.p = v.pivotBirth.xyz + (o.p - v.pivotBirth.xyz) * own;
            o.p = v.rootEnd.xyz + (o.p - v.rootEnd.xyz) * whole;
            if (_Flat > 0.5 && (o.kind < 0.5 || (o.kind > 7.5 && o.kind < 8.5))) o.p.y = max(o.p.y, v.rootEnd.y + 0.022);
            o.size = own * whole;
            o.flex = loose * 0.00025 * o.size;
            return o;
        }

        // Màu theo tuổi: quả đổi màu khi chín, lá khoai vàng dần từ gốc lên khi củ đã già.
        half3 Aged(half3 c, Organ o, float side)
        {
            if (o.kind > 1.5 && o.kind < 2.5)
            {
                float k = smoothstep(0.10, 0.28, o.age + side * 0.025); // mặt hứng nắng đỏ trước
                return lerp(lerp(half3(0.434, 0.552, 0.209), half3(0.73, 0.434, 0.305), saturate(k * 2.0)), c, saturate(k * 2.0 - 1.0));
            }
            if (o.kind > 2.5 && o.kind < 3.5)
            {
                float k = smoothstep(0.06, 0.20, o.age);
                return lerp(lerp(half3(0.21, 0.305, 0.065), half3(0.13, 0.012, 0.02), saturate(k * 2.0)), c, saturate(k * 2.0 - 1.0));
            }
            if (o.kind > 8.5) c = lerp(c * half3(0.62, 0.95, 0.70), c, smoothstep(0.08, 0.22, o.age)); // hạt xanh nhạt rồi vàng nâu
            else if (o.kind > 7.5) c *= lerp(half3(0.42, 0.78, 0.95), half3(1, 1, 1), smoothstep(0.38, 0.62, o.age)); // lúc non vẫn xanh
            else if (_Aging > 0.0 && o.kind < 1.5)
            {
                // Lá mọc trước tàn trước; mỗi lá sớm muộn khác nhau, vàng xỉn rồi nâu ở gần gốc.
                float own = frac(sin(o.birth * 913.7) * 437.58);
                float turn = 0.78 + 0.22 * o.birth + 0.16 * own;
                float old = _Aging * smoothstep(turn, turn + 0.16, _Growth);
                half3 dry = lerp(half3(2.15, 1.12, 0.62), half3(1.35, 0.60, 0.42), smoothstep(turn + 0.14, turn + 0.24, _Growth));
                c *= lerp(half3(1, 1, 1), dry, old * (o.kind < 0.5 ? 1.0 : 0.5));
            }
            if (o.kind > 0.5 && o.kind < 1.5) c *= lerp(half3(0.80, 1.25, 0.55), half3(1, 1, 1), smoothstep(0.02, 0.16, o.age)); // chồi non còn xanh
            return c;
        }

        // Cả cây nghiêng theo gió tùy độ cao, nên lá, cuống và quả luôn đi cùng nhau.
        // Riêng phiến lá rung thêm quanh cuống của nó; thân, cuống, hoa, quả có độ rung bằng 0 nên không bao giờ rời nhau.
        float3 LeafSway(Organ o, float3 foot)
        {
            float3 p = TransformObjectToWorld(o.p);
            if (o.kind > 4.5 && o.kind < 5.5) return p;
            float height = max(o.p.y - 0.2, 0.0);
            float2 q = p.xz * 0.35 - _LucentWind.zw * 0.45;
            float gust = 0.55 + 0.45 * sin(q.x * 1.3 + q.y * 0.9);
            p.xz += _LucentWind.xy * 0.0011 * height * height * gust * _Sway;
            float3 home = TransformObjectToWorld(foot);
            float2 r = home.xz * 1.7 - _LucentWind.zw * 1.5;
            float2 near = (p.xz - home.xz) * 5.0;
            float strong = saturate(0.35 + 0.12 * length(_LucentWind.xy)) * gust;
            return p + float3(0.35 * sin(r.x + home.y * 5.3 + near.x), sin(r.y * 1.4 + home.y * 4.1 + near.y), 0.35 * cos(r.y + home.y * 6.1 + near.x)) * o.flex * strong;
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
                Organ g = Grow(v);
                o.positionWS = LeafSway(g, v.pivotBirth.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(v.normalOS);
                half3 c = v.color.rgb;
                o.color = half4(Aged(c * (c * (c * 0.305306011h + 0.682171111h) + 0.012522878h), g, v.normalOS.y), v.color.a);
                o.uvFog = float3(v.uv, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i, bool upside : SV_IsFrontFace) : SV_Target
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
                // Mặt dưới lá nhạt và xám hơn vì có lông tơ, gần như không bóng.
                half under = (uv.y < 0.5 || uv.x < 0.5) && _Gloss < 0.01 && !upside ? 1.0h : 0.0h;
                albedo = lerp(albedo, lerp(albedo, dot(albedo, 0.333h).xxx, 0.35h) * 1.45h, under);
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
                color += light * pow(saturate(dot(n, halfway)), lerp(20.0, 40.0, wet)) * lerp(0.05, 0.15, wet) * ao * (1.0h - 0.8h * under);
                color += SampleSH(n) * wet * ao * 0.018h;
                // Vỏ quả nhẵn: một đốm nắng nhỏ và ánh trời ở mép.
                half rim = pow(1.0 - saturate(dot(soft, viewDir)), 4.0);
                color += (light * pow(saturate(dot(n, halfway)), 90.0) * 0.55 + SampleSH(reflect(-viewDir, soft)) * (0.03h + 0.30h * rim) * ao) * _Gloss;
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
                Organ g = Grow(v);
                float3 p = LeafSway(g, v.pivotBirth.xyz);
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
                Organ g = Grow(v);
                float3 p = LeafSway(g, v.pivotBirth.xyz);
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
                Organ g = Grow(v);
                float3 p = LeafSway(g, v.pivotBirth.xyz);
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
