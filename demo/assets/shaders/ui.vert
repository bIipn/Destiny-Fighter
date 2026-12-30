// Flat things on top of the picture: text, panels, button icons.
layout(location=0) in vec2 aPos; layout(location=1) in vec2 aUv; layout(location=2) in vec4 aCol; layout(location=3) in vec4 aShape;
uniform vec4 uView; out vec2 vUv; out vec4 vCol; flat out vec4 vShape;
void main() { vUv = aUv; vCol = aCol; vShape = aShape; gl_Position = vec4(aPos * uView.xy + uView.zw, 0.0, 1.0); }
