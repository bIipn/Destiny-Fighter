// Who can be picked in Versus: names, words and looks. What each of them can do is in fight/versus_styles.cpp.
#pragma once
#include <string>
#include "fight/versus.h"
#include "game/duel.h"

namespace game {
enum Gore : u8 { GORE_BLOOD, GORE_EMBERS, GORE_SPARKS, GORE_LIGHTS };      // what flies when he is hit
struct Entry {
  const char* id;                                              // the same as his model, his folder of clips and his fight::Style
  const char* name;
  const char* size;                                            // the way a fight card has it
  const char* kind;                                            // what sort of fighter, in two or three words
  const char* about;                                           // one line of talk
  const char* special;                                         // what his signature move does, in one line
  bool big = false, beast = false; Gore gore = GORE_BLOOD;     // big: borrows Truck's clips instead of Boone's
};
extern const Entry kRoster[]; extern const int kRosterSize;
int rosterIndex(const char* id);                               // -1 if there is nobody of that name
bool available(int who);                                       // his model is there. The ones still in the workshop stay off the screen
void moreFiles(bool all);                                      // the web page fetches most fighters while the game already runs: some have just come in; all: nobody else will
bool moreComing();
Look lookOf(int who);
const std::string& nameOf(int who);                            // as the fighter screen shows it: what assets/private/names.txt says ("id Any Name" a line, never in the public repository), else his first name
constexpr int STATS = 5; extern const char* const kStatNames[STATS];
float statOf(int who, int stat);                               // 0 to 1, worked out from the numbers he really fights with
}
