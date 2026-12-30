"""Where things sit in the shared truck pictures: (left, top, right, bottom), 0 to 1, v running down."""

# truck_lens: the lit headlight faces
LENS_ROUND, LENS_RECT, LENS_PROJECTOR, LENS_LED = (
    (0.01, 0.01, 0.49, 0.49),
    (0.51, 0.01, 0.99, 0.49),
    (0.01, 0.51, 0.49, 0.99),
    (0.51, 0.51, 0.99, 0.99),
)
# truck_tail: coloured lenses, dark (truck_tail) or lit from inside (truck_marker)
TAIL_RED, TAIL_AMBER = (0.01, 0.02, 0.49, 0.98), (0.51, 0.02, 0.99, 0.98)
