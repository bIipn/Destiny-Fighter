// The part of the lot the camera sees, from above: a wedge that starts just behind the camera.
out vec2 vUv; uniform vec2 uWedge[3];
void main() { vec2 p = uWedge[gl_VertexID]; vUv = p / 28.0 + 0.5; gl_Position = vec4(p / 14.0, 0.0, 1.0); }
