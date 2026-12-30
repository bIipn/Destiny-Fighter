// Runs the finished PS5 program on a Linux PC: the very same machine code that goes on the console, with the real OpenGL driver and the
// real shader compiler inside it. Only the console's own libraries are replaced, by the functions below. The graphics chip is not
// imitated: command lists are read, counted and reported as done, so there is no picture. What it shows instead: whether every shader
// compiles, whether the driver accepts everything the game asks for, how long things take, and how much memory they need.
//
//   real_driver <headlights-symbols.elf> <folder with the app's files> <folder for the log and notes>        (test/real.sh builds and runs it)
//
// Steered by environment variables:
//   REAL_SECONDS  stop after so many
//   REAL_RAM      gigabytes of memory for pictures, 12 (a PS5 gives a game about that much)
//   REAL_BUTTONS  "0-3:L1+R1,8:CROSS"  what the person presses, and when
//   REAL_MASH     from this second on, somebody hits all the buttons
//   REAL_HZ       pictures a second of the pretend TV, 60
//   REAL_SAMPLE   1: note where the processor time goes, in samples.txt
// frames.csv in the results has one line for every picture: time, draws, corners, memory.
// SPDX-License-Identifier: GPL-3.0-or-later
#define _GNU_SOURCE
#include <ctype.h>
#include <elf.h>
#include <errno.h>
#include <execinfo.h>
#include <fcntl.h>
#include <linux/futex.h>
#include <malloc.h>
#include <math.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>
#include <wchar.h>

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int8_t i8; typedef int16_t i16; typedef int32_t i32; typedef int64_t i64; struct submit { u32* words; u32 count; u8 flag; };
#define SAY(...) fprintf(stderr, __VA_ARGS__)
static const char *gApp, *gOut; static u8* gBase; static size_t gSpan;
static double now(void) { static struct timespec z; struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); if (!z.tv_sec) z = t; return (double)(t.tv_sec - z.tv_sec) + (double)(t.tv_nsec - z.tv_nsec) * 1e-9; }
static double number(const char* name, double none) { const char* s = getenv(name); return s ? atof(s) : none; }
static void finish(int code);

// ------------------------------------------------------------------------------------------------ files
static const char* place(const char* p, char out[1024]) {
  static const struct { const char* from; int app; const char* to; } map[] = {{"/app0", 1, ""}, {"/download0", 0, "/download0"}, {"/data", 0, "/data"}, {"/mnt", 0, "/mnt"}, {"/user", 0, "/user"}};
  if (!p) return p;
  for (size_t i = 0; i < sizeof map / sizeof *map; i++) { size_t n = strlen(map[i].from); if (!strncmp(p, map[i].from, n) && (p[n] == '/' || !p[n])) { snprintf(out, 1024, "%s%s%s", map[i].app ? gApp : gOut, map[i].to, p + n); return out; } }
  return p;
}
static int x_open(const char* p, int f, int mode) {
  char b[1024]; int g = f & 3; if (f & 0x200) g |= O_CREAT; if (f & 0x400) g |= O_TRUNC; if (f & 0x800) g |= O_EXCL; if (f & 8) g |= O_APPEND; if (f & 4) g |= O_NONBLOCK; if (f & 0x100000) g |= O_CLOEXEC; if (f & 0x20000) g |= O_DIRECTORY;
  return open(place(p, b), g, mode);
}
static FILE* x_fopen(const char* p, const char* m) { char b[1024]; return fopen(place(p, b), m); }
static int x_access(const char* p, int m) { char b[1024]; return access(place(p, b), m); }
static int x_mkdir(const char* p, u16 m) { char b[1024]; return mkdir(place(p, b), m); }
static int x_unlink(const char* p) { char b[1024]; return unlink(place(p, b)); }
static int x_rename(const char* p, const char* q) { char b[1024], c[1024]; return rename(place(p, b), place(q, c)); }
static int x_mkstemp(char* t) { char b[1024]; const char* r = place(t, b); if (r == t) return mkstemp(t); int fd = mkstemp(b); memcpy(t + strlen(t) - 6, b + strlen(b) - 6, 6); return fd; }
struct x_stat { u32 dev, ino; u16 mode, nlink; u32 uid, gid, rdev; struct timespec a, m, c; i64 size, blocks; u32 blksize, flags, gen; i32 spare; struct timespec birth; };
_Static_assert(sizeof(struct x_stat) == 120 && offsetof(struct x_stat, size) == 72, "file facts");
static int facts(int rc, const struct stat* s, struct x_stat* o) { if (rc) return rc; memset(o, 0, sizeof *o); o->dev = (u32)s->st_dev; o->ino = (u32)s->st_ino; o->mode = (u16)s->st_mode; o->nlink = (u16)s->st_nlink; o->a = s->st_atim; o->m = s->st_mtim; o->c = o->birth = s->st_ctim; o->size = s->st_size; o->blocks = s->st_blocks; o->blksize = 16384; return 0; }
static int x_stat(const char* p, struct x_stat* o) { char b[1024]; struct stat s; int rc = stat(place(p, b), &s); return facts(rc, &s, o); }
static int x_fstat(int fd, struct x_stat* o) { struct stat s; int rc = fstat(fd, &s); return facts(rc, &s, o); }
static int x_fcntl(int fd, int c, i64 v) { switch (c) { case 17: return fcntl(fd, F_DUPFD_CLOEXEC, v); case 0: case 1: case 2: case 3: return fcntl(fd, c, v); case 4: return 0; default: return 0; } }
static int x___srget(FILE* f) { return fgetc(f); }
static int threaded = 1; static FILE *std_in, *std_out, *std_err;

// ------------------------------------------------------------------------------------------------ system
static int* x___error(void) { return __errno_location(); }
static int x___isfinite(double v) { return isfinite(v) != 0; } static int x___isfinitef(float v) { return isfinite(v) != 0; } static int x___isinff(float v) { return isinf(v) != 0; }
static int x___isnormal(double v) { return isnormal(v) != 0; } static int x___isnormalf(float v) { return isnormal(v) != 0; }
static int nothing(void) { return 0; }
static clockid_t clockOf(int c) { if (c < 0) return c; switch (c) { case 0: case 9: case 10: return CLOCK_REALTIME; case 14: return CLOCK_THREAD_CPUTIME_ID; case 1: case 2: case 15: return CLOCK_PROCESS_CPUTIME_ID; default: return CLOCK_MONOTONIC; } }
static int x_clock_gettime(int c, struct timespec* t) { return clock_gettime(clockOf(c), t); }
static int x_strerror_r(int e, char* b, size_t n) { snprintf(b, n, "error %d", e); return 0; }
static const char* x_getprogname(void) { return "eboot.bin"; }
static void x_syslog(int p, const char* f, ...) { (void)p; va_list v; va_start(v, f); vfprintf(stderr, f, v); va_end(v); SAY("\n"); }
static int x_system(const char* c) { SAY("[pc] system(%s) refused\n", c ? c : ""); return -1; }
static long x_sysconf(int n) { switch (n) { case 47: return 16384; case 57: case 58: return 13; case 121: return (long)(13ull << 30) / 16384; case 5: return 1024; case 93: return 65536; default: SAY("[pc] sysconf(%d) unknown\n", n); return -1; } }
static int x_sysctl(const int* name, u32 n, void* old, size_t* len, const void* new, size_t newlen) {
  (void)new; (void)newlen; if (n >= 2 && name[0] == 6 && old && len) { if (name[1] == 3 && *len >= 4) { *(int*)old = 13; return 0; } if (name[1] == 5 && *len >= 8) { *(u64*)old = 13ull << 30; return 0; } if (name[1] == 7 && *len >= 4) { *(int*)old = 16384; return 0; } }
  SAY("[pc] sysctl(%d, %d) refused\n", n ? name[0] : -1, n > 1 ? name[1] : -1); errno = ENOENT; return -1;
}
static int x_sysctlbyname(const char* s, void* old, size_t* len, const void* new, size_t newlen) { (void)new; (void)newlen; (void)old; (void)len; SAY("[pc] sysctl %s refused\n", s); errno = ENOENT; return -1; }
static int x_sigaction(int s, const void* a, void* old) { (void)s; (void)a; if (old) memset(old, 0, 32); return 0; }
static void* x_signal(int s, void* f) { (void)s; (void)f; return NULL; }
static int x_sigemptyset(u32* s) { memset(s, 0, 16); return 0; } static int x_sigfillset(u32* s) { memset(s, 255, 16); return 0; } static int x_sigdelset(u32* s, int n) { s[(n - 1) / 32] &= ~(1u << ((n - 1) % 32)); return 0; }
int x_setjmp(void* b); void x_longjmp(void* b, int v) __attribute__((noreturn));
__asm__(".text\n.globl x_setjmp\nx_setjmp:\n mov %rbx,(%rdi)\n mov %rbp,8(%rdi)\n mov %r12,16(%rdi)\n mov %r13,24(%rdi)\n mov %r14,32(%rdi)\n mov %r15,40(%rdi)\n lea 8(%rsp),%rdx\n mov %rdx,48(%rdi)\n mov (%rsp),%rdx\n mov %rdx,56(%rdi)\n xor %eax,%eax\n ret\n"
        ".globl x_longjmp\nx_longjmp:\n mov %esi,%eax\n test %eax,%eax\n jnz 1f\n inc %eax\n1: mov (%rdi),%rbx\n mov 8(%rdi),%rbp\n mov 16(%rdi),%r12\n mov 24(%rdi),%r13\n mov 32(%rdi),%r14\n mov 40(%rdi),%r15\n mov 48(%rdi),%rsp\n jmp *56(%rdi)\n");
