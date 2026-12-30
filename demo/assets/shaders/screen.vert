// One triangle that covers the screen.
out vec2 vUv; out vec3 vRay;
uniform vec3 uRayX, uRayY, uRayZ;       // camera right and up scaled to the edge of the view, and forward
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); vUv = p; vec2 n = p * 2.0 - 1.0; vRay = uRayX * n.x + uRayY * n.y + uRayZ; gl_Position = vec4(n, 0.0, 1.0); }
