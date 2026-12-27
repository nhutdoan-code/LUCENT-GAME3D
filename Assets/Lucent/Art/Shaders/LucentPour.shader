// Tia nước rơi tự do: từ máng xuống thùng, từ bông sen bình tưới xuống gốc cây.
// Mỗi điểm trên tia là phần nước đã rời miệng vòi "tuoi" giây, nên hình dáng suy thẳng ra từ vật lý:
//   chỗ đứng   = miệng + vận tốc * tuổi + g/2 * tuổi^2
//   bán kính   = r0 * căn(v0 / v): càng rơi càng nhanh nên càng thon
//   đứt giọt   sau khoảng 12 * căn(khối lượng riêng * r0^3 / sức căng mặt ngoài) giây, cách nhau 9 * r0 (Rayleigh)
// Lưới: NORMAL là hướng phun; màu đỉnh: đỏ cỡ tia so với tia chính, xanh lá số riêng; uv.x: mép, uv.y: tuổi 0..1.
Shader "Lucent/Pour"
{
    Properties
    {
        _Radius ("Ban kinh tia chinh o mieng (m)", Float) = 0.009
        _Speed ("Toc do o mieng (m/s)", Float) = 0.45
        _Last ("Thoi gian roi (giay)", Float) = 0.65
        _Beat ("Nhip dut giot, cong don", Float) = 0
        _Rate ("So giot moi giay", Float) = 5
        _Rough ("Do roi cua dong chay", Range(0, 1)) = 1
        _Since ("Da chay duoc (giay)", Float) = 100
        _Stopped ("Da ngung duoc (giay)", Float) = -1
        _Floor ("Do cao mat hung nuoc", Float) = -100
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+5" "RenderPipeline" = "UniversalPipeline" }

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
            #include "LucentClearWater.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Radius;
                float _Speed;
                float _Last;
                float _Beat;
                float _Rate;
                half _Rough;
                float _Since;
                float _Stopped;
                float _Floor;
            CBUFFER_END

            #define GRAVITY 9.81
            #define EXPOSURE 0.011 // mắt thấy giọt đang rơi nhòe thành vệt ngắn

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 strand : TEXCOORD1; // ngang -1..1, tuổi, cỡ tia, số riêng
                float4 shape : TEXCOORD2;  // nửa bề rộng dải, tốc độ hiện tại, độ mờ, sương
                float3 side : TEXCOORD3;
                float3 along : TEXCOORD4;
            };

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, float4 color : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                float age = uv.y * _Last, seed = color.g * 97.0;
                float left = _LucentRain.w - age; // lúc phần nước này rời miệng vòi
                float3 v0 = mul((float3x3)unity_ObjectToWorld, normalOS) * _Speed;
                // Dòng chảy ra khỏi máng không đều, nên hướng phun lắc nhẹ từng lúc.
                float3 shake = float3(SmoothNoise(left * 3.1, seed) + 0.5 * SmoothNoise(left * 8.3, seed + 1.0), 0.0,
                                      SmoothNoise(left * 2.7, seed + 2.0) + 0.5 * SmoothNoise(left * 9.1, seed + 3.0)) * _Speed * 0.12 * _Rough;
                shake += float3(SmoothNoise(left * 21.0, seed + 4.0), 0.0, SmoothNoise(left * 24.0, seed + 9.0)) * _Speed * 0.055 * _Rough;
                v0 += shake;
                float3 p = TransformObjectToWorld(positionOS.xyz) + v0 * age;
                p.y -= 0.5 * GRAVITY * age * age;
                float3 v = v0 - float3(0, GRAVITY * age, 0);
                float speed = length(v), start = max(length(v0), 0.05);

                float r0 = _Radius * color.r;
                float jet = r0 * sqrt(start / max(speed, start));
                float wide = max(jet * (1.0 + 1.2 * _Rough), min(1.89 * r0, 0.0042) * 1.25) * 1.15;
                float3 toEye = _WorldSpaceCameraPos - p;
                float away = max(length(toEye), 0.05);
                float drawn = max(wide, away * 0.0008); // mảnh hơn một điểm ảnh thì vẽ rộng ra và nhạt đi
                o.side = normalize(cross(v / speed, toEye / away));
                o.along = v / speed;
                p += o.side * (uv.x * 2.0 - 1.0) * drawn;
                o.positionWS = p;
                o.positionCS = TransformWorldToHClip(p);
                o.strand = float4((uv.x * 2.0 - 1.0) * drawn / wide, age, color.r, seed);
                o.shape = float4(wide, speed, wide / drawn, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float age = i.strand.y, size = max(i.strand.z, 0.02), seed = i.strand.w, speed = i.shape.y;
                clip(min(i.positionWS.y - _Floor, min(_Since - age, age - _Stopped)));

                float r0 = _Radius * size;
                float jet = r0 * sqrt(_Speed / max(speed, _Speed));
                float left = _LucentRain.w - age;

                // Thắt lại rồi đứt: bướu lớn dần theo hàm mũ.
                float breaks = 12.0 * sqrt(1000.0 * r0 * r0 * r0 / 0.0728);
                float grown = saturate(exp((age - breaks) / (breaks * 0.24)));
                float beat = (_Beat - _Rate * age) / size + seed;
                beat += 0.22 * sin(beat * 2.3);
                float cell = floor(beat), u = beat - cell - 0.5;
                float one = RainHash(float2(cell, seed));
                float gap = speed * size / max(_Rate, 0.01); // khoảng cách giữa hai giọt, giãn ra khi rơi nhanh
                float l = u * gap;

                float2 twist = float2(SmoothNoise(left * 17.0, seed + 5.0), SmoothNoise(left * 41.0, seed + 6.0));
                // Nước rời máng là một dải dẹt, tự xoắn qua lại như mắt xích rồi mới tròn lại.
                float links = 1.0 + _Rough * (0.75 * exp(-age / 0.20) * abs(cos(age * 15.0)) + 0.34 * twist.x + 0.26 * twist.y);
                float rope = jet * links * (1.0 + 0.85 * grown * cos(6.2832 * u));
                float drop = min(1.89 * r0, 0.0042) * (0.72 + 0.5 * one);
                float smear = speed * EXPOSURE * 0.5;
                float outside = max(abs(l) - smear, 0.0);
                float bead = sqrt(max(drop * drop - outside * outside, 0.0));
                float loose = smoothstep(0.45, 1.0, grown);
                float r = max(bead * loose, rope * (1.0 - loose));

                // Giọt đã rời nhau thì văng lệch khỏi đường giữa một chút.
                float shift = loose * (one - 0.5) * i.shape.x * 0.7;
                float x = i.strand.x * i.shape.x - shift;
                clip(r - abs(x) - 0.00002);
                float s = x / r;

                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                float3 side = normalize(i.side), along = normalize(i.along);
                float3 front = normalize(cross(side, along));
                front *= dot(front, v) < 0.0 ? -1.0 : 1.0;
                // Mặt nước lăn tăn theo dòng nên ánh sáng vỡ thành những vệt dọc.
                float wrinkle = _Rough * (1.0 - loose) * (0.42 * SmoothNoise(left * 29.0 + s * 1.7, seed + 7.0) + 0.30 * SmoothNoise(left * 67.0 - s * 2.6, seed + 8.0));
                float bulge = loose * clamp(l / max(drop + smear, 0.0001), -0.9, 0.9) + (1.0 - loose) * 0.35 * twist.y * _Rough;
                float3 n = normalize(side * clamp(s + wrinkle, -0.97, 0.97) + front * sqrt(max(1.0 - s * s, 0.02)) - along * bulge);
                half4 water = ThroughWater(v, n, GetMainLight());

                half edge = saturate((1.0 - abs(s)) * r / max(fwidth(x), 0.00001));
                half blur = lerp(1.0, saturate(drop * 2.2 / (drop * 2.0 + smear * 2.0) + 0.18), loose);
                return half4(MixFog(water.rgb, i.shape.w), water.a * edge * blur * i.shape.z);
            }
            ENDHLSL
        }
    }
}