struct umtx_time { struct timespec t; u32 flags, clock; };
static int x__umtx_op(void* a, int op, u64 v, void* size, void* more) {
  const struct timespec* t = NULL; int absolute = 0; if (more) { t = more; if ((uintptr_t)size >= sizeof(struct umtx_time)) absolute = ((struct umtx_time*)more)->flags & 1; }
  long rc;
  switch (op) {
    case 11: case 15: rc = syscall(SYS_futex, a, absolute ? FUTEX_WAIT_BITSET : FUTEX_WAIT, (u32)v, t, NULL, FUTEX_BITSET_MATCH_ANY); if (rc && errno == EAGAIN) return 0; if (rc && errno == ETIMEDOUT) errno = 60; return rc ? -1 : 0;
    case 3: case 16: syscall(SYS_futex, a, FUTEX_WAKE, (int)(v > INT32_MAX ? INT32_MAX : v), NULL, NULL, 0); return 0;
    default: SAY("[pc] _umtx_op %d is unknown\n", op); errno = EINVAL; return -1;
  }
}

// ------------------------------------------------------------------------------------------------ threads: the console's locks are pointers
#define OBJECT(kind, make) static kind* kind##_of(void** p) { void* have = __atomic_load_n(p, __ATOMIC_ACQUIRE); if ((uintptr_t)have > 1) return have; kind* n = malloc(sizeof *n); make; if (__atomic_compare_exchange_n(p, &have, n, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return n; free(n); return have; }
OBJECT(pthread_mutex_t, pthread_mutex_init(n, NULL)) OBJECT(pthread_cond_t, pthread_cond_init(n, NULL)) OBJECT(pthread_rwlock_t, pthread_rwlock_init(n, NULL))
static int late(int rc) { return rc == ETIMEDOUT ? 60 : rc == EAGAIN ? 35 : rc == EDEADLK ? 11 : rc; }
static int x_pthread_mutexattr_init(void** a) { *a = calloc(1, 8); return 0; } static int x_pthread_mutexattr_destroy(void** a) { free(*a); *a = NULL; return 0; } static int x_pthread_mutexattr_settype(void** a, int t) { *(int*)*a = t; return 0; }
static int x_pthread_mutex_init(void** m, void** a) { pthread_mutexattr_t b; pthread_mutexattr_init(&b); if (a && *a) { int t = *(int*)*a; pthread_mutexattr_settype(&b, t == 2 ? PTHREAD_MUTEX_RECURSIVE : t == 1 ? PTHREAD_MUTEX_ERRORCHECK : PTHREAD_MUTEX_NORMAL); } pthread_mutex_t* n = malloc(sizeof *n); pthread_mutex_init(n, &b); *m = n; return 0; }
static int x_pthread_mutex_destroy(void** m) { if ((uintptr_t)*m > 1) { pthread_mutex_destroy(*m); free(*m); } *m = NULL; return 0; }
static int x_pthread_mutex_lock(void** m) { return late(pthread_mutex_lock(pthread_mutex_t_of(m))); } static int x_pthread_mutex_trylock(void** m) { return late(pthread_mutex_trylock(pthread_mutex_t_of(m))); } static int x_pthread_mutex_unlock(void** m) { return pthread_mutex_unlock(pthread_mutex_t_of(m)); }
static int x_pthread_mutex_timedlock(void** m, const struct timespec* t) { return late(pthread_mutex_timedlock(pthread_mutex_t_of(m), t)); }
static int x_pthread_cond_init(void** c, void* a) { (void)a; *c = NULL; pthread_cond_t_of(c); return 0; } static int x_pthread_cond_destroy(void** c) { if (*c) { pthread_cond_destroy(*c); free(*c); } *c = NULL; return 0; }
static int x_pthread_cond_wait(void** c, void** m) { return pthread_cond_wait(pthread_cond_t_of(c), pthread_mutex_t_of(m)); } static int x_pthread_cond_timedwait(void** c, void** m, const struct timespec* t) { return late(pthread_cond_timedwait(pthread_cond_t_of(c), pthread_mutex_t_of(m), t)); }
static int x_pthread_cond_signal(void** c) { return pthread_cond_signal(pthread_cond_t_of(c)); } static int x_pthread_cond_broadcast(void** c) { return pthread_cond_broadcast(pthread_cond_t_of(c)); }
static int x_pthread_rwlock_rdlock(void** l) { return pthread_rwlock_rdlock(pthread_rwlock_t_of(l)); } static int x_pthread_rwlock_wrlock(void** l) { return pthread_rwlock_wrlock(pthread_rwlock_t_of(l)); } static int x_pthread_rwlock_unlock(void** l) { return pthread_rwlock_unlock(pthread_rwlock_t_of(l)); }
static int x_pthread_barrier_init(void** b, void* a, unsigned n) { (void)a; pthread_barrier_t* p = malloc(sizeof *p); pthread_barrier_init(p, NULL, n); *b = p; return 0; } static int x_pthread_barrier_wait(void** b) { return pthread_barrier_wait(*b); } static int x_pthread_barrier_destroy(void** b) { pthread_barrier_destroy(*b); free(*b); *b = NULL; return 0; }
struct attr { size_t stack; int detached; };
static int x_pthread_attr_init(void** a) { *a = calloc(1, sizeof(struct attr)); return 0; } static int x_pthread_attr_destroy(void** a) { free(*a); *a = NULL; return 0; } static int x_pthread_attr_setstacksize(void** a, size_t n) { ((struct attr*)*a)->stack = n; return 0; } static int x_pthread_attr_setdetachstate(void** a, int v) { ((struct attr*)*a)->detached = v; return 0; }
static int x_pthread_create(pthread_t* t, void** a, void* (*f)(void*), void* arg) {
  pthread_attr_t b; pthread_attr_init(&b); struct attr* want = a ? *a : NULL; size_t stack = want && want->stack ? want->stack : 1 << 20; pthread_attr_setstacksize(&b, stack < 65536 ? 65536 : stack); if (want && want->detached) pthread_attr_setdetachstate(&b, PTHREAD_CREATE_DETACHED);
  int rc = pthread_create(t, &b, f, arg); pthread_attr_destroy(&b); return late(rc);
}
static int x_pthread_once(int* state, void (*f)(void)) { int zero = 0; if (__atomic_load_n(state, __ATOMIC_ACQUIRE) == 1) return 0; if (__atomic_compare_exchange_n(state, &zero, 2, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) { f(); __atomic_store_n(state, 1, __ATOMIC_RELEASE); return 0; } while (__atomic_load_n(state, __ATOMIC_ACQUIRE) != 1) usleep(100); return 0; }
static void x_pthread_set_name_np(pthread_t t, const char* n) { char s[16]; snprintf(s, sizeof s, "%s", n ? n : ""); pthread_setname_np(t, s); }

// ------------------------------------------------------------------------------------------------ memory
struct piece { u64 at, size; i64 physical; struct piece* next; };
static pthread_mutex_t gMem = PTHREAD_MUTEX_INITIALIZER; static struct piece *gMaps, *gPhysical; static int gRam = -1; static u64 gDirect, gDirectMost, gOther, gOtherMost; static int gDirectCount;
static u64 ramSize(void) { static u64 v = 0; if (!v) v = (u64)(number("REAL_RAM", 12) * 1024) << 20; return v; }
#define RAM ramSize()
static u64 gap(struct piece** list, u64 from, u64 to, u64 size, u64 align, i64 physical) {        // first free place in an ordered list
  struct piece** p = list; u64 at = (from + align - 1) & ~(align - 1);
  while (*p && (*p)->at < at + size) { if ((*p)->at + (*p)->size > at) at = ((*p)->at + (*p)->size + align - 1) & ~(align - 1); p = &(*p)->next; }
  if (at + size > to) return ~0ull;
  struct piece* n = malloc(sizeof *n); *n = (struct piece){at, size, physical, *p}; *p = n; return at;
}
static struct piece* cut(struct piece** list, u64 at) { for (struct piece** p = list; *p; p = &(*p)->next) if ((*p)->at == at) { struct piece* n = *p; *p = n->next; return n; } return NULL; }
static i64 sceKernelGetDirectMemorySize(void) { return RAM; }
static i32 sceKernelAllocateDirectMemory(i64 from, i64 to, size_t size, size_t align, int type, i64* physical) {
  (void)type; if (!size || size % 0x4000 || !physical) return (i32)0x80020016;
  pthread_mutex_lock(&gMem); if (gRam < 0) { gRam = memfd_create("ram", 0); if (gRam < 0 || ftruncate(gRam, RAM)) { SAY("[pc] no memory file\n"); _exit(9); } }
  u64 at = gap(&gPhysical, (u64)from, to > 0 ? (u64)to : RAM, size, align < 0x4000 ? 0x4000 : align, 0); if (at != ~0ull) { gDirect += size; gDirectCount++; if (gDirect > gDirectMost) gDirectMost = gDirect; }
  pthread_mutex_unlock(&gMem); if (at == ~0ull) return (i32)0x80020023; *physical = (i64)at; return 0;
}
static i32 sceKernelMapDirectMemory(void** address, size_t size, int prot, int flags, i64 physical, size_t align) {
  (void)prot; (void)flags; if (!address || !size) return (i32)0x80020016; pthread_mutex_lock(&gMem);
  u64 at = gap(&gMaps, *address ? (u64)(uintptr_t)*address : 0x200000000ull, 0x4000000000ull, size, align < 0x4000 ? 0x4000 : align, physical); void* p = at == ~0ull ? MAP_FAILED : mmap((void*)at, size, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED_NOREPLACE, gRam, physical);
  pthread_mutex_unlock(&gMem); if (p == MAP_FAILED) { SAY("[pc] mapping %zu bytes at %llx failed (%d)\n", size, (unsigned long long)at, errno); return (i32)0x8002000C; } *address = p; return 0;
}
static i32 sceKernelReleaseDirectMemory(i64 physical, size_t size) {
  pthread_mutex_lock(&gMem); struct piece* p = cut(&gPhysical, (u64)physical); if (!p) SAY("[pc] released memory that was never taken: %llx\n", (unsigned long long)physical); else { gDirect -= p->size; if (p->size != size) SAY("[pc] released %zu of %llu bytes\n", size, (unsigned long long)p->size); fallocate(gRam, FALLOC_FL_PUNCH_HOLE | FALLOC_FL_KEEP_SIZE, physical, (off_t)size); free(p); }
  pthread_mutex_unlock(&gMem); return p ? 0 : (i32)0x80020016;
}
static void* x_mmap(void* a, size_t n, int prot, int f, int fd, off_t off) {
  int g = f & 0x13; if (f & 0x1000) g |= MAP_ANONYMOUS; size_t align = (size_t)1 << ((unsigned)f >> 24); if (f & 0x1000) { pthread_mutex_lock(&gMem); gOther += n; if (gOther > gOtherMost) gOtherMost = gOther; pthread_mutex_unlock(&gMem); }
  if (align > 4096 && !(f & 0x10)) { u8* p = mmap(NULL, n + align, prot, g, fd, off); if (p == MAP_FAILED) return p; u8* q = (u8*)(((uintptr_t)p + align - 1) & ~(align - 1)); if (q > p) munmap(p, (size_t)(q - p)); if (p + align > q) munmap(q + n, (size_t)(p + align - q)); return q; }
  return mmap(a, n, prot, g, fd, off);
}
static int x_munmap(void* a, size_t n) { pthread_mutex_lock(&gMem); struct piece* p = cut(&gMaps, (u64)(uintptr_t)a); if (!p) gOther -= n < gOther ? n : gOther; free(p); pthread_mutex_unlock(&gMem); return munmap(a, n); }
// The console's allocator for a given piece of memory: pieces are cut off the front and kept by size.
struct space { pthread_mutex_t lock; u8 *next, *end; void* spare[256]; }; struct head { u32 size, kind; u64 check; };
static u32 kindOf(size_t n) { u32 k = 0; size_t s = 16; while (s < n) { s += k < 32 ? 16 : (s / 8 + 15) & ~(size_t)15; k++; } return k; }
static size_t sizeOf(u32 kind) { size_t s = 16; for (u32 k = 0; k < kind; k++) s += k < 32 ? 16 : (s / 8 + 15) & ~(size_t)15; return s; }
#define MARK 0x5AFE5AFE5AFE5AFEull
static struct head* headOf(const void* p) { struct head* h = (struct head*)(uintptr_t)p - 1; if (h->check != ((uintptr_t)p ^ MARK)) { SAY("[pc] a block of memory was damaged or does not belong here: %p\n", p); abort(); } return h; }
static void* sceLibcMspaceCreate(const char* n, void* base, size_t size, unsigned f) { (void)n; (void)f; struct space* s = base; memset(s, 0, sizeof *s); pthread_mutex_init(&s->lock, NULL); s->next = (u8*)base + sizeof *s; s->end = (u8*)base + size; return s; }
static int sceLibcMspacePosixMemalign(struct space* s, void** out, size_t align, size_t size) {
  u32 kind = kindOf(size); pthread_mutex_lock(&s->lock); if (align <= 16 && kind < 256 && s->spare[kind]) { void* p = s->spare[kind]; s->spare[kind] = *(void**)p; pthread_mutex_unlock(&s->lock); *out = p; return 0; }
  uintptr_t p = ((uintptr_t)s->next + sizeof(struct head) + align - 1) & ~(uintptr_t)(align - 1); size_t real = sizeOf(kind); if (p + real > (uintptr_t)s->end) { pthread_mutex_unlock(&s->lock); return 12; }
  s->next = (u8*)p + real; pthread_mutex_unlock(&s->lock); struct head* h = (struct head*)p - 1; *h = (struct head){(u32)(real >> 4), kind, p ^ MARK}; *out = (void*)p; return 0;
}
static void* sceLibcMspaceMalloc(void* s, size_t n) { void* p = NULL; return sceLibcMspacePosixMemalign(s, &p, 16, n) ? NULL : p; }
static size_t sceLibcMspaceMallocUsableSize(const void* p) { return (size_t)headOf(p)->size << 4; }
static void sceLibcMspaceFree(struct space* s, void* p) { u32 k = headOf(p)->kind; if (k >= 256) return; pthread_mutex_lock(&s->lock); *(void**)p = s->spare[k]; s->spare[k] = p; pthread_mutex_unlock(&s->lock); }
static void* sceLibcMspaceRealloc(void* s, void* p, size_t n) { size_t have = sceLibcMspaceMallocUsableSize(p); if (n <= have) return p; void* q = sceLibcMspaceMalloc(s, n); if (q) { memcpy(q, p, have); sceLibcMspaceFree(s, p); } return q; }

// ------------------------------------------------------------------------------------------------ the console around the app
static int sceKernelUsleep(u32 us) { usleep(us); return 0; }
static int sceKernelDebugOutText(int c, const char* s) { (void)c; fputs(s, stderr); return 0; }
static int sceKernelSendNotificationRequest(u32 d, const char* n, size_t size, int b) { (void)d; (void)size; (void)b; SAY("[pc %.1f] MESSAGE ON THE TV: %s\n", now(), n + 45); return 0; }
static int sceSystemServiceLoadExec(const char* p, void* a) { (void)a; SAY("[pc %.1f] the app asked to be closed (%s)\n", now(), p); finish(0); return 0; }
static int sceUserServiceGetForegroundUser(int* u) { *u = 0x1eb6f120; return 0; } static int sceUserServiceGetLoginUserIdList(int u[4]) { u[0] = 0x1eb6f120; u[1] = u[2] = u[3] = -1; return 0; }
static int scePadOpen(int u, int t, int i, void* p) { (void)u; (void)t; (void)i; (void)p; return 0x101; } static int scePadGetHandle(int u, int t, int i) { (void)u; (void)t; (void)i; return -1; }
static int scePadReadState(int h, u8* d) {
  (void)h; memset(d, 0, 120); d[4] = d[5] = d[6] = d[7] = 128; d[76] = 1; double t = now(); u32 held = 0;
  static const struct { const char* n; u32 bit; } names[] = {{"CROSS", 0x4000}, {"CIRCLE", 0x2000}, {"SQUARE", 0x8000}, {"TRIANGLE", 0x1000}, {"L1", 0x400}, {"R1", 0x800}, {"OPTIONS", 8}, {"UP", 0x10}, {"DOWN", 0x40}, {"LEFT", 0x80}, {"RIGHT", 0x20}};
  for (const char* s = getenv("REAL_BUTTONS"); s && *s;) { char* e; double from = strtod(s, &e), to = *e == '-' ? strtod(e + 1, &e) : from + 0.15; const char* end = strchrnul(e, ','); s = *end ? end + 1 : end; if (t < from || t > to) continue; for (size_t i = 0; i < sizeof names / sizeof *names; i++) { const char* at = strstr(e, names[i].n); if (at && at < end) held |= names[i].bit; } }
  if (getenv("REAL_MASH") && t > atof(getenv("REAL_MASH"))) { static const u32 way[] = {0x4000, 0x8000, 0x1000, 0x4000, 0x2000, 0x8000, 0x800, 0x4000}; double k = t * 2.5; if (k - floor(k) < 0.35) held |= way[(int)k % 8]; }
  memcpy(d, &held, 4); return 0;
}
static int scePadRead(int h, u8* d, int most) { return most > 0 && scePadReadState(h, d) == 0; }
static i32 sceAudioOutOpen(i32 u, i32 p, i32 i, u32 frames, u32 rate, u32 format) { (void)u; (void)p; (void)i; SAY("[pc %.1f] sound opened: %u frames, %u a second, format %u\n", now(), frames, rate, format); return 7; }
static i32 sceAudioOutOutput(i32 h, const void* s) { (void)h; (void)s; static double due = 0; double t = now(); due += 256.0 / 48000; if (t - due > 0.1) due = t; if (due > t) usleep((useconds_t)((due - t) * 1e6)); return 0; }

// ------------------------------------------------------------------------------------------------ the TV
static double hz(void) { static double v = 0; if (v == 0) v = number("REAL_HZ", 60); return v; }
static struct { int open; double due; i64 next, shown; u64 count; } gTv; static pthread_mutex_t gTvLock = PTHREAD_MUTEX_INITIALIZER;
static struct { u64 draws, dispatches, words, submits, waits, indirect, vertices; } gGpu, gBefore; static FILE* gFrames; static u64 gPictures; static double gFirst;
static const u64* gRefreshes; static u64 gRefreshed;      // the driver's own count: whenever it goes up, the next picture hands every texture to the chip again, which costs processor time
static void tvClock(void) { if (gTv.due > 0 && now() >= gTv.due) { gTv.due = 0; gTv.shown = gTv.next; gTv.count++; } }
static void flip(i64 arg) {
  pthread_mutex_lock(&gTvLock); tvClock(); double t = now(); gTv.next = arg; gTv.due = (floor(t * hz()) + 1) / hz(); pthread_mutex_unlock(&gTvLock); gPictures++; if (!gFirst) gFirst = t;
  static double before = 0, cpuBefore = 0; struct timespec c; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &c); double cpu = (double)c.tv_sec + (double)c.tv_nsec * 1e-9;
  if (!gFrames) { char p[1024]; snprintf(p, sizeof p, "%s/frames.csv", gOut); gFrames = fopen(p, "w"); fprintf(gFrames, "time,ms,cpu_ms,draws,dispatches,submits,words,vertices,direct_mb,other_mb,refreshes\n"); }
  u64 refreshes = gRefreshes ? *gRefreshes : 0;
  fprintf(gFrames, "%.3f,%.2f,%.2f,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n", t, (t - before) * 1000, (cpu - cpuBefore) * 1000, (unsigned long long)(gGpu.draws - gBefore.draws), (unsigned long long)(gGpu.dispatches - gBefore.dispatches), (unsigned long long)(gGpu.submits - gBefore.submits), (unsigned long long)(gGpu.words - gBefore.words), (unsigned long long)(gGpu.vertices - gBefore.vertices), (unsigned long long)(gDirect >> 20), (unsigned long long)(gOther >> 20), (unsigned long long)(refreshes - gRefreshed));
  if (gPictures % 30 == 0) fflush(gFrames);
  gBefore = gGpu; before = t; cpuBefore = cpu; gRefreshed = refreshes;
}
static int sceVideoOutOpen(i32 u, i32 b, i32 i, const void* p) { (void)u; (void)b; (void)i; (void)p; if (gTv.open) { SAY("[pc] the TV output is still in use\n"); return (int)0x80290009; } gTv.open = 1; SAY("[pc %.1f] TV output opened\n", now()); return 3; }
static int sceVideoOutClose(i32 h) { (void)h; gTv.open = 0; SAY("[pc %.1f] TV output closed\n", now()); return 0; }
static void sceVideoOutSetBufferAttribute2(void* a, u64 format, u32 tiling, u32 w, u32 h, u64 o, u32 dcc, u64 clear) { (void)a; (void)o; (void)dcc; (void)clear; SAY("[pc %.1f] picture %ux%u, format %llx, tiling %u\n", now(), w, h, (unsigned long long)format, tiling); }
static int sceVideoOutRegisterBuffers2(i32 h, i32 s, i32 f, void* b, i32 n, void* a, i32 c, void* o) { (void)h; (void)s; (void)f; (void)b; (void)a; (void)c; (void)o; SAY("[pc %.1f] %d pictures registered\n", now(), n); return 0; }
static int sceVideoOutSubmitFlip(i32 h, i32 i, u32 m, i64 arg) { (void)h; (void)i; (void)m; flip(arg); return 0; }
static int sceVideoOutIsFlipPending(i32 h) { (void)h; pthread_mutex_lock(&gTvLock); tvClock(); int v = gTv.due > 0; pthread_mutex_unlock(&gTvLock); return v; }
static int sceVideoOutGetFlipStatus(i32 h, u64* s) { (void)h; pthread_mutex_lock(&gTvLock); tvClock(); s[0] = gTv.count; s[3] = (u64)gTv.shown; pthread_mutex_unlock(&gTvLock); return 0; }
static int sceVideoOutWaitVblank(i32 h) { (void)h; double t = now(), n = (floor(t * hz()) + 1) / hz(); usleep((useconds_t)((n - t) * 1e6) + 20); return 0; }
static int sceVideoOutGetStatus(i32 h, void* s) { (void)h; memset(s, 0, 48); return 0; }

