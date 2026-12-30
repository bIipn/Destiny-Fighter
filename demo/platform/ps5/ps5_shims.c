// Small functions the graphics library or the C++ library ask for and the console does not have, and the wiring that sends
// everything the graphics driver prints into our log. Based on tooling/native/runtime_shims.c and src/ps5/ps5_compat.c of
// ps5-yamagi-quake2 (Copyright (C) 2026 BlackBearReloaded, GPL-3.0-or-later).
// SPDX-License-Identifier: GPL-3.0-or-later
#include <errno.h>
#include <math.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void ps5_driver_text(const char* text, size_t n);                          // ps5_log.cpp
void ps5_file_opened(const char* path);                                    // ps5_entry.cpp
_Noreturn void ps5_stopped(const char* how, int status);                   // ps5_entry.cpp

// ---- printing. The linker sends these here (see build.sh); anything not meant for the terminal goes on to the real function.
int __real_vfprintf(FILE* f, const char* fmt, va_list a);
int __real_fputs(const char* s, FILE* f);
int __real_fputc(int c, FILE* f);
size_t __real_fwrite(const void* p, size_t size, size_t n, FILE* f);
int __real_fflush(FILE* f);
static int terminal(FILE* f) { return f == stdout || f == stderr; }
int __wrap_vfprintf(FILE* f, const char* fmt, va_list a) {
  if (!terminal(f)) return __real_vfprintf(f, fmt, a);
  char s[2048]; int n = vsnprintf(s, sizeof s, fmt, a); if (n > 0) ps5_driver_text(s, (size_t)n < sizeof s ? (size_t)n : sizeof s - 1); return n;
}
int __wrap_fprintf(FILE* f, const char* fmt, ...) { va_list a; va_start(a, fmt); int n = __wrap_vfprintf(f, fmt, a); va_end(a); return n; }
int __wrap_printf(const char* fmt, ...) { va_list a; va_start(a, fmt); int n = __wrap_vfprintf(stdout, fmt, a); va_end(a); return n; }
int __wrap_vprintf(const char* fmt, va_list a) { return __wrap_vfprintf(stdout, fmt, a); }
int __wrap_puts(const char* s) { ps5_driver_text(s, strlen(s)); ps5_driver_text("\n", 1); return 1; }
int __wrap_putchar(int c) { char b = (char)c; ps5_driver_text(&b, 1); return c; }
int __wrap_fputs(const char* s, FILE* f) { if (!terminal(f)) return __real_fputs(s, f); ps5_driver_text(s, strlen(s)); return 1; }
int __wrap_fputc(int c, FILE* f) { return terminal(f) ? __wrap_putchar(c) : __real_fputc(c, f); }
size_t __wrap_fwrite(const void* p, size_t size, size_t n, FILE* f) { if (!terminal(f)) return __real_fwrite(p, size, n, f); ps5_driver_text((const char*)p, size * n); return n; }
int __wrap_fflush(FILE* f) { return !f || terminal(f) ? 0 : __real_fflush(f); }
void __wrap_perror(const char* s) { __wrap_fprintf(stderr, "%s: error %d\n", s ? s : "", errno); }

// ---- opening files, so a crash report can say which file came last
FILE* __real_fopen(const char* path, const char* mode);
FILE* __wrap_fopen(const char* path, const char* mode) { ps5_file_opened(path); return __real_fopen(path, mode); }

// ---- stopping. A console app must not simply end, so these write the log and ask the console to close us.
_Noreturn void __wrap_exit(int status) { ps5_stopped("exit", status); }
_Noreturn void __wrap__Exit(int status) { ps5_stopped("_Exit", status); }
_Noreturn void __wrap_abort(void) { ps5_stopped("abort", 0); }
_Noreturn void catchReturnFromMain(int status) { ps5_stopped("the end of main", status); }
_Noreturn void __assert(const char* function, const char* file, int line, const char* what) { __wrap_fprintf(stderr, "check failed: %s (%s:%d, %s)\n", what, file, line, function); ps5_stopped("a failed check", 0); }

// ---- ordinary functions the game uses, but no program that is known to run has ever asked the console for. A single one that the
// console does not have would keep the app from starting, so we bring our own (tools/check_app.py finds them).
float tanhf(float x) { const float e = expf(-2 * fabsf(x)), v = (1 - e) / (1 + e); return x < 0 ? -v : v; }
int fscanf(FILE* f, const char* fmt, ...) {                                // reads one line at a time, which is how our settings are written
  char line[512]; if (!fgets(line, sizeof line, f)) return EOF;
  va_list a; va_start(a, fmt); int n = vsscanf(line, fmt, a); va_end(a); return n;
}

// ---- things that make no sense on a console, answered politely
void glapi_context_init(void) __asm__("_ZTH23_mesa_glapi_tls_Context");
void glapi_context_init(void) {}
int if_nametoindex(const char* name) { (void)name; return 0; }
const char* nl_langinfo(int item) { (void)item; return "UTF-8"; }
int ___mb_cur_max(void) { return 1; }
int mkstemps(char* name, int suffix) { (void)name; (void)suffix; errno = ENOSYS; return -1; }
void openlog(const char* name, int option, int facility) { (void)name; (void)option; (void)facility; }
FILE* popen(const char* command, const char* mode) { (void)command; (void)mode; errno = ENOSYS; return NULL; }
int pclose(FILE* f) { (void)f; errno = ENOSYS; return -1; }
