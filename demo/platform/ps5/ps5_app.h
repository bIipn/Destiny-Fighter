// What the files of the PS5 side tell each other about the app as a whole.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "core/math.h"

namespace ps5 {
void setGameThread();                              // the thread that calls this is the only one that may draw
bool onGameThread();
u64 swapCount();                                   // pictures shown by the game so far
bool fatalWasShown();                              // the person has already read a page about what went wrong
void stillAlive();                                 // "I am waiting on purpose": keeps the watchdog quiet
[[noreturn]] void quit(const char* why);           // saves the log and closes the app properly
void catchCrashes();                               // a crash writes itself into the log before the console closes the app
void knowStack();                                  // each long-lived thread calls this first, so a crash report can show how it got there
}
