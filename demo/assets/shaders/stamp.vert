// Paint a hit onto a person's wound map: the body is laid flat in texture space, and distance is measured on the real body.
layout(location=0) in vec3 aPos; layout(location=3) in vec2 aUv; uniform vec4 uCell; out vec3 vP;       // uCell: scale and offset inside the shared map
void main() { vP = aPos; vec2 u = clamp(aUv, vec2(0.0), vec2(1.0)) * uCell.xy + uCell.zw; gl_Position = vec4(u * 2.0 - 1.0, 0.0, 1.0); }