// ------------------------------------------------------------------------------------------------ the graphics chip: command lists are written, read and ticked off
struct reg { u16 offset, padding; u32 value; }; struct commands { u32 *bottom, *top, *up, *down; u8 (*more)(struct commands*, u32, void*); void* user; u32 reserved, pad; };
static u32* put(struct commands* c, u32 op, u32 n) { if (!c->up || c->down - c->up < (i64)(n + c->reserved)) { if (!c->more || !c->more(c, n, c->user)) { SAY("[pc] a command list is full\n"); return NULL; } } u32* p = c->up; c->up += n; p[0] = 0xC0000000u | ((n - 2) << 16) | (op << 8); return p; }
#define LO(p) ((u32)(uintptr_t)(p))
#define HI(p) ((u32)((uintptr_t)(p) >> 32))
static u32* table(struct commands* c, u32 op, const void* r, u32 n) { u32* p = put(c, op, 5); if (p) { p[1] = LO(r); p[2] = HI(r); p[3] = 0x80000000u; p[4] = n; } return p; }
static u32* sceAgcDcbSetCxRegistersIndirect(void* c, const void* r, u32 n) { return table(c, 0x9f, r, n); } static u32* sceAgcDcbSetShRegistersIndirect(void* c, const void* r, u32 n) { return table(c, 0x63, r, n); } static u32* sceAgcDcbSetUcRegistersIndirect(void* c, const void* r, u32 n) { return table(c, 0x64, r, n); }
static u32* sceAgcCbSetShRegisterRangeDirect(void* c, u32 offset, const u32* v, u32 n) { u32* p = put(c, 0x76, n + 2); if (p) { p[1] = offset; memcpy(p + 2, v, n * 4); } return p; }
static u32* sceAgcDcbDrawIndexAuto(void* c, u32 n, u64 m) { (void)m; u32* p = put(c, 0x2d, 3); if (p) { p[1] = n; p[2] = 2; } return p; }
static u32* sceAgcDcbDrawIndex(void* c, u32 n, void* a, u64 m) { (void)m; u32* p = put(c, 0x27, 6); if (p) { p[1] = n; p[2] = LO(a); p[3] = HI(a); p[4] = n; p[5] = 0; } return p; }
static u32* one(void* c, u32 op, u32 v) { u32* p = put(c, op, 2); if (p) p[1] = v; return p; }
static u32* sceAgcDcbSetNumInstances(void* c, u32 n) { return one(c, 0x2f, n); } static u32* sceAgcDcbSetIndexSize(void* c, u8 s, u8 k) { (void)k; return one(c, 0x2a, s); } static u32* sceAgcDcbSetIndexCount(void* c, u32 n) { return one(c, 0x13, n); }
static u32* sceAgcDcbSetIndexBuffer(void* c, void* a) { u32* p = put(c, 0x26, 3); if (p) { p[1] = LO(a); p[2] = HI(a); } return p; }
static u32* sceAgcCbReleaseMem(void* c, u8 event, i16 gcr, u64 dst, i8 policy, void* a, u32 select, u64 v, u16 go, u16 gs, i8 irq, i32 ctx) {
  (void)dst; (void)go; (void)gs; u32* p = put(c, 0x49, 8); if (p) { p[1] = event | 0x500u | ((u32)(u16)gcr << 12) | ((u32)(policy & 3) << 25); p[2] = (select << 29) | ((u32)irq << 24); p[3] = LO(a); p[4] = HI(a); p[5] = (u32)v; p[6] = (u32)(v >> 32); p[7] = (u32)ctx; } return p;
}
static u32* sceAgcDcbAcquireMem(void* c, u8 engine, u32 cb, u32 gcr, uintptr_t base, u64 size, u32 poll) { (void)engine; u32* p = put(c, 0x58, 8); if (p) { p[1] = cb; p[2] = (u32)(size >> 8); p[3] = 0; p[4] = (u32)(base >> 8); p[5] = 0; p[6] = poll; p[7] = gcr; } return p; }
static u32* sceAgcCbDispatch(void* c, u32 x, u32 y, u32 z, u32 m) { u32* p = put(c, 0x15, 5); if (p) { p[1] = x; p[2] = y; p[3] = z; p[4] = m; } return p; }
static u32* sceAgcDcbSetFlip(void* c, u32 h, int i, u32 m, i64 arg) { u32* p = put(c, 0x10, 7); if (p) { p[1] = 0x50494C46; p[2] = h; p[3] = (u32)i; p[4] = m; p[5] = (u32)arg; p[6] = (u32)((u64)arg >> 32); } return p; }
// The compiled shader carries tables whose addresses count from where they are written.
static int gShaders;
static int sceAgcCreateShader(void** out, u8* h, void* code) {
  static const int fields[] = {0x08, 0x18, 0x20, 0x28, 0x30, 0x38}; if (*(u32*)h != 0x34333231 || *(u32*)(h + 4) != 24) return (int)0x8a6c0001;
  *(void**)(h + 0x10) = code; for (int i = 0; i < 6; i++) { u64* f = (u64*)(h + fields[i]); if (*f) *f += (u64)(uintptr_t)f; }
  struct reg* sh = *(struct reg**)(h + 0x20); int n = h[0x5c]; if (sh && n >= 2) { sh[0].value = (u32)((uintptr_t)code >> 8); sh[1].value = (u32)((uintptr_t)code >> 40) & 0xff; }
  __atomic_add_fetch(&gShaders, 1, __ATOMIC_RELAXED); *out = h; return 0;
}
static int sceAgcLinkShaders(struct reg* cx, struct reg* uc, void* hull, void* vs, void* ps, u32 prim) {
  (void)vs; (void)ps; for (u32 i = 0; i < 32; i++) cx[i] = (struct reg){(u16)(0x191 + i), 0, i}; cx[32] = (struct reg){0x2d5, 0, hull ? 0x210d : 0x2000}; cx[33] = (struct reg){0x29b, 0, 2};
  uc[0] = (struct reg){0x25b, 0, 0}; uc[1] = (struct reg){0x262, 0, 0}; uc[2] = (struct reg){0x242, 0, prim}; return 0;
}
static void* sceAgcGetRegisterDefaults(void) {
  static struct reg cx[] = {{0x318, 0, 0}, {0x31b, 0, 0}, {0x31c, 0, 0}, {0x31d, 0, 0}, {0x31e, 0, 0}, {0x31f, 0, 0}, {0x321, 0, 0}, {0x323, 0, 0}, {0x324, 0, 0}, {0x325, 0, 0}, {0x390, 0, 0}, {0x398, 0, 0}, {0x3a0, 0, 0}, {0x3a8, 0, 0}, {0x3b0, 0, 0}, {0x3b8, 0, 0}};
  static struct reg* lists[4] = {cx, cx, cx, cx}; static struct { struct reg** lists; u64 more[3]; u32 count[8]; } d; d.lists = lists; d.count[0] = 16; return &d;
}
static uintptr_t gRing; static u32 gRingSize; static int sceAgcDriverSetTFRing(uintptr_t a, u32 n) { gRing = a; gRingSize = n; return 0; } static int sceAgcDriverGetTFRing(uintptr_t* a, u32* n) { *a = gRing; *n = gRingSize; return 0; }
static u32 sceAgcDriverGetWaitRenderingPacketSizeInDwords(void) { return 7; } static u32 sceAgcDriverWaitUntilSafeForRendering(u32** p, u32 n, u32 a, u32 b, int c) { (void)a; (void)b; (void)c; for (u32 i = 0; i < n; i++) (*p)[i] = 0x80000000u; *p += n; return n; }
static int sceAgcDriverSubmitDcb(const struct submit* s) {
  static pthread_mutex_t chip = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&chip); const u32 *w = s->words, *end = w + s->count; gGpu.submits++; gGpu.words += s->count; u32 instances = 1;
  while (w < end) {
    u32 h = *w, type = h >> 30; if (type == 2) { w++; continue; } u32 n = ((h >> 16) & 0x3fff) + 2, op = (h >> 8) & 255; if (type != 3 || w + n > end) { SAY("[pc] a command list makes no sense at word %ld of %u: %08x\n", (long)(w - s->words), s->count, h); abort(); }
    u64 a = n > 4 ? w[3] | (u64)w[4] << 32 : 0;
    switch (op) {
      case 0x27: gGpu.draws++; gGpu.vertices += (u64)w[4] * instances; break; case 0x2d: gGpu.draws++; gGpu.vertices += (u64)w[1] * instances; break; case 0x2f: instances = w[1]; break; case 0x15: gGpu.dispatches++; break;
      case 0x49: { u32 sel = w[2] >> 29; if (sel == 1) *(volatile u32*)a = w[5]; else if (sel == 2) *(volatile u64*)a = w[5] | (u64)w[6] << 32; else if (sel == 3) *(volatile u64*)a = (u64)(now() * 1e8); break; }
      case 0x3c: { gGpu.waits++; if ((w[1] & 0x10) && (w[1] & 7) == 3) { u64 at = w[2] | (u64)w[3] << 32; if ((*(volatile u32*)at & w[5]) != w[4]) { SAY("[pc] the chip would wait for ever here: %08x instead of %08x\n", *(volatile u32*)at, w[4]); abort(); } } break; }
      case 0x46: if ((w[1] & 0x3f) == 21 && n >= 4) { u64 at = w[2] | (u64)w[3] << 32; for (int i = 0; i < 16; i++) ((volatile u64*)at)[i * 2] = 0x8000000000000000ull | gGpu.draws; } break;
      case 0x9f: case 0x63: case 0x64: gGpu.indirect++; break;
      case 0x10: if (n == 7 && w[1] == 0x50494C46) { pthread_mutex_unlock(&chip); flip((i64)(w[5] | (u64)w[6] << 32)); pthread_mutex_lock(&chip); } break;
    }
    w += n;
  }
  pthread_mutex_unlock(&chip); return 0;
}

