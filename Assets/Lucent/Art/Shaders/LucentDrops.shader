// Giọt nước văng và bong bóng nổi, vẽ hàng loạt. Mỗi vật gói trong ma trận của nó:
// cột 1: vận tốc (m/s); cột 2: bán kính (m), loại (0 giọt, 1 bong bóng), độ rõ; cột 4: chỗ đứng.
Shader "Lucent/Drops"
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
            #pragma multi_compile_instancing
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "LucentRain.hlsl"
            #include "LucentClearWater.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 look : TEXCOORD1; // ngang, dọc (tính theo bán kính), nửa độ nhòe, loại
                float4 more : TEXCOORD2; // cao so với mặt nước, độ rõ, sương
                float3 side : TEXCOORD3;
                float3 along : TEXCOORD4;
            };

            Varyings Vert(Attributes i)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(i);
                float4x4 m = GetObjectToWorldMatrix();
                float3 at = float3(m._m03, m._m13, m._m23), flying = float3(m._m00, m._m10, m._m20);
                float r = max(m._m01, 0.0001), kind = m._m11, clearness = m._m21;
                float3 toEye = _WorldSpaceCameraPos - at;
                float away = max(length(toEye), 0.05);
                float3 v = toEye / away;
                float speed = length(flying);
                float3 along = kind < 0.5 && speed > 0.05 ? flying / speed : float3(0, 1, 0);
                float3 side = cross(along, v);
                side = length(side) < 0.05 ? float3(1, 0, 0) : normalize(side);
                along = kind < 0.5 ? along : normalize(cross(v, side)) * (dot(cross(v, side), float3(0, 1, 0)) < 0.0 ? -1.0 : 1.0);
                float drawn = max(r, away * 0.0009);
                float smear = kind < 0.5 ? speed * 0.0055 : 0.0;
                float2 q = i.uv * 2.0 - 1.0;
                float3 p = at + side * q.x * drawn * 1.05 + along * q.y * (drawn * 1.05 + smear);
                o.positionWS = p;
                o.positionCS = TransformWorldToHClip(p);
                o.look = float4(q.x * 1.05, q.y * (1.05 + smear / drawn), smear / drawn, kind);
                float thin = r / drawn;
                o.more = float4(p.y - at.y, clearness * thin * (kind < 0.5 ? saturate(2.4 * drawn / (2.0 * drawn + 2.0 * smear) + 0.15) : 1.0), ComputeFogFactor(o.positionCS.z), 0.0);
                o.side = side;
                o.along = along;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float y = sign(i.look.y) * max(abs(i.look.y) - i.look.z, 0.0);
                float d = i.look.x * i.look.x + y * y;
                clip(1.0 - d);
                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                float3 n = normalize(i.side * i.look.x + i.along * y + v * sqrt(max(1.0 - d, 0.0)));
                Light sun = GetMainLight();
                half edge = saturate((1.0 - sqrt(d)) / max(fwidth(i.look.x), 0.0001));
                if (i.look.w < 0.5)
                {
                    half4 water = ThroughWater(v, n, sun);
                    return half4(MixFog(water.rgb, i.more.z), water.a * edge * i.more.y);
                }

                // Bong bóng: nửa quả cầu màng mỏng nổi trên mặt nước. Giữa trong suốt, viền sáng, có đốm trời phản chiếu.
                clip(i.more.x);
                half rim = pow(saturate(1.0 - dot(n, v)), 1.6);
                half3 up = SampleSH(float3(0, 1, 0));
                half3 shine = lerp(up, unity_FogColor.rgb, 0.5);
                half window = smoothstep(0.90, 0.97, dot(n, normalize(v * 0.75 + float3(0, 1, 0) + i.side * 0.5)));
                half inner = smoothstep(0.93, 0.985, dot(n, normalize(v * 0.9 - i.side * 0.55 + float3(0, 0.25, 0))));
                half foot = 1.0 - smoothstep(0.0, 0.0012, i.more.x); // vệt sáng nơi màng chạm nước
                half alpha = saturate(0.05 + rim * 0.62 + window * 0.70 + inner * 0.30 + foot * 0.35);
                half3 color = shine * (0.75 + 0.45 * window) + sun.color * window * 0.3;
                return half4(MixFog(color, i.more.z), alpha * edge * i.more.y);
            }
            ENDHLSL
        }
    }
}
