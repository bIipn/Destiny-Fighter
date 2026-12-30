// Depth only. Many lights share one big picture, so anything outside its own square is thrown away.
in vec3 vEdge; out vec4 o;
void main() { if (abs(vEdge.x) > vEdge.z || abs(vEdge.y) > vEdge.z) discard; o = vec4(1.0); }