// ------------------------------------------------------------------------------------------------ names
struct import { const char* name; void* f; };
#define S(f) {#f, (void*)f}
#define X(f) {#f, (void*)x_##f}
#define Z(f) {#f, (void*)nothing}
static struct import imports[] = {
  Z(__cxa_atexit), Z(atexit), Z(_init_env), Z(pthread_sigmask), X(__error), X(__isfinite), X(__isfinitef), X(__isinff), X(__isnormal), X(__isnormalf), {"__isthreaded", &threaded}, X(__srget), {"__stderrp", &std_err}, {"__stdinp", &std_in}, {"__stdoutp", &std_out}, X(_umtx_op),
  X(access), S(acos), S(acosf), S(aligned_alloc), S(asinf), S(asprintf), S(atan2f), S(atanf), S(atof), S(atoi), S(bsearch), S(calloc), S(clearerr), X(clock_gettime), S(close), S(cos), S(cosf), S(exp), S(exp2), S(exp2f), S(expf), S(fclose), X(fcntl), S(fdopen), S(feof), S(ferror), S(fflush), S(fgetc), S(fgets), S(fileno), S(fmod), S(fmodf), X(fopen), S(fputc), S(fputs), S(fread), S(free), S(frexp), S(frexpf), S(fseek), X(fstat), S(ftell), S(fwrite), S(getc), S(getegid), S(getenv), S(geteuid), S(getgid), S(getpid), X(getprogname), S(getrlimit), S(getuid), S(isalnum), S(isatty), S(isspace), S(isxdigit), S(ldexp), S(ldexpf), S(llround), S(localtime), S(log), S(log10), S(log10f), S(log2), S(log2f), S(logf), X(longjmp), S(lround), S(lroundf), S(malloc), S(malloc_usable_size), S(memchr), S(memcmp), S(memcpy), S(memmove), S(memset), X(mkdir), X(mkstemp), X(mmap), X(munmap), S(nanosleep), X(open), S(posix_memalign), S(pow), S(powf),
  X(pthread_attr_destroy), X(pthread_attr_init), X(pthread_attr_setdetachstate), X(pthread_attr_setstacksize), X(pthread_barrier_destroy), X(pthread_barrier_init), X(pthread_barrier_wait), X(pthread_cond_broadcast), X(pthread_cond_destroy), X(pthread_cond_init), X(pthread_cond_signal), X(pthread_cond_timedwait), X(pthread_cond_wait), X(pthread_create), S(pthread_detach), S(pthread_equal), S(pthread_exit), S(pthread_getcpuclockid), S(pthread_getspecific), S(pthread_join), S(pthread_key_create), S(pthread_key_delete), X(pthread_mutex_destroy), X(pthread_mutex_init), X(pthread_mutex_lock), X(pthread_mutex_timedlock), X(pthread_mutex_trylock), X(pthread_mutex_unlock), X(pthread_mutexattr_destroy), X(pthread_mutexattr_init), X(pthread_mutexattr_settype), X(pthread_once), X(pthread_rwlock_rdlock), X(pthread_rwlock_unlock), X(pthread_rwlock_wrlock), S(pthread_self), X(pthread_set_name_np), S(pthread_setspecific),
  S(qsort), S(rand), S(read), S(realloc), X(rename), S(sceAgcCbDispatch), S(sceAgcCbReleaseMem), S(sceAgcCbSetShRegisterRangeDirect), S(sceAgcCreateShader), S(sceAgcDcbAcquireMem), S(sceAgcDcbDrawIndex), S(sceAgcDcbDrawIndexAuto), S(sceAgcDcbSetCxRegistersIndirect), S(sceAgcDcbSetFlip), S(sceAgcDcbSetIndexBuffer), S(sceAgcDcbSetIndexCount), S(sceAgcDcbSetIndexSize), S(sceAgcDcbSetNumInstances), S(sceAgcDcbSetShRegistersIndirect), S(sceAgcDcbSetUcRegistersIndirect), S(sceAgcDriverGetTFRing), S(sceAgcDriverGetWaitRenderingPacketSizeInDwords), S(sceAgcDriverSetTFRing), S(sceAgcDriverSubmitDcb), S(sceAgcDriverWaitUntilSafeForRendering), S(sceAgcGetRegisterDefaults), Z(sceAgcInit), S(sceAgcLinkShaders), Z(sceAgcSuspendPoint),
  Z(sceAudioOutClose), Z(sceAudioOutInit), S(sceAudioOutOpen), S(sceAudioOutOutput), S(sceKernelAllocateDirectMemory), S(sceKernelDebugOutText), S(sceKernelGetDirectMemorySize), S(sceKernelMapDirectMemory), S(sceKernelReleaseDirectMemory), S(sceKernelSendNotificationRequest), S(sceKernelUsleep), S(sceLibcMspaceCreate), S(sceLibcMspaceFree), S(sceLibcMspaceMalloc), S(sceLibcMspaceMallocUsableSize), S(sceLibcMspacePosixMemalign), S(sceLibcMspaceRealloc), Z(scePadClose), S(scePadGetHandle), Z(scePadInit), S(scePadOpen), S(scePadRead), S(scePadReadState), Z(scePadSetLightBar), Z(scePadSetVibration), Z(scePadSetVibrationMode), Z(sceSystemServiceHideSplashScreen), S(sceSystemServiceLoadExec), S(sceUserServiceGetForegroundUser), S(sceUserServiceGetLoginUserIdList), Z(sceUserServiceInitialize), S(sceVideoOutClose), Z(sceVideoOutConfigureOutput), S(sceVideoOutGetFlipStatus), {"sceVideoOutGetOutputStatus", (void*)sceVideoOutGetStatus}, {"sceVideoOutGetResolutionStatus", (void*)sceVideoOutGetStatus}, S(sceVideoOutIsFlipPending), Z(sceVideoOutIsOutputSupported), S(sceVideoOutOpen), S(sceVideoOutRegisterBuffers2), S(sceVideoOutSetBufferAttribute2), Z(sceVideoOutSetFlipRate), S(sceVideoOutSubmitFlip), Z(sceVideoOutUnregisterBuffers), S(sceVideoOutWaitVblank),
  S(sched_yield), S(setenv), X(setjmp), S(setvbuf), X(sigaction), X(sigdelset), X(sigemptyset), X(sigfillset), X(signal), S(sin), S(sincos), S(sincosf), S(sinf), S(snprintf), S(sprintf), S(sscanf), X(stat), S(strcasecmp), S(strcat), S(strchr), S(strcmp), S(strcpy), S(strcspn), S(strdup), X(strerror_r), S(strftime), S(strlen), S(strncat), S(strncmp), S(strncpy), S(strndup), S(strnlen), S(strpbrk), S(strrchr), S(strstr), S(strtod), S(strtof), S(strtok), S(strtok_r), S(strtol), S(strtold), S(strtoll), S(strtoul), S(strtoull), S(swprintf), X(sysconf), X(sysctl), X(sysctlbyname), X(syslog), X(system), S(tanf), S(time), S(tolower), S(ungetc), X(unlink), S(unsetenv), S(usleep), S(vasprintf), S(vfprintf), S(vsnprintf), S(vsscanf), S(vsprintf), S(wcslen), S(wcstod), S(wcstof), S(wcstol), S(wcstold), S(wcstoll), S(wcstoul), S(wcstoull), S(wmemchr), S(wmemcmp), S(write)};
