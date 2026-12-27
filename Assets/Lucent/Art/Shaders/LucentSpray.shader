// Giọt nước bắn lên khi dòng suối vỗ vào đá. Mỗi miếng vuông là một giọt, bay theo đường ném xiên, tính hết trên card đồ họa.
// Lưới từ pillows() trong build_flow.py: chỗ bắn (và độ lệch sang lúc nước lớn trong pháp tuyến),
// màu: đỏ số ngẫu nhiên, lục hướng ra ngoài mặt đá, xanh dương và alpha là sức nước ở hai mực nước.
Shader "Lucent/Spray"
{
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
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"
            #include "LucentClearWater.hlsl"
            #include "LucentBrook.hlsl"

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 look : TEXCOORD1; // ngang, dọc, dài gấp mấy lần rộng, độ rõ
                float3 side : TEXCOORD2;
                float4 along : TEXCOORD3; // w: sương
            };

            Varyings Vert(float4 positionOS : POSITION, float3 shift : NORMAL, half4 color : COLOR, float2 uv : TEXCOORD0)
            {
                Varyings o;
                o.positionCS = float4(0, 0, -2, 1);
                o.positionWS = o.side = 0.0;
                o.look = o.along = 0.0;
                float high = saturate((_LucentBrook.y - 0.085) / 0.05);
                float3 from = TransformObjectToWorld(positionOS.xyz) + shift * high;
                float u = lerp(color.b, color.a, high) * 2.5 * _LucentFlow.x, seed = color.r;
                float rock = floor(uv.x * 0.5 + 0.01);
                uv.x -= rock * 2.0;
                // Hai phần ba số giọt tóe cùng một lúc theo từng cú vỗ của hòn đá đó, số còn lại lẻ tẻ.
                bool together = RainHash(float2(seed * 71.0, 8.0)) < 0.66;
                float period = together ? 0.85 + 0.5 * RainHash(float2(rock, 3.0)) : 0.45 + 0.75 * RainHash(float2(seed * 91.0, 3.0));
                float clock = _LucentFlow.y / period + (together ? RainHash(float2(rock, 5.0)) * 9.0 - 0.09 * seed : seed * 13.0), turn = floor(clock);
                float t = (clock - turn) * period;
                float slap = together ? RainHash(float2(turn * 1.3, rock)) : 0.6; // cú mạnh cú nhẹ
                float4 luck = float4(RainHash(float2(turn, seed * 57.0)), RainHash(float2(turn * 1.7, seed * 83.0 + 5.0)), RainHash(float2(turn * 2.3, seed * 41.0 + 9.0)), RainHash(float2(turn * 3.1, seed * 29.0 + 2.0)));
                // Nước chậm thì chỉ lâu lâu tóe một giọt, nước xiết thì bắn liên tục.
                if (luck.x > smoothstep(0.24, 0.60, u) * (0.25 + 0.75 * slap) || u < 0.24) return o;

                float turnOut = (color.g - 0.5) * 6.28319 + (luck.y - 0.5) * 1.3;
                float2 outward = float2(cos(turnOut), sin(turnOut));
                float bend = BrookBend(from.z);
                float2 down = -float2(bend, 1.0) / sqrt(1.0 + bend * bend);
                // Phần lớn bắn thấp, lâu lâu một giọt vọt cao.
                float up = u * lerp(1.0, 2.8, luck.z * luck.z) * (0.75 + 0.45 * slap), away = u * lerp(0.15, 0.65, luck.w);
                float3 v0 = float3(outward.x * away + down.x * u * 0.45, up, outward.y * away + down.y * u * 0.45);
                float start = BrookRunUp(u) * 0.8;
                float3 at = from + v0 * t + float3(outward.x * 0.006, start - 4.905 * t * t, outward.y * 0.006);
                if (at.y < from.y - 0.002) return o;

                float3 flying = v0 - float3(0, 9.81 * t, 0), toEye = _WorldSpaceCameraPos - at;
                float far = max(length(toEye), 0.05), speed = length(flying);
                float3 v = toEye / far, along = flying / max(speed, 0.01), side = cross(along, v);
                side = length(side) < 0.05 ? float3(1, 0, 0) : normalize(side);
                float r = lerp(0.0009, 0.0034, luck.y * luck.y), drawn = max(r, far * 0.0011), tall = drawn + speed * 0.005;
                float2 q = uv * 2.0 - 1.0;
                o.positionWS = at + side * q.x * drawn + along * q.y * tall;
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.look = float4(q.x, q.y * tall / drawn, tall / drawn, pow(r / drawn, 0.7) * saturate((7.0 - far) / 2.0));
                o.side = side;
                o.along = float4(along, ComputeFogFactor(o.positionCS.z));
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float x = i.look.x, over = max(abs(i.look.y) - (i.look.z - 1.0), 0.0), d = x * x + over * over;
                clip(1.0 - d);
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                float3 n = normalize(i.side * x + i.along.xyz * over * sign(i.look.y) + v * sqrt(max(1.0 - d, 0.0)));
                half4 water = ThroughWater(v, n, GetMainLight());
                half soft = saturate((1.0 - sqrt(d)) / max(fwidth(x), 0.0001));
                // Giọt bắn có lẫn bọt khí nên trắng hơn giọt mưa.
                half3 white = lerp(SampleSH(float3(0, 1, 0)), unity_FogColor.rgb, 0.4) * 1.25;
                return half4(MixFog(lerp(water.rgb * 1.2, white, 0.45), i.along.w), saturate(water.a + 0.50) * soft * i.look.w);
            }
            ENDHLSL
        }
    }
}
