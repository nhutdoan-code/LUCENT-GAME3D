// Nước bật lên ở đúng chỗ và đúng lúc giọt mưa tạo vòng sóng (dùng chung RainHit với mặt nước), tính hết trên card đồ họa.
// Trình tự thật của một giọt trên 3 mm: vành nước mỏng tóe ra (dưới 5 phần trăm giây), hố nước khép lại đẩy một cột nước nhỏ
// vọt lên một tới ba phân, đầu cột có khi đứt thành một giọt, rồi rơi xuống. Lâu lâu để lại một bong bóng trôi theo dòng.
// Lưới: position = ô (ngang, dọc) và lớp; normal.x = thứ mấy trong tám phần của một giọt.
Shader "Lucent/RainSplash"
{
    Properties
    {
        _Frame ("0 suoi trong san, 1 thung nuoc, 2 suoi rung", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+10" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"
            #include "LucentClearWater.hlsl"
            #include "LucentBrook.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Frame;
            CBUFFER_END

            float4 _LucentWay[32];  // z của suối theo quãng đường dọc dòng, 128 mốc gói bốn số một
            float4 _LucentRainAt;   // chỗ người chơi: dọc suối và ngang suối trong sân, rồi tới suối rừng
            float4 _LucentWayInfo;  // x: khoảng cách giữa hai mốc, y: quãng đường suối rừng đã trôi
            float4 _LucentPool;     // tâm thùng (xz), bán kính lòng thùng
            float4 _LucentPoolTop;  // x: độ cao mặt nước trong thùng

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 look : TEXCOORD1; // ngang, dọc, loại, độ rõ
                float3 side : TEXCOORD2;
                float4 along : TEXCOORD3; // w: sương
                float lift : TEXCOORD4;   // vành nước cao bằng mấy lần bán kính
            };

            float WayToZ(float way)
            {
                float at = clamp(way / _LucentWayInfo.x, 0.0, 126.0);
                int i = (int)at;
                return lerp(_LucentWay[i >> 2][i & 3], _LucentWay[(i + 1) >> 2][(i + 1) & 3], at - i);
            }

            // Từ tọa độ gắn với dòng nước ra chỗ thật trên mặt nước. w = 0 nếu chỗ đó không có nước.
            float4 OnSurface(float2 q)
            {
                if (_Frame < 0.5)
                {
                    // uv.x của mặt nước cộng thêm phần lệch của hàng ngang, nên phải dò ngược vài bước.
                    float way = q.x - _LucentBrook.w, s = q.y, z = WayToZ(way);
                    for (int n = 0; n < 3; n++)
                        z = lerp(z, WayToZ(way - s * (0.170 * cos(z * 0.50 + 1.1) + 0.117 * cos(z * 1.17) + 0.12 * max(z - 9.0, 0.0) - 0.21 * max(-z, 0.0))), 0.7);
                    float up = max(z - 9.0, 0.0), down = max(-z, 0.0);
                    float center = 4.12 + 0.34 * sin(z * 0.50 + 1.1) + 0.10 * sin(z * 1.17) + 0.060 * up * up + 0.105 * down * down;
                    float k = 0.170 * cos(z * 0.50 + 1.1) + 0.117 * cos(z * 1.17) + 0.12 * up - 0.21 * down;
                    float y = BrookSurface(z);
                    return float4(center + s * sqrt(1.0 + k * k), y, z, step(BrookHeight(s, z), y - 0.006) * step(-9.0, z) * step(z, 21.6));
                }
                if (_Frame < 1.5) return float4(q.x, _LucentPoolTop.x, q.y, step(distance(q, _LucentPool.xy), _LucentPool.z - 0.012));
                float z2 = q.x - _LucentWayInfo.y;
                float reach = 1.15 + 0.2 * sin(z2 * 0.7);
                return float4(38.6 + 1.5 * sin(z2 * 0.22) + 0.5 * sin(z2 * 0.55 + 1.0) + q.y, 0.36, z2, step(abs(q.y), reach - 0.1));
            }

            Varyings Vert(float4 positionOS : POSITION, float3 normalOS : NORMAL, float2 uv : TEXCOORD0)
            {
                Varyings o;
                o.lift = 0.0;
                int k = (int)(positionOS.z + 0.5), part = (int)(normalOS.x + 0.5);
                float cell = RainCell(k), age, size;
                float2 middle = _Frame < 0.5 ? _LucentRainAt.xy + float2(_LucentBrook.w, 0.0) : _Frame < 1.5 ? _LucentPool.xy : _LucentRainAt.zw + float2(_LucentWayInfo.y, 0.0);
                float2 id = floor(middle / cell + RainShift(k)) + positionOS.xy, at;
                bool hit = RainHit(id, k, RainChance(k), at, age, size);
                float h1 = RainHash(id + part * 7.0 + floor(_LucentRain.w / 0.62)), kind = 0.0, r = 0.0, tall = 0.0, clearness = 1.0;
                float3 offset = 0.0, along = float3(0, 1, 0);
                float luck = RainHash(id * 1.3 + floor(_LucentRain.w / RainPeriod(k) + RainHash(id + k * 17.0) * 8.0) * 3.7);

                if (part == 0) // vành nước
                {
                    float t = age / (0.040 + 0.020 * size);
                    if (t >= 1.0) hit = false;
                    kind = 2.0;
                    r = lerp(0.004, 0.009 + 0.006 * size, sqrt(saturate(t)));
                    // Miệng vành là một vòng tròn nằm ngang, nhìn chếch thì thành hình bầu dục; thành vành nối xuống mặt nước.
                    float lift = (0.004 + 0.007 * size) * 4.0 * t * (1.0 - t);
                    tall = r;
                    offset.y = lift;
                    clearness = 0.62 * (1.0 - t * t);
                    h1 = lift / r;
                }
                else if (part <= 2) // cột nước, rồi giọt đứt ra từ đầu cột
                {
                    float top = lerp(0.009, 0.036, size) * lerp(0.7, 1.15, luck), rise = 2.0 * sqrt(2.0 * top / 9.81);
                    float t = (age - 0.045) / rise;
                    if (part == 1)
                    {
                        if (t <= 0.0 || t >= 1.0) hit = false;
                        float now = top * 4.0 * saturate(t) * (1.0 - saturate(t));
                        kind = 1.0;
                        r = lerp(0.0011, 0.0019, size) * (1.25 - 0.4 * now / top);
                        tall = max(now * 0.5, r);
                        offset.y = now * 0.5;
                    }
                    else
                    {
                        float s = age - 0.045 - rise * 0.42, v = 0.16 + 0.22 * luck;
                        float y = top * 0.97 + v * s - 4.905 * s * s;
                        if (luck < 0.35 || s <= 0.0 || y <= 0.0) hit = false;
                        r = tall = lerp(0.0009, 0.0016, size);
                        offset.y = y;
                    }
                }
                else if (part <= 6) // hạt văng ra từ mép vành
                {
                    float s = age - 0.010, turn = h1 * 1.5 + (part - 3) * 1.571 + luck * 6.283;
                    float up = lerp(0.28, 0.62, RainHash(id + part * 3.0 + luck)) * (0.8 + 0.4 * size), away = up * lerp(0.35, 0.75, luck);
                    float y = up * s - 4.905 * s * s;
                    if (s <= 0.0 || y <= 0.0) hit = false;
                    offset = float3(sin(turn) * (0.006 + away * s), y + 0.002, cos(turn) * (0.006 + away * s));
                    along = normalize(float3(sin(turn) * away, up - 9.81 * s, cos(turn) * away));
                    r = lerp(0.00045, 0.00090, h1);
                    tall = r + 0.004 * length(float2(away, up - 9.81 * s));
                }
                else // bong bóng: chỉ mưa lớn mới có, nổi vài giây rồi vỡ
                {
                    float clock = _LucentRain.w / 3.4 + RainHash(id + 77.0) * 9.0, turn = floor(clock), t = (clock - turn) * 3.4;
                    float pick = RainHash(id + turn * 3.3 + 11.0), life = 0.5 + 2.4 * RainHash(id + turn * 1.9);
                    at = 0.15 + 0.7 * float2(RainHash(id + turn * 2.1 + 1.0), RainHash(id + turn * 2.7 + 2.0));
                    hit = pick < 0.16 * saturate(_LucentRain.x * 1.6 - 0.6) && t < life;
                    kind = 3.0;
                    r = tall = lerp(0.0018, 0.0052, RainHash(id + turn * 5.1)) * smoothstep(0.0, 0.08, t) * (1.0 + 0.25 * smoothstep(life - 0.05, life, t));
                    clearness = 1.0 - smoothstep(life - 0.05, life, t);
                }

                float4 place = OnSurface((id + at - RainShift(k)) * cell);
                float3 center = place.xyz + offset;
                float3 toEye = _WorldSpaceCameraPos - center;
                float far = max(length(toEye), 0.05);
                clearness *= saturate((7.5 - far) / 2.5);
                if (!hit || place.w < 0.5 || clearness <= 0.0)
                {
                    o.positionCS = float4(0, 0, -2, 1);
                    o.positionWS = o.side = 0.0;
                    o.look = o.along = 0.0;
                    return o;
                }
                float3 v = toEye / far, side = normalize(cross(along, v));
                if (kind > 2.5) along = normalize(cross(v, side)) * (dot(cross(v, side), float3(0, 1, 0)) < 0.0 ? -1.0 : 1.0);
                // Mảnh hơn một điểm ảnh thì vẽ rộng ra và nhạt đi, để không nhấp nháy.
                float drawn = max(r, far * 0.00085), q2 = uv.y * 2.0 - 1.0, q1 = uv.x * 2.0 - 1.0;
                float3 p = center + side * q1 * drawn + along * q2 * max(tall, drawn);
                o.positionWS = p;
                o.positionCS = TransformWorldToHClip(p);
                o.lift = kind > 1.5 && kind < 2.5 ? h1 : max(tall, drawn) / drawn; // cột nước: dài gấp mấy lần bề rộng
                o.look = float4(q1, q2 * max(tall, drawn) / drawn, kind, clearness * pow(r / drawn, 0.7));
                o.side = side;
                o.along = float4(along, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                half3 up = SampleSH(float3(0, 1, 0));
                half3 shine = lerp(up, unity_FogColor.rgb, 0.5);
                Light sun = GetMainLight();
                float x = i.look.x, kind = i.look.z;
                if (kind > 1.5 && kind < 2.5)
                {
                    // Bầu dục của miệng vành dẹt lại theo góc nhìn; phần thành phía gần mắt kéo xuống tới mặt nước.
                    float flat = max(v.y, 0.18), y = i.look.y / flat, d = length(float2(x, y));
                    float turn = atan2(y, x), jag = 0.05 * sin(turn * 9.0 + i.positionWS.x * 300.0) + 0.03 * sin(turn * 17.0);
                    float lip = exp(-pow((d - 0.74 - jag) / 0.10, 2.0));
                    float low = i.look.y + i.lift * sqrt(max(1.0 - v.y * v.y, 0.0));
                    float wall = 0.32 * step(abs(x), 0.72) * step(i.look.y, 0.0) * smoothstep(-0.70 * flat - 0.05, -0.55 * flat, low);
                    return half4(MixFog(shine * (0.9 + 0.3 * lip), i.along.w), saturate(lip * (0.65 + 0.35 * sin(turn * 5.0)) + wall) * i.look.w);
                }
                if (kind > 2.5)
                {
                    float d = x * x + i.look.y * i.look.y;
                    clip(1.0 - d);
                    float3 n = normalize(i.side * x + i.along.xyz * i.look.y + v * sqrt(max(1.0 - d, 0.0)));
                    clip(n.y + 0.12); // nửa dưới nằm trong nước
                    half rim = pow(saturate(1.0 - dot(n, v)), 1.6);
                    half window = smoothstep(0.90, 0.97, dot(n, normalize(v * 0.75 + float3(0, 1, 0) + i.side * 0.5)));
                    return half4(MixFog(shine * (0.8 + 0.5 * window) + sun.color * window * 0.3, i.along.w), saturate(0.06 + rim * 0.65 + window * 0.7) * i.look.w);
                }
                // Giọt và cột nước: thân trụ, hai đầu tròn.
                // Cột nước chân to, thon dần lên; hai đầu bo tròn như mọi giọt nước.
                if (kind > 0.5) x /= 1.0 - 0.30 * smoothstep(-i.lift, i.lift, i.look.y);
                float over = max(abs(i.look.y) - (i.lift - 1.0), 0.0);
                clip(1.0 - x * x - over * over);
                float3 m = normalize(i.side * x + v * sqrt(max(1.0 - x * x, 0.0)));
                half4 water = ThroughWater(v, m, sun);
                half soft = saturate((1.0 - abs(x)) / max(fwidth(x), 0.0001));
                return half4(MixFog(water.rgb * 1.25, i.along.w), saturate(water.a + 0.28) * soft * i.look.w);
            }
            ENDHLSL
        }
    }
}
