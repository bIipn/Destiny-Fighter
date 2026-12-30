// How much memory the game has asked for. The heap itself is in ps5_heap.c.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct HeapInfo { int arenas; uint64_t reserved, live, peak, failures; } HeapInfo;       // bytes
void ps5_heap_info(HeapInfo* out);
#ifdef __cplusplus
}
#endif
