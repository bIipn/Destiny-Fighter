// When the program crashes: write what is known into the log, then let the console do what it always does.
// tools/where.py turns the numbers after "code:" into function names.
// SPDX-License-Identifier: GPL-3.0-or-later
#include <atomic>
#include <csignal>
#include <cstdio>
#include <initializer_list>
#include <pthread.h>
#include "platform/platform.h"
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_heap.h"
#include "ps5_log.h"

extern "C" char ps5_code_start[], ps5_code_end[];                          // our own program code, from the linker script

namespace ps5 {
namespace {
struct Stack { pthread_t thread; uintptr_t top; }; Stack gStacks[8]; std::atomic<int> gStackCount{0};

uintptr_t stackTop(uintptr_t here) {                                       // never read past the end of the thread's own stack
  pthread_t me = pthread_self(); int n = gStackCount; for (int i = 0; i < n && i < 8; i++) if (pthread_equal(gStacks[i].thread, me)) return gStacks[i].top;
  return here + 4096;                                                      // a thread of the graphics driver: look at a little only
}

// Collects numbers that point into our code, twelve to a line.
struct CodeList {
  const char* label; int count = 0, used = 0; char text[200];
  void add(uintptr_t v) { if (v <= uintptr_t(ps5_code_start) || v >= uintptr_t(ps5_code_end)) return; used += snprintf(text + used, sizeof text - size_t(used), " %llx", (unsigned long long)(v - uintptr_t(ps5_code_start))); if (++count % 12 == 0) flush(); }
  void flush() { if (!used) return; char line[260]; snprintf(line, sizeof line, "  %s code:%s", label, text); crashText(line); used = 0; }
};

const char* nameOf(int sig) {
  switch (sig) {
    case SIGSEGV: return "bad address (SIGSEGV)"; case SIGBUS: return "bad address (SIGBUS)"; case SIGFPE: return "bad arithmetic (SIGFPE)"; case SIGABRT: return "gave up (SIGABRT)";
    case SIGILL: return "stopped itself on purpose, or ran into something that is not code (SIGILL)"; case SIGSYS: return "asked the console for something that is not allowed (SIGSYS)"; default: return "signal";
  }
}

void onCrash(int sig, siginfo_t* info, void* context) {
  static std::atomic<int> once{0};
  if (once.fetch_add(1) == 0) {
    char line[256]; snprintf(line, sizeof line, "*** CRASH: %s, number %d, address 0x%llx, on the %s", nameOf(sig), sig, (unsigned long long)(info ? uintptr_t(info->si_addr) : 0), onGameThread() ? "game thread" : "background thread");
    crashText(line); double since = 0; int step = runningStep(&since); if (step >= 0) { snprintf(line, sizeof line, "  during step %d: %s", step + 1, steps()[step].name); crashText(line); }
    HeapInfo h; ps5_heap_info(&h); snprintf(line, sizeof line, "  memory: %d MB in use, %d MB at most, %d requests refused", int(h.live >> 20), int(h.peak >> 20), int(h.failures)); crashText(line);
    snprintf(line, sizeof line, "  last file opened: %s", lastFile()); crashText(line);
    CodeList registers{"registers"}; if (const uintptr_t* c = static_cast<const uintptr_t*>(context)) for (int i = 0; i < 48; i++) registers.add(c[i]);
    registers.flush(); crashSave();                                         // saved before looking further, in case that goes wrong as well
    CodeList stack{"stack"}; const uintptr_t* s = reinterpret_cast<const uintptr_t*>((uintptr_t(line) + 7) & ~uintptr_t(7)); const uintptr_t* end = reinterpret_cast<const uintptr_t*>(stackTop(uintptr_t(s)));
    for (int i = 0; i < 8192 && s < end && stack.count < 72; i++) stack.add(*s++);
    stack.flush(); crashSave();
    static SceNotification n; snprintf(n.message, sizeof n.message, "Headlights crashed. Start it again, and it will show what went wrong. The log is %s.", logWhere()); sceKernelSendNotificationRequest(0, &n, sizeof n, 0);
  }
  signal(sig, SIG_DFL);                                                    // going back repeats the fault, and the console shows its usual error page
}
}

void knowStack() { int i = gStackCount; if (i >= 8) return; gStacks[i] = {pthread_self(), uintptr_t(__builtin_frame_address(0))}; gStackCount = i + 1; }

void catchCrashes() {
  struct sigaction a; memset(&a, 0, sizeof a); a.sa_sigaction = onCrash; a.sa_flags = SA_SIGINFO; sigemptyset(&a.sa_mask); int failed = 0;
  for (int sig : {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT, SIGSYS}) failed += sigaction(sig, &a, nullptr) != 0;
  if (failed) logf("crash reports: %d of 6 kinds cannot be caught", failed);
}
}
