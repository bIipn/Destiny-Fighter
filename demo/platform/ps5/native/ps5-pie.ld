/* What this program needs on top of the boilerplate's own linker script, which build.sh puts next to this one as base.ld. */
INCLUDE base.ld
PROVIDE(__eh_frame_start = ADDR(.eh_frame));
PROVIDE(__eh_frame_end = ADDR(.eh_frame) + SIZEOF(.eh_frame));
PROVIDE(__eh_frame_hdr_start = ADDR(.eh_frame_hdr));
PROVIDE(__eh_frame_hdr_end = ADDR(.eh_frame_hdr) + SIZEOF(.eh_frame_hdr));
/* For the crash report: where our code begins and ends. */
PROVIDE(ps5_code_start = ADDR(.text));
PROVIDE(ps5_code_end = ADDR(.text) + SIZEOF(.text));
