// Các vệt mưa quanh người nhìn. Lưới là các que dọc đứng im trong một khối hộp;
// shader cho chúng rơi, cuộn vòng theo vị trí camera và bỏ những vệt nằm dưới mái nhà.
// Màu đỉnh rgb: chỗ đứng ngẫu nhiên trong hộp; a: số thứ tự ngẫu nhiên. uv.x: mép trái phải, uv.y: đầu trên dưới.
Shader "Lucent/RainFall"
{
    Properties { _Opacity ("Do dam", Range(0, 1)) = 0.36 }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+20" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half _Opacity;
            CBUFFER_END

            float4 _LucentWind;
            float4 _LucentRainDrift; // quãng đường màn mưa đã rơi và trôi, cộng dồn từng khung hình

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float4 look : TEXCOORD0; // x: ngang, y: dọc, z: độ đậm, w: sương
                half3 light : TEXCOORD1;
            };

            Varyings Vert(float4 seed : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                const float3 box = float3(13.0, 7.5, 13.0);
                float rain = _LucentRain.x;
                float speed = lerp(5.5, 8.6, rain) * (0.88 + 0.24 * seed.a);
                float3 fall = float3(_LucentWind.x * 0.9, -speed, _LucentWind.y * 0.9);
                float3 p = seed.rgb * box + _LucentRainDrift.xyz * float3(1.0, 0.88 + 0.24 * seed.a, 1.0);
                float3 corner = _WorldSpaceCameraPos - box * float3(0.5, 0.42, 0.5);
                p = corner + frac((p - corner) / box) * box;

                float3 along = normalize(fall);
                float size = lerp(0.14, 0.34, rain) * (0.7 + 0.6 * seed.a);
                float3 toEye = _WorldSpaceCameraPos - p;
                float away = max(length(toEye), 0.01);
                // Giọt mảnh hơn một điểm ảnh thì vẽ rộng ra và nhạt đi, để không nhấp nháy.
                float width = 0.0020, drawn = max(width, away * 0.00095);
                float3 side = normalize(cross(along, toEye / away));

                half alpha = _Opacity * lerp(0.55, 1.0, rain) * width / drawn * 2.1;
                alpha *= saturate((away - 0.55) / 0.7) * saturate((6.4 - away) / 2.0);
                alpha *= step(seed.a, saturate(rain * 1.15)); // mưa bụi thì ít vệt hơn
                alpha *= 1.0 - Sheltered(p - along * 0.3);

                p += side * (uv.x - 0.5) * drawn * 2.0 - along * (uv.y - 0.5) * size;
                o.positionCS = alpha > 0.002 ? TransformWorldToHClip(p) : float4(0, 0, -2, 1);
                o.look = float4(uv, alpha, ComputeFogFactor(o.positionCS.z));
                o.light = SampleSH(float3(0, 1, 0)) * 1.05 + unity_FogColor.rgb * 0.35;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half x = 1.0 - abs(i.look.x * 2.0 - 1.0);
                half y = smoothstep(0.0, 0.25, i.look.y) * smoothstep(1.0, 0.55, i.look.y);
                return half4(i.light, i.look.z * x * y);
            }
            ENDHLSL
        }
    }
}
