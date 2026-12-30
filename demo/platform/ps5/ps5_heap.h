// How much memory the game has asked for. The heap itself is in ps5_heap.c.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct HeapInfo { int arenas; uint64_t reserved, live, peak, failures; } HeapInfo;       // bytes
void ps5_heap_info(HeapInfo* out);
uint64_t ps5_memory_left(uint64_t most);                                                       // how much the console would still give us for pictures; looks no further than `most`
#ifdef __cplusplus
}
#endif
