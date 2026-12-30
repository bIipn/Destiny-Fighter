// What the files of the PS5 side tell each other about the app as a whole.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "core/math.h"

namespace ps5 {
void setGameThread();                              // the thread that calls this is the only one that may draw
bool onGameThread();
u64 swapCount();                                   // pictures shown by the game so far
bool fatalWasShown();                              // the person has already read a page about what went wrong
// A page of text on the TV, by whichever way still works, until CROSS is pressed or so many seconds have gone by. "cross" ends the
// sentence "Press CROSS ..."; "file" is the log that belongs to this page. False if nothing could be shown.
bool showPage(const char* title, const char* message, const char* log, const char* file, const char* cross, double most);
void watchMemory();                                // says so on the TV when the console has no memory left for pictures; otherwise returns at once
void gameIsLoaded();                               // the game says so; from here on its own first pictures are what we wait for
void stillAlive();                                 // "I am waiting on purpose": keeps the watchdog quiet
bool lightPicture();                               // does the game use the phone's renderer?
[[noreturn]] void quit(const char* why);           // saves the log and closes the app properly
void catchCrashes();                               // a crash writes itself into the log before the console closes the app
void knowStack();                                  // each long-lived thread calls this first, so a crash report can show how it got there
}