static void* find(const char* name) { for (size_t i = 0; i < sizeof imports / sizeof *imports; i++) if (!strcmp(imports[i].name, name)) return imports[i].f; return NULL; }

// ------------------------------------------------------------------------------------------------ where the time goes, and what happens in a crash
#define SAMPLES (1 << 18)
#define CALLERS 14
static struct sample { float t; int thread; u32 at, from[CALLERS]; } *gSample; static int gSamples; static size_t gCode;
static int calledFrom(u64 v) { const u8* p = gBase + v; return p[-5] == 0xe8 || p[-2] == 0xff || p[-3] == 0xff || p[-6] == 0xff || p[-7] == 0xff; }
static void onTick(int s, siginfo_t* i, void* c) {
  (void)s; (void)i; int e = errno; int n = __atomic_fetch_add(&gSamples, 1, __ATOMIC_RELAXED); const greg_t* r = ((ucontext_t*)c)->uc_mcontext.gregs; if (n < SAMPLES) {
    struct sample* q = gSample + n; q->t = (float)now(); q->thread = (int)syscall(SYS_gettid); u64 at = (u64)r[REG_RIP] - (u64)gBase; q->at = at < gCode ? (u32)at : 0xffffffff; const u64* sp = (const u64*)r[REG_RSP];
    for (int k = 0, m = 0; k < 700 && m < CALLERS; k++) { u64 v = sp[k] - (u64)gBase; if (v < gCode && v > 0x1000 && calledFrom(v)) q->from[m++] = (u32)v; } } errno = e;
}
// Two instructions only AMD processors have (the console's is one): insert and extract bits inside a register.
static int amdOnly(ucontext_t* c) {
  const u8 *at = (const u8*)c->uc_mcontext.gregs[REG_RIP], *p = at; u8 prefix = *p, rex = 0; if (prefix != 0xf2 && prefix != 0x66) return 0;
  p++; if ((*p & 0xf0) == 0x40) rex = *p++;
  if (p[0] != 0x0f || (p[1] != 0x78 && p[1] != 0x79)) return 0;
  int immediate = p[1] == 0x78; u8 m = p[2]; if (m >> 6 != 3) return 0;
  p += 3; int reg = ((m >> 3) & 7) | (rex & 4 ? 8 : 0), rm = (m & 7) | (rex & 1 ? 8 : 0); struct _libc_xmmreg* x = c->uc_mcontext.fpregs->_xmm; u64 *a, *b; u32 n, at0;
  if (prefix == 0xf2) { a = (u64*)&x[reg]; b = (u64*)&x[rm]; } else { a = (u64*)&x[immediate ? rm : reg]; b = (u64*)&x[rm]; }
  if (immediate) { n = p[0] & 63; at0 = p[1] & 63; p += 2; } else if (prefix == 0xf2) { n = (u32)b[1] & 63; at0 = (u32)(b[1] >> 8) & 63; } else { n = (u32)b[0] & 63; at0 = (u32)(b[0] >> 8) & 63; }
  u64 mask = n ? (1ull << n) - 1 : ~0ull; a[0] = prefix == 0xf2 ? (a[0] & ~(mask << at0)) | ((b[0] & mask) << at0) : (a[0] >> at0) & mask;
  c->uc_mcontext.gregs[REG_RIP] = (greg_t)p; return 1;
}
static void onCrash(int s, siginfo_t* i, void* c) {
  if (s == SIGILL && amdOnly(c)) return;
  const greg_t* r = ((ucontext_t*)c)->uc_mcontext.gregs; char line[300]; int n = snprintf(line, sizeof line, "[pc] CRASH: signal %d, address %p, code at +0x%llx\n[pc] called from:", s, i->si_addr, (unsigned long long)((u64)r[REG_RIP] - (u64)gBase)); if (write(2, line, (size_t)n)) {}
  const u64* sp = (const u64*)r[REG_RSP]; int shown = 0; for (int k = 0; k < 2000 && shown < 30; k++) { u64 v = sp[k] - (u64)gBase; if (v < gCode && v > 0x1000 && calledFrom(v)) { n = snprintf(line, sizeof line, " +0x%llx", (unsigned long long)v); if (write(2, line, (size_t)n)) {} shown++; } } if (write(2, "\n", 1)) {} finish(3);
}
static void finish(int code) {
  static int once; if (__atomic_exchange_n(&once, 1, __ATOMIC_RELAXED)) { for (;;) pause(); }
  struct itimerval off = {0}; setitimer(ITIMER_PROF, &off, NULL); double span = now() - gFirst;
  SAY("[pc] %llu pictures, %.1f a second since the first; %llu draws, %llu dispatches, %llu submits, %llu shader packages\n", (unsigned long long)gPictures, span > 0 ? (double)gPictures / span : 0, (unsigned long long)gGpu.draws, (unsigned long long)gGpu.dispatches, (unsigned long long)gGpu.submits, (unsigned long long)gShaders);
  SAY("[pc] memory taken directly: %llu MB now, %llu MB at most, %d pieces; by mmap %llu MB at most\n", (unsigned long long)(gDirect >> 20), (unsigned long long)(gDirectMost >> 20), gDirectCount, (unsigned long long)(gOtherMost >> 20));
  struct rusage u; getrusage(RUSAGE_SELF, &u); SAY("[pc] real memory used: %ld MB; processor time %.1f s in the program, %.1f s in the system\n", u.ru_maxrss / 1024, (double)u.ru_utime.tv_sec + (double)u.ru_utime.tv_usec * 1e-6, (double)u.ru_stime.tv_sec + (double)u.ru_stime.tv_usec * 1e-6);
  if (gFrames) fflush(gFrames);
  if (gSample) { char p[1024]; snprintf(p, sizeof p, "%s/samples.txt", gOut); FILE* f = fopen(p, "w"); for (int i = 0; i < gSamples && i < SAMPLES; i++) { fprintf(f, "%.3f %d %x", (double)gSample[i].t, gSample[i].thread, gSample[i].at); for (int k = 0; k < CALLERS && gSample[i].from[k]; k++) fprintf(f, " %x", gSample[i].from[k]); fprintf(f, "\n"); } fclose(f); }
  fflush(stderr); _exit(code);
}
static void* closer(void* a) { (void)a; double end = number("REAL_SECONDS", 0); while (now() < end) usleep(50000); SAY("[pc %.1f] closed after the time was up\n", now()); finish(0); return NULL; }

