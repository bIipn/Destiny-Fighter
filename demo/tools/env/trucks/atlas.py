"""Where things sit in the shared truck pictures: (left, top, right, bottom), 0 to 1, v running down."""

# truck_lamps: four headlight faces, the coloured lenses, and a warm bulb
LENS_ROUND, LENS_RECT, LENS_PROJECTOR, LENS_LED = (
    (0.005, 0.005, 0.370, 0.370),
    (0.380, 0.005, 0.745, 0.370),
    (0.005, 0.380, 0.370, 0.745),
    (0.380, 0.380, 0.745, 0.745),
)
LED_ROW = (0.380, 0.567, 0.745, 0.737)  # the row of cells in the lower half of LENS_LED
LIGHT_GUIDE = 0.560, 0.470  # an even glow, in its upper half
TAIL_RED, TAIL_AMBER = (0.755, 0.010, 0.995, 0.490), (0.755, 0.510, 0.995, 0.990)
BULB = 0.12, 0.88
LAMP_FULL = 3.0  # glowk of truck_lamps: a white pixel shines this much

# driver: the man in the lit cab is one of the crowd, and wears that one's pictures, made small and put side by side
DRIVER = "crowd01"
WEARS = {"body": (0, 0, 0.5, 1), "head": (0.5, 0, 0.875, 1), "cap": (0.875, 0, 1, 1)}

# truck_parts: everything else that is not paint or glass, in strips side by side. A strip repeats only downward.
PARTS = 2048, 1024
EDGE = 8  # pixels at both sides of a strip that show more of the same
STRIPS = {  # first pixel, how many
    "truck_chrome": (8, 256),
    "truck_grey": (280, 128),
    "truck_bed": (424, 512),
    "truck_interior": (952, 192),
    "truck_rubber": (1160, 512),
    "truck_trim": (1688, 256),
}
SWATCHES = "truck_felt", "truck_booster", "truck_flag"  # plain colours, one below the other in the last strip
SWATCH_STRIP, SWATCH_HIGH = (1960, 80), 128
