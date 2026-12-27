// Mặt đất: ảnh thảm cỏ và ảnh đất sỏi phủ theo tọa độ thế giới, có lối đi và vùng đất trọc quanh cây.
// Đồi xa không gắn ảnh thì chỉ dùng hai màu trộn theo nhiễu.
Shader "Lucent/Ground"
{
    Properties
    {
        _BaseColor ("Mau chinh", Color) = (0.30, 0.36, 0.18, 1)
        _SecondColor ("Mau phu", Color) = (0.36, 0.34, 0.20, 1)
        _FarColor ("Mau khi nhin xa", Color) = (0.36, 0.45, 0.22, 1)
        _FarAmount ("Dung mau xa", Range(0, 1)) = 0
        _PathColor ("Mau loi di", Color) = (0.50, 0.42, 0.32, 1)
        _PathAmount ("Co loi di", Range(0, 1)) = 0
        _PatchColor ("Mau dat quanh cay", Color) = (0.36, 0.27, 0.19, 1)
        _Patch ("Vung dat quanh cay: x, z, ban kinh", Vector) = (0, 0, 0, 0)
        _Scale ("Do min", Float) = 3
        [Toggle] _Textured ("Dung anh", Float) = 0
        [Toggle] _BrookBed ("La long suoi", Float) = 0
        _TurfTex ("Tham co", 2D) = "gray" {}
        [Normal] _TurfNormal ("Tham co, loi lom", 2D) = "bump" {}
        _DirtTex ("Dat soi", 2D) = "gray" {}
        [Normal] _DirtNormal ("Dat soi, loi lom", 2D) = "bump" {}
        _GravelTex ("Soi suoi", 2D) = "gray" {}
        [Normal] _GravelNormal ("Soi suoi, loi lom", 2D) = "bump" {}
        _TurfTint ("Nhan mau tham co", Color) = (1, 1, 1, 1)
        _Bump ("Do san", Range(0, 1)) = 0.4
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _SecondColor;
            half4 _FarColor;
            half4 _PathColor;
            half4 _PatchColor;
            float4 _Patch;
            half _FarAmount;
            half _PathAmount;
            float _Scale;
            half _Bump;
            half4 _TurfTint;
            half _Textured;
            half _BrookBed;
        CBUFFER_END
        #include "LucentBrook.hlsl"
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
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            TEXTURE2D(_TurfTex);
            SAMPLER(sampler_TurfTex);
            TEXTURE2D(_TurfNormal);
            SAMPLER(sampler_TurfNormal);
            TEXTURE2D(_DirtTex);
            TEXTURE2D(_DirtNormal);
            TEXTURE2D(_GravelTex);
            TEXTURE2D(_GravelNormal);

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float fogFactor : TEXCOORD2;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float Hash(float2 p)
            {
                float3 q = frac(float3(p.xyx) * 0.1031);
                q += dot(q, q.yzx + 33.33);
                return frac((q.x + q.y) * q.z);
            }

            float Noise(float2 p)
            {
                float2 i = floor(p);
                float2 f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x),
                            lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            float Fractal(float2 p)
            {
                return Noise(p) * 0.5 + Noise(p * 2.3 + 5.1) * 0.3 + Noise(p * 5.7 + 9.7) * 0.2;
            }

            // Phải khớp với GrassGenerator.PathCenter.
            float PathCenter(float z)
            {
                float beyondGate = max(z - 10.0, 0.0);
                return -2.0 + 0.10 * sin(z * 0.9) + 0.010 * beyondGate * beyondGate;
            }

            float2 Turn(float2 q, float2 cs) { return float2(q.x * cs.x - q.y * cs.y, q.x * cs.y + q.y * cs.x); }

            // Thảm cỏ thật: hai lần phủ, xoay và cỡ khác nhau, trộn theo mảng loang nên không lộ ô gạch.
            void Textured(float2 p, float onDirt, float onPatch, float broad, float seen, out half3 albedo, out float2 slope)
            {
                const float2 cs = float2(0.7986, 0.6018); // xoay 37 độ
                float2 a = p / 1.10, b = Turn(p, cs) / 1.43 + 0.37;
                float2 ax = ddx(a), ay = ddy(a), bx = ddx(b), by = ddy(b);
                float pick = smoothstep(0.42, 0.58, Fractal(p * 0.9 + 3.7));
                half3 turf = lerp(SAMPLE_TEXTURE2D_GRAD(_TurfTex, sampler_TurfTex, a, ax, ay).rgb,
                                  SAMPLE_TEXTURE2D_GRAD(_TurfTex, sampler_TurfTex, b, bx, by).rgb, pick);
                float2 na = UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_TurfNormal, sampler_TurfNormal, a, ax, ay)).xy;
                float2 nb = UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_TurfNormal, sampler_TurfNormal, b, bx, by)).xy;
                float2 turfSlope = lerp(na, Turn(nb, float2(cs.x, -cs.y)), pick);
                // Mảng xanh mảng vàng rộng vài mét, để nhìn xa không đều một màu.
                turf *= _TurfTint.rgb * lerp(half3(0.88, 0.98, 0.90), half3(1.18, 1.05, 1.02), smoothstep(0.30, 0.70, broad));
                // Chỗ dày chỗ thưa cỡ gang tay tới một bước chân: còn thấy được khi ảnh đã mờ ở xa.
                turf *= 0.74 + 0.52 * Fractal(p * 2.6 + 11.0);

                float2 q = Turn(p, float2(0.9553, 0.2955)) / 1.0;
                half3 dirt = SAMPLE_TEXTURE2D_GRAD(_DirtTex, sampler_TurfTex, q, ddx(q), ddy(q)).rgb;
                float2 dirtSlope = Turn(UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_DirtNormal, sampler_TurfNormal, q, ddx(q), ddy(q))).xy, float2(0.9553, -0.2955));
                dirt *= lerp(1.0, half3(0.62, 0.56, 0.52), onPatch) * (0.86 + 0.28 * broad);

                // Mép cỏ và đất cài răng lược theo chính độ sáng của ảnh cỏ.
                float mask = saturate(onDirt * 2.2 - 0.6 + (0.10 - dot(turf, half3(0.3, 0.6, 0.1))) * 3.0 * onDirt);
                albedo = lerp(turf, dirt, mask);
                slope = lerp(turfSlope, dirtSlope, mask) * seen;
            }

            // Vũng nước đọng ở chỗ trũng của lối đi: đầy dần khi mưa, cạn từ mép vào khi tạnh.
            half3 Puddle(half3 ground, float2 p, float onPath, float3 v, Light sun)
            {
                float hollow = Noise(p * float2(1.5, 0.95) + 21.0) * 0.76 + Noise(p * 4.3 + 3.0) * 0.20 + Noise(p * 13.0) * 0.04;
                float level = lerp(0.86, 0.615, _LucentRain.z) + (1.0 - onPath) * 0.25;
                half cover = smoothstep(level, level + 0.025, hollow);
                half damp = smoothstep(level - 0.10, level, hollow); // viền đất sũng quanh vũng
                ground *= lerp(1.0h, 0.62h, damp);
                if (cover < 0.01) return ground;
                float2 ring = RainOnWater(p, _WorldSpaceCameraPos.y * 0.0011 / max(v.y * v.y, 0.02)) * 0.42;
                float2 breeze = float2(Noise(p * 9.0 + _LucentRain.w * 0.9), Noise(p * 9.0 + 40.0 - _LucentRain.w * 0.8)) - 0.5;
                float3 n = normalize(float3(ring.x + breeze.x * 0.03, 1.0, ring.y + breeze.y * 0.03));
                half fresnel = 0.03 + 0.97 * pow(1.0 - saturate(dot(n, v)), 5.0);
                float3 r = reflect(-v, n);
                half3 up = SampleSH(float3(0, 1, 0));
                // Nhìn ngang thấy bóng rừng, nhìn xuống thấy trời.
                half3 mirror = lerp(up * half3(0.22, 0.25, 0.20), lerp(up, unity_FogColor.rgb, 0.5), smoothstep(0.12, 0.55, r.y + 0.25 * (Noise(r.xz * 5.0 + p * 0.4) - 0.5)));
                float3 halfway = sun.direction + v;
                halfway /= max(length(halfway), 0.001);
                mirror += sun.color * sun.shadowAttenuation * pow(saturate(dot(n, halfway)), 500.0) * 6.0;
                return lerp(ground, ground * 0.55 * (1.0 - fresnel) + mirror * saturate(fresnel * 1.35 + 0.05), cover);
            }

            // Nhánh dùng ảnh: chỉ tính đúng những gì cần, vì mặt đất chiếm nửa màn hình.
            half4 Photographed(Varyings i, float2 p)
            {
                float distanceToEye = length(i.positionWS - _WorldSpaceCameraPos);
                float broad = Fractal(p * _Scale * 0.22);

                float onPatch = 0.0;
                float toCenter = length(i.positionWS.xz - _Patch.xy);
                if (_Patch.z > 0.01 && toCenter < _Patch.z * 1.6)
                {
                    float toPatch = toCenter + (Fractal(p * 3.3 / _Patch.z) - 0.5) * _Patch.z * 0.6;
                    onPatch = 1.0 - smoothstep(_Patch.z * 0.75, _Patch.z * 1.15, toPatch);
                }
                float width = 0.60 + 0.20 * (Noise(p * 1.7) - 0.5);
                float fromPath = abs(i.positionWS.x - PathCenter(i.positionWS.z));
                float onPath = (1.0 - smoothstep(width - 0.08, width + 0.16, fromPath)) * step(-7.2, i.positionWS.z) * _PathAmount;

                // Lòng suối là đất sỏi, bờ thì cỏ phủ xuống tới đâu hay tới đó; từng quãng có bãi bùn.
                float across = BrookAcross(i.positionWS.xz), onBed = 0.0, onMud = 0.0, onGravel = 0.0, soaked = 0.0, under = 0.0;
                if (abs(across) < 2.3)
                {
                    float rough = Fractal(i.positionWS.xz * 7.0) - 0.5;
                    onMud = BrookMud(across + rough * 0.55, i.positionWS.z + rough * 1.1);
                    onBed = saturate(max(smoothstep(-0.03, 0.03, -i.positionWS.y - BrookGrassLine(across, i.positionWS.z) + rough * 0.07), onMud * 1.1));
                    float surface = BrookSurface(i.positionWS.z);
                    soaked = (1.0 - smoothstep(surface + 0.01, surface + 0.075, i.positionWS.y + rough * 0.03)) * step(abs(across), 1.9);
                    under = smoothstep(surface + 0.004, surface - 0.010, i.positionWS.y) * step(abs(across), 1.8);
                    // Sỏi phủ từ đáy lên quá mép nước một chút, cao hơn nữa là đất bờ.
                    onGravel = _BrookBed * smoothstep(0.10, -0.03, i.positionWS.y - surface + rough * 0.13);
                }

                half3 albedo;
                float2 tilt;
                Textured(i.positionWS.xz, max(max(onPath, onPatch), onBed), max(onPatch, max(onBed * 0.85, onMud)), broad, saturate(1.0 - distanceToEye / 30.0), albedo, tilt);
                if (onGravel > 0.01)
                {
                    float2 g = i.positionWS.xz / 1.3, g2 = Turn(i.positionWS.xz, float2(0.7986, 0.6018)) / 1.75 + 0.4;
                    float2 gx = ddx(g), gy = ddy(g), hx = ddx(g2), hy = ddy(g2);
                    float swap = smoothstep(0.44, 0.56, Fractal(i.positionWS.xz * 1.3 + 8.0));
                    half3 gravel = lerp(SAMPLE_TEXTURE2D_GRAD(_GravelTex, sampler_TurfTex, g, gx, gy).rgb, SAMPLE_TEXTURE2D_GRAD(_GravelTex, sampler_TurfTex, g2, hx, hy).rgb, swap);
                    float2 lean = lerp(UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_GravelNormal, sampler_TurfNormal, g, gx, gy)).xy,
                                       Turn(UnpackNormal(SAMPLE_TEXTURE2D_GRAD(_GravelNormal, sampler_TurfNormal, g2, hx, hy)).xy, float2(0.7986, -0.6018)), swap);
                    // Chỗ nước lặng có phù sa mịn phủ lên sỏi.
                    float silt = smoothstep(0.50, 0.72, Fractal(i.positionWS.xz * 0.8 + 31.0)) * 0.55;
                    gravel = lerp(gravel, half3(0.150, 0.118, 0.078), silt);
                    albedo = lerp(albedo, gravel, onGravel);
                    tilt = lerp(tilt, lean * (1.0 - silt) * 1.5, onGravel);
                }
                float3 n = normalize(normalize(i.normalWS) + float3(tilt.x, 0, tilt.y) * _Bump * 2.2);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));

                float3 v = (_WorldSpaceCameraPos - i.positionWS) / max(distanceToEye, 0.001);
                half wet = Wetness(i.positionWS, float3(0, 1, 0));
                half dirt = max(max(onPath, onPatch), onBed);
                wet = max(wet, max(soaked, onMud * 0.75)); // bùn lũ để lại thì lâu khô
                albedo *= lerp(1.0h, lerp(0.80h, 0.52h, dirt), wet);
                albedo *= lerp(1.0h, 0.56h, onPatch * _LucentBed * (1.0h - wet));
                float net = 1.0;
                if (under > 0.01)
                {
                    // Nắng qua mặt nước gợn hắt thành lưới sáng lay động dưới đáy.
                    float2 q = i.positionWS.xz * 7.0, move = float2(0.35, -0.8) * _LucentBrook.w * 3.0;
                    float a = Noise(q + move) - Noise(q * 1.13 + 17.0 + move * 0.8 + _LucentRain.w * 0.35);
                    net = lerp(1.0, 0.82 + 0.75 * pow(saturate(1.0 - abs(a) * 2.6), 5.0), under * (1.0 - _LucentBrook.z));
                }
                half3 color = albedo * (sun.color * sun.shadowAttenuation * net * saturate(dot(n, sun.direction)) + SampleSH(n));
                color += SampleSH(reflect(-v, n)) * wet * dirt * (1.0h - under) * (0.02h + 0.30h * pow(1.0 - saturate(dot(n, v)), 4.0));
                if (_LucentRain.z > 0.01 && onPath > 0.05) color = Puddle(color, p, onPath, v, sun);
                return half4(MixFog(color, i.fogFactor), 1);
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.positionWS.xz + i.positionWS.y * 0.37;
                if (_BrookBed < 0.5) BrookCut(i.positionWS.xz);
                if (_Textured > 0.5) return Photographed(i, p);
                float distanceToEye = length(i.positionWS - _WorldSpaceCameraPos);
                // Chi tiết nhỏ mờ dần theo khoảng cách để không nhấp nháy.
                float detail = saturate(1.0 - distanceToEye / 14.0);

                float broad = Fractal(p * _Scale * 0.22);
                float fine = Fractal(p * _Scale * 4.0);
                half3 albedo = lerp(_BaseColor.rgb, _SecondColor.rgb, smoothstep(0.35, 0.65, broad));
                albedo *= lerp(1.0, 0.65 + 0.7 * fine, detail);
                albedo = lerp(albedo, _FarColor.rgb * (0.82 + 0.36 * broad), _FarAmount * smoothstep(10.0, 40.0, distanceToEye));

                // Đất trọc quanh cây bồ công anh, mép loang lổ.
                float toPatch = length(i.positionWS.xz - _Patch.xy) + (Fractal(p * 3.3 / max(_Patch.z, 0.01)) - 0.5) * _Patch.z * 0.6;
                float onPatch = (1.0 - smoothstep(_Patch.z * 0.75, _Patch.z * 1.15, toPatch)) * step(0.01, _Patch.z);
                float close = saturate(1.0 - distanceToEye / 5.0);
                float crumbs = Noise(p * 85.0) * 0.6 + Noise(p * 210.0) * 0.4;
                half3 patchColor = _PatchColor.rgb * (0.72 + 0.56 * fine) * lerp(1.0, 0.70 + 0.60 * crumbs, close);
                albedo = lerp(albedo, patchColor, onPatch);

                float width = 0.60 + 0.20 * (Noise(p * 1.7) - 0.5);
                float fromPath = abs(i.positionWS.x - PathCenter(i.positionWS.z));
                float onPath = (1.0 - smoothstep(width - 0.08, width + 0.16, fromPath)) * step(-7.2, i.positionWS.z) * _PathAmount;
                float pebble = smoothstep(0.72, 0.80, Noise(p * 26.0)) * detail;
                half3 pathColor = _PathColor.rgb * (0.78 + 0.44 * fine) + pebble * 0.07;
                albedo = lerp(albedo, pathColor, onPath);

                float3 n = normalize(i.normalWS);
                float2 e = float2(0.02 / _Scale, 0);
                float2 slope = float2(Fractal((p + e.xy) * _Scale * 4.0) - fine, Fractal((p + e.yx) * _Scale * 4.0) - fine);
                n = normalize(n - float3(slope.x, 0, slope.y) * _Bump * 5.0 * detail);

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 color = albedo * sun.color * sun.shadowAttenuation * saturate(dot(n, sun.direction));
                half3 ambient = albedo * SampleSH(n);
                #if defined(_SCREEN_SPACE_OCCLUSION)
                    ambient *= SampleAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                #endif
                color = MixFog(color + ambient, i.fogFactor);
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
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/CommonMaterial.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 place : TEXCOORD0;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                float4 clip = TransformWorldToHClip(ApplyShadowBias(
                    TransformObjectToWorld(positionOS.xyz), TransformObjectToWorldNormal(normalOS), _LightDirection));
                #if UNITY_REVERSED_Z
                    clip.z = min(clip.z, UNITY_NEAR_CLIP_VALUE);
                #else
                    clip.z = max(clip.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                o.positionCS = clip;
                o.place = TransformObjectToWorld(positionOS.xyz).xz;
                return o;
            }

            // Không khoét ở đây thì mặt sân phẳng che nắng cả lòng suối.
            half4 Frag(Varyings i) : SV_Target
            {
                if (_BrookBed < 0.5) BrookCut(i.place);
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
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 place : TEXCOORD0;
            };

            Varyings Vert(float4 positionOS : POSITION)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(positionOS.xyz);
                o.place = TransformObjectToWorld(positionOS.xyz).xz;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                if (_BrookBed < 0.5) BrookCut(i.place);
                return 0;
            }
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
                float2 place : TEXCOORD1;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(positionOS.xyz);
                o.normalWS = TransformObjectToWorldNormal(normalOS);
                o.place = TransformObjectToWorld(positionOS.xyz).xz;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                if (_BrookBed < 0.5) BrookCut(i.place);
                return half4(normalize(i.normalWS), 0);
            }
            ENDHLSL
        }
    }
}
