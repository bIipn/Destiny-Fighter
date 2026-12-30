// All of the program's ordinary memory (malloc, new) comes from here: from large pieces we ask the console for, each run by
// the console's own allocator. Based on native-app/app_heap.c of PS5 OpenGL (Copyright (C) 2026 BlackBearReloaded,
// GPL-3.0-or-later), which has one piece of a fixed size. This version adds more pieces when that is full.
// The linker sends every malloc, calloc, realloc, free, posix_memalign and malloc_usable_size here (see build.sh).
// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_heap.h"
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stddef.h>
#include <sys/mman.h>

void* __real_malloc(size_t size);
void* __real_calloc(size_t count, size_t size);
void* __real_realloc(void* p, size_t size);
void __real_free(void* p);
int __real_posix_memalign(void** p, size_t align, size_t size);
size_t __real_malloc_usable_size(const void* p);

void* sceLibcMspaceCreate(const char* name, void* base, size_t size, unsigned flags);
void* sceLibcMspaceMalloc(void* space, size_t size);
void* sceLibcMspaceCalloc(void* space, size_t count, size_t size);
void* sceLibcMspaceRealloc(void* space, void* p, size_t size);
void sceLibcMspaceFree(void* space, void* p);
int sceLibcMspacePosixMemalign(void* space, void** p, size_t align, size_t size);
size_t sceLibcMspaceMallocUsableSize(const void* p);

int64_t sceKernelGetDirectMemorySize(void);
int32_t sceKernelAllocateDirectMemory(int64_t from, int64_t to, size_t size, size_t align, int type, int64_t* physical);
int32_t sceKernelMapDirectMemory(void** address, size_t size, int protection, int flags, int64_t physical, size_t align);
int32_t sceKernelReleaseDirectMemory(int64_t physical, size_t size);

#define MB (1024u * 1024u)
enum { MAX_ARENAS = 32, FIRST = 512, SMALL = 128, NEXT = 64 };             // sizes in MB. The game needs about 200 while it loads

typedef struct { uintptr_t base; size_t size; void* space; } Arena;
static Arena arenas[MAX_ARENAS];
static atomic_int arena_count, started, favourite;                         // started: 0 not yet, 1 being set up, 2 ready, -1 not possible
static pthread_mutex_t grow_lock = PTHREAD_MUTEX_INITIALIZER;
static atomic_size_t live, peak, reserved, failures;

