// Plain names for logs, tests and the debug screen.
#include "fight/fight.h"

namespace fight {

template <int N> static const char* nameOf(const char* const (&list)[N], int i) { return i >= 0 && i < N ? list[i] : "?"; }

const char* stateName(State s) {
  static const char* const n[] = {"idle", "attack", "slip", "guard_hit", "hit", "shoved", "taunt", "winded", "ko", "down", "rise", "win",
    "shot", "stuff", "choke", "choke_out", "choke_finish", "clinch_in", "clinch", "clinch_out", "mount", "rest", "elbow", "buck", "save", "thrown", "getup", "tap", "release", "late", "ko_ground", "knee", "slam", "signature"};
  static_assert(sizeof n / sizeof *n == STATE_COUNT); return nameOf(n, s);
}
const char* moveName(Move m) {
  static const char* const n[] = {"nothing", "jab", "right", "paw", "hook", "wide_right", "overhand", "upper", "body_l", "body_r", "low_kick", "body_kick", "high_kick", "knee", "signature"};
  static_assert(sizeof n / sizeof *n == MOVE_COUNT); return nameOf(n, m);
}
const char* eventName(Ev e) {
  static const char* const n[] = {"bell", "round_end", "ten_seconds", "swing", "tell", "read", "hit", "block", "whiff", "slipped", "laugh", "winded", "shove",
    "shot", "land", "stuffed", "choke", "squeeze", "choke_out", "clinch", "clinch_out", "mount", "buck", "save", "thrown", "getup", "elbow", "tap", "let_go", "late", "ko", "choked", "peel",
    "combo", "heat", "signature", "down", "count", "rise", "break_up", "over"};
  static_assert(sizeof n / sizeof *n == E_OVER + 1); return nameOf(n, e);
}
const char* promptName(Prompt p) {
  static const char* const n[] = {"none", "circle", "jab", "guard", "listen", "slip", "shoot", "climb", "lean", "elbow", "let_go", "peel", "break", "sprawl", "buck", "get_up"};
  static_assert(sizeof n / sizeof *n == PROMPT_COUNT); return nameOf(n, p);
}
const char* resultName(Result r) {
  static const char* const n[] = {"none", "win_tap", "win_ko", "win_decision", "lose_ko", "lose_choke", "lose_decision"};
  static_assert(sizeof n / sizeof *n == R_LOSE_DECISION + 1); return nameOf(n, r);
}
const char* missName(Miss m) {
  static const char* const n[] = {"mailbox", "no_jab", "slip", "early_shot", "mount", "decision"};
  static_assert(sizeof n / sizeof *n == MISS_DECISION + 1); return nameOf(n, m);
}

}  // namespace fight
