// Dust in the air. HAZE_FAR: how far the table of lite_haze.frag goes, in metres. phase: how much of the light passing a speck goes on at this angle, most of it straight ahead
#define HAZE_FAR 30.0
float phase(float c) { float a = 1.3844 - 1.24 * c; return mix(0.34, 0.6156 / (a * sqrt(a)), 0.66) * 0.0796; }