static void* pages(size_t size) {
  // The same memory the graphics use, of the kind the processor caches: there are gigabytes of it, and PS5 OpenGL's own test program takes its heap from there.
  int64_t physical = 0; void* p = NULL; const size_t align = 2 * MB;
  if (sceKernelAllocateDirectMemory(0, sceKernelGetDirectMemorySize(), size, align, 12, &physical) == 0) {
    if (sceKernelMapDirectMemory(&p, size, PROT_READ | PROT_WRITE, 0, physical, align) == 0 && p) return p;
    sceKernelReleaseDirectMemory(physical, size);
  }
  p = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0); return p == MAP_FAILED ? NULL : p;      // the ordinary kind: a few hundred MB in all
}
uint64_t ps5_memory_left(uint64_t most) {
  // There is a function that tells, but nobody has tried it in an app like this one. So: take it in large pieces, count, and give it all back.
  enum { PIECES = 64 }; int64_t at[PIECES]; int n = 0; const size_t piece = 256 * MB, align = 2 * MB;
  while (n < PIECES && n * (uint64_t)piece < most && sceKernelAllocateDirectMemory(0, sceKernelGetDirectMemorySize(), piece, align, 12, &at[n]) == 0) n++;
  const uint64_t left = n * (uint64_t)piece; while (n) sceKernelReleaseDirectMemory(at[--n], piece);
  return left;
}
static int add_arena(size_t size) {                                        // returns its number, or -1. The caller holds grow_lock or is the only one here
  int n = atomic_load_explicit(&arena_count, memory_order_relaxed); if (n >= MAX_ARENAS) return -1;
  void* base = pages(size); if (!base) return -1;
  void* space = sceLibcMspaceCreate("Headlights", base, size, 0); if (!space) return -1;
  arenas[n].base = (uintptr_t)base; arenas[n].size = size; arenas[n].space = space;
  atomic_fetch_add_explicit(&reserved, size, memory_order_relaxed); atomic_store_explicit(&arena_count, n + 1, memory_order_release); return n;
}
static int ready(void) {
  int s = atomic_load_explicit(&started, memory_order_acquire); if (s == 2) return 1; if (s != 0) return 0;
  int zero = 0; if (!atomic_compare_exchange_strong(&started, &zero, 1)) return zero == 2;
  int n = add_arena((size_t)FIRST * MB); if (n < 0) n = add_arena((size_t)SMALL * MB); if (n < 0) n = add_arena((size_t)NEXT * MB);
  atomic_store_explicit(&started, n < 0 ? -1 : 2, memory_order_release); return n >= 0;
}
static Arena* owner(const void* p) {
  int n = atomic_load_explicit(&arena_count, memory_order_acquire); uintptr_t v = (uintptr_t)p;
  for (int i = 0; i < n; i++) if (v - arenas[i].base < arenas[i].size) return &arenas[i];
  return NULL;                                                             // not ours: handed out by the console's libraries, or before we were ready
}
static void count(size_t before, size_t after) {
  size_t now = atomic_fetch_add_explicit(&live, after - before, memory_order_relaxed) + after - before, top = atomic_load_explicit(&peak, memory_order_relaxed);
  while (now > top && now < ((size_t)1 << 40) && !atomic_compare_exchange_weak_explicit(&peak, &top, now, memory_order_relaxed, memory_order_relaxed)) {}
}
static void* from(int i, size_t align, size_t size) {
  void* p = NULL; if (align <= 16) return sceLibcMspaceMalloc(arenas[i].space, size);
  return sceLibcMspacePosixMemalign(arenas[i].space, &p, align, size) == 0 ? p : NULL;
}
static void* find(size_t align, size_t size) {
  int f = atomic_load_explicit(&favourite, memory_order_relaxed); void* p = from(f, align, size); if (p) return p;
  for (int i = atomic_load_explicit(&arena_count, memory_order_acquire) - 1; i >= 0; i--) if (i != f && (p = from(i, align, size))) { atomic_store_explicit(&favourite, i, memory_order_relaxed); return p; }
  size_t want = (size_t)NEXT * MB; if (size + align > want - 2 * MB) want = (size + align + 4 * MB) & ~((size_t)2 * MB - 1);      // a very large block gets a piece of its own
  pthread_mutex_lock(&grow_lock); int n = add_arena(want); pthread_mutex_unlock(&grow_lock); if (n < 0) return NULL;
  atomic_store_explicit(&favourite, n, memory_order_relaxed); return from(n, align, size);
}
static void* take(size_t align, size_t size) {
  void* p = find(align, size); if (p) count(0, sceLibcMspaceMallocUsableSize(p)); else if (size) { atomic_fetch_add_explicit(&failures, 1, memory_order_relaxed); errno = ENOMEM; }
  return p;
}

void* __wrap_malloc(size_t size) { return ready() ? take(16, size) : __real_malloc(size); }
void* __wrap_calloc(size_t n, size_t size) {
  if (!ready()) return __real_calloc(n, size);
  size_t all; if (__builtin_mul_overflow(n, size, &all)) { errno = ENOMEM; return NULL; }
  void* p = take(16, all); if (p) __builtin_memset(p, 0, all); return p;
}
void __wrap_free(void* p) {
  if (!p) return;
  Arena* a = owner(p); if (!a) { __real_free(p); return; }
  count(sceLibcMspaceMallocUsableSize(p), 0); sceLibcMspaceFree(a->space, p);
}
void* __wrap_realloc(void* p, size_t size) {
  if (!p) return __wrap_malloc(size);
  Arena* a = owner(p); if (!a) return __real_realloc(p, size);
  size_t before = sceLibcMspaceMallocUsableSize(p);
  if (!size) { __wrap_free(p); return NULL; }
  void* q = sceLibcMspaceRealloc(a->space, p, size); if (q) { count(before, sceLibcMspaceMallocUsableSize(q)); return q; }
  q = take(16, size); if (!q) return NULL;                                 // that piece is full: move to another
  __builtin_memcpy(q, p, before < size ? before : size); __wrap_free(p); return q;
}
int __wrap_posix_memalign(void** out, size_t align, size_t size) {
  if (!ready()) return __real_posix_memalign(out, align, size);
  void* p = take(align, size); if (!p) return ENOMEM; *out = p; return 0;
}
size_t __wrap_malloc_usable_size(const void* p) { return owner(p) ? sceLibcMspaceMallocUsableSize(p) : __real_malloc_usable_size(p); }

void ps5_heap_info(HeapInfo* out) {
  out->arenas = atomic_load(&arena_count); out->reserved = atomic_load(&reserved); out->live = atomic_load(&live); out->peak = atomic_load(&peak); out->failures = atomic_load(&failures);
}

// The graphics library calls these when it wants memory use written down. We log our own.
void ps5_opengl_heap_stats_print(unsigned round) { (void)round; }
void ps5_opengl_heap_snapshot(const char* phase, unsigned round) { (void)phase; (void)round; }
void ps5_opengl_gpu_snapshot(const char* phase, unsigned round) { (void)phase; (void)round; }
