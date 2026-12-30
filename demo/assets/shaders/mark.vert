// Marks on the ground: blood, scuffs, body prints.
layout(location=0) in vec2 aCorner; uniform vec4 uAt; uniform float uTurn; out vec2 vC;                    // centre x, z, half width, half length
void main() { vC = aCorner; vec2 c = aCorner * uAt.zw; c = vec2(c.x * cos(uTurn) + c.y * sin(uTurn), -c.x * sin(uTurn) + c.y * cos(uTurn)); vec2 g = (uAt.xy + c) / 10.0 + 0.5; gl_Position = vec4(g * 2.0 - 1.0, 0.0, 1.0); }
