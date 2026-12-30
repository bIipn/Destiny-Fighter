#include "game/bot.h"
#include <cstring>

namespace game {
using namespace fight;
Bot::Bot(const char* s, int seed) : r_(u32(seed) * 77 + 5) { if (!strcmp(s, "good")) react_ = 0.16f, sloppy_ = 0.02f; else if (!strcmp(s, "bad")) react_ = 0.42f, sloppy_ = 0.45f; else if (!strcmp(s, "shoots")) shoots_ = true; }

PadState Bot::play(Game& g, float dt) {
  PadState p; p.connected = true; p.kind = PadKind::PlayStation; t_ += dt; if (hold_ > 0) { hold_ -= dt; if (hold_ > 0) p.buttons |= held_; } auto stick = [&](vec3 w, float k = 1) { vec2 s = g.rig.toScreen(w); float l = length(s); if (l > 0.01f) { s = s * (k / l); p.lx = s.x; p.ly = s.y; } };
  if (g.mode != Mode::Fight) {
    wait_ += dt; bool press = false; if (g.mode == Mode::Title) press = g.modeT > 4.5f; else if (g.mode == Mode::Intro || g.mode == Mode::Won) press = skipScenes; else if (g.mode == Mode::Failed) press = g.modeT > 9; if (press && wait_ > 0.35f && hold_ <= 0) { wait_ = 0; p.buttons |= tap(BTN_CROSS); } return p;
  }
  const Fight& f = g.fight; const Fighter &me = f.f[0], &him = f.f[1]; if (f.phase != PH_FIGHT) return p;
  vec3 to = flat(him.pos - me.pos); float d = length(to); to = d > 0.01f ? to * (1 / d) : yawDir(me.yaw); vec3 right = cross(to, {0, 1, 0});
  bool big = him.state == S_ATTACK && (him.move == MV_WIDE_RIGHT || him.move == MV_HOOK); int key = big ? 1000 + him.move : f.prompt * 10 + f.promptDir + int(me.state) * 200; if (key != key_) { key_ = key; seen_ = 0; will_ = r_.f() > sloppy_; } seen_ += dt; bool ready = seen_ > react_; next_ -= dt;
  switch (f.prompt) {
    case PR_LET_GO: if (!will_ && sloppy_ > 0.4f && ready && next_ < 0) { next_ = 0.4f; p.buttons |= tap(BTN_SQUARE); } return p;
    case PR_PEEL: if (ready && next_ < 0) { next_ = 0.11f + 0.05f * r_.f(); p.buttons |= tap(BTN_CROSS); } return p;
    case PR_BREAK: if (ready) { stick(to * -1.0f); if (next_ < 0) { next_ = 0.3f; p.buttons |= tap(BTN_CROSS); } } return p;
    case PR_CLIMB: if (ready) stick(yawDir(f.anchorYaw)); return p;
    case PR_LEAN: if (ready && will_) stick(rotate(yawQuat(f.anchorYaw), {f.promptDir < 0 ? 1.0f : -1.0f, 0, 0})); return p;
    case PR_SHOOT: if (ready && will_ && next_ < 0) { next_ = 0.5f; p.buttons |= tap(BTN_CROSS); } return p;
    default: break;
  }
  if (together(me.state)) { if ((me.state == P_MOUNT || me.state == P_REST) && next_ < 0) { if (me.stamina < 0.18f) { next_ = 0.2f; p.buttons |= BTN_CROSS; } else { next_ = 0.62f + 0.35f * r_.f(); left_ = !left_; p.buttons |= tap(left_ ? BTN_SQUARE : BTN_TRIANGLE); } } return p; }
  if (shoots_ && d < 2.6f && next_ < 0) { next_ = 0.9f; p.buttons |= tap(BTN_CROSS); return p; }
  if (big || f.prompt == PR_SLIP) { bool late = him.state == S_ATTACK && him.hitFrame - him.frame < 16; if (ready && will_ && (late || f.prompt == PR_SLIP) && hold_ <= 0 && next_ < 0.4f) { next_ = 0.6f; p.buttons |= tap(BTN_CIRCLE); } return p; }
  if (f.prompt == PR_GUARD || (him.state == S_ATTACK && him.move == MV_PAW && will_)) p.buttons |= BTN_R2;
  float want = f.prompt == PR_JAB ? 1.35f : 1.62f; vec3 mv = right * circle_ + to * clampf((d - want) * 2.2f, -1, 1); if (length(flat(me.pos)) > 3.6f) mv = mv * 0.5f - normalize(flat(me.pos)) * 0.8f; stick(mv, f.prompt == PR_LISTEN ? 0.35f : 0.85f);
  if (next_ < 0 && me.stamina > 0.3f && d < 1.75f && him.state != S_ATTACK && f.prompt != PR_LISTEN) { float a = r_.f(); next_ = f.prompt == PR_JAB ? 0.7f : r_.range(0.9f, 1.9f); if (f.prompt == PR_JAB || a < 0.75f) p.buttons |= tap(BTN_SQUARE); else p.buttons |= tap(BTN_TRIANGLE); } if (r_.f() < 0.002f) circle_ = -circle_ * 0.8f; if (circle_ < 0 && r_.f() < 0.01f) circle_ = 1;
  return p;
}
}  // namespace game