int main(int argc, char** argv) {
  if (argc != 4) { SAY("real_driver <headlights-symbols.elf> <app folder> <output folder>\n"); return 2; }
  gApp = argv[2]; gOut = argv[3]; std_in = stdin; std_out = stdout; std_err = stderr; now();
  char p[1024]; const char* dirs[] = {"", "/download0", "/data"}; for (int i = 0; i < 3; i++) { snprintf(p, sizeof p, "%s%s", gOut, dirs[i]); mkdir(p, 0777); }
  int fd = open(argv[1], O_RDONLY); struct stat st; if (fd < 0 || fstat(fd, &st)) { SAY("cannot open %s\n", argv[1]); return 2; }
  const u8* file = mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_PRIVATE, fd, 0); const Elf64_Ehdr* e = (const void*)file; const Elf64_Phdr* ph = (const void*)(file + e->e_phoff); const Elf64_Dyn* dyn = NULL;
  for (int i = 0; i < e->e_phnum; i++) if (ph[i].p_type == PT_LOAD && ph[i].p_vaddr + ph[i].p_memsz > gSpan) gSpan = ph[i].p_vaddr + ph[i].p_memsz;
  gBase = mmap((void*)0x900000000ull, gSpan + 0x10000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0); if (gBase == MAP_FAILED) { SAY("no room for the program\n"); return 2; }
  for (int i = 0; i < e->e_phnum; i++) { if (ph[i].p_type == PT_LOAD) memcpy(gBase + ph[i].p_vaddr, file + ph[i].p_offset, ph[i].p_filesz); if (ph[i].p_type == PT_DYNAMIC) dyn = (const void*)(gBase + ph[i].p_vaddr); }
  u64 rela[2] = {0}, size[2] = {0}, sym = 0, str = 0; for (const Elf64_Dyn* d = dyn; d->d_tag != DT_NULL; d++) switch (d->d_tag) { case DT_RELA: rela[0] = d->d_un.d_ptr; break; case DT_RELASZ: size[0] = d->d_un.d_val; break; case DT_JMPREL: rela[1] = d->d_un.d_ptr; break; case DT_PLTRELSZ: size[1] = d->d_un.d_val; break; case DT_SYMTAB: sym = d->d_un.d_ptr; break; case DT_STRTAB: str = d->d_un.d_ptr; break; }
  int missing = 0; const Elf64_Sym* syms = (const void*)(gBase + sym);
  for (int k = 0; k < 2; k++) for (u64 i = 0; i < size[k] / sizeof(Elf64_Rela); i++) {
    const Elf64_Rela* r = (const Elf64_Rela*)(gBase + rela[k]) + i; u64* to = (u64*)(gBase + r->r_offset); u32 type = ELF64_R_TYPE(r->r_info); if (type == R_X86_64_RELATIVE) { *to = (u64)(gBase + r->r_addend); continue; }
    const Elf64_Sym* s = syms + ELF64_R_SYM(r->r_info); const char* name = (const char*)gBase + str + s->st_name; void* f = s->st_shndx ? gBase + s->st_value : find(name); if (!f && ELF64_ST_BIND(s->st_info) != STB_WEAK) { SAY("no stand-in for %s\n", name); missing++; } *to = (u64)f + (type == R_X86_64_64 ? (u64)r->r_addend : 0);
  }
  if (missing) return 2;
  // There is no chip here that could draw, so the program must not look at its own pictures (ps5_graphics.h).
  const Elf64_Shdr* part = (const void*)(file + e->e_shoff);
  for (int i = 0; i < e->e_shnum; i++) if (part[i].sh_type == SHT_SYMTAB) {
    const Elf64_Sym* t = (const void*)(file + part[i].sh_offset); const char* names = (const char*)file + part[part[i].sh_link].sh_offset;
    for (u64 k = 0; k < part[i].sh_size / sizeof *t; k++) {
      if (!strcmp(names + t[k].st_name, "ps5_no_chip")) { *(int*)(gBase + t[k].st_value) = 1; SAY("[pc] the program knows that nothing is drawn here\n"); }
      if (!strcmp(names + t[k].st_name, "ps5_texture_publication_epoch")) gRefreshes = (const u64*)(gBase + t[k].st_value);
    }
  }
  for (int i = 0; i < e->e_phnum; i++) if (ph[i].p_type == PT_LOAD && (ph[i].p_flags & PF_X)) gCode = ph[i].p_vaddr + ph[i].p_memsz;
  struct sigaction a = {0}; a.sa_sigaction = onCrash; a.sa_flags = SA_SIGINFO | SA_ONSTACK; static u8 alt[65536]; stack_t ss = {alt, 0, sizeof alt}; sigaltstack(&ss, NULL); int bad[] = {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT}; for (int i = 0; i < 5; i++) sigaction(bad[i], &a, NULL);
  if (getenv("REAL_SAMPLE")) { gSample = mmap(NULL, SAMPLES * sizeof *gSample, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); a.sa_sigaction = onTick; a.sa_flags = SA_SIGINFO | SA_RESTART; sigaction(SIGPROF, &a, NULL); struct itimerval t = {{0, 2000}, {0, 2000}}; setitimer(ITIMER_PROF, &t, NULL); }
  if (number("REAL_SECONDS", 0) > 0) { pthread_t t; pthread_create(&t, NULL, closer, NULL); }
  static struct { i64 argc; const char* argv[4]; } params = {1, {"/app0/eboot.bin", NULL, NULL, NULL}}; SAY("[pc] %zu MB of program at %p, starting\n", gSpan >> 20, (void*)gBase);
  ((void (*)(void*, void*))(gBase + e->e_entry))(&params, NULL); return 0;
}
