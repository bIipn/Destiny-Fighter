#include "game/hud_parts.h"

namespace game {
using namespace fight; using namespace ui;
namespace {
struct Row { Prompt p; const char* head; const char* sub; };
const Row kRows[] = {{PR_CIRCLE, "MOVE AROUND HIM", "Stay off his right hand"}, {PR_JAB, "JAB", "Stick him when he steps in"}, {PR_GUARD, "HANDS UP", ""}, {PR_LISTEN, "LISTEN", ""}, {PR_SLIP, "SLIP", ""}, {PR_SHOOT, "GO UNDER HIM", ""}, {PR_CLIMB, "CLIMB", "Get up on top of him"}, {PR_LEAN, "LEAN", "Don't let him roll you"}, {PR_ELBOW, "SHORT ELBOWS", ""}, {PR_LET_GO, "LET GO", ""}, {PR_PEEL, "PEEL HIS HANDS", ""}, {PR_BREAK, "BREAK IT", ""}};
}

int Menu::update(const PadState& p, u32 pressed, float dt, bool side) {
  if (p.tapX >= 0) for (size_t i = 0; i < box.size() && i < items.size(); i++) if (p.tapX > box[i].x && p.tapX < box[i].z && p.tapY > box[i].y && p.tapY < box[i].w) { at = int(i); aud::play2d("ui_pick"); return at; }
  int d = side ? (pressed & BTN_RIGHT ? 1 : pressed & BTN_LEFT ? -1 : 0) : (pressed & BTN_DOWN ? 1 : pressed & BTN_UP ? -1 : 0); float v = side ? p.lx : -p.ly; int s = v > 0.55f ? 1 : v < -0.55f ? -1 : 0;
  if (s && s == lastDir) { held += dt; if (held > 0.38f) { held -= 0.16f; d = s; } } else { if (s) d = s; held = 0; } lastDir = s;
  if (d && !items.empty()) { int n = int(items.size()); at = (at + d + n) % n; aud::play2d("ui_move"); }
  if (pressed & BTN_CROSS) { aud::play2d("ui_pick"); return at; } return -1;
}

void Hud::shade(float a) { glow(left() - 300, -500, right() - left() + 600, touch ? 575.0f : 555.0f, {0.01f, 0.01f, 0.015f, night * a}, touch ? 105.0f : 95.0f); }

// Who is winning, at a glance: how much each man has left before he goes down, with what the last blow took still showing for a moment, and under it his wind.
void Hud::bars(const Bout& f, float a, float dt, bool labels) {
  const float cx = W / 2, gap = 124, w = touch ? 500.0f : 450.0f, h = touch ? 27.0f : 21.0f, thin = touch ? 10.0f : 7.0f, y = 70, say = labels && f.round == 1 ? sat(9 - float(f.tick) / 60) : 0;
  for (int i = 0; i < 2; i++) {
    Bar& b = bar_[i]; const float hp = f.hp[i], wind = f.f[i].stamina; if (a < 0.02f) { b = {hp, hp, wind, 0, 0}; continue; }
    if (hp < b.hp) { if (hp < b.hp - 0.0015f) { b.jolt = minf(b.jolt + 0.30f + (b.hp - hp) * 6, 1); b.hold = 0.55f; } b.hp = hp; } else b.hp = minf(hp, b.hp + dt * 0.07f);        // it drops at once and creeps back
    if ((b.hold -= dt) < 0 || still) b.was += (b.hp - b.was) * (still ? 1 : damp(5, dt)); b.was = maxf(b.was, b.hp); b.jolt = maxf(b.jolt - dt * 3, 0); b.wind += (wind - b.wind) * damp(7, dt);
    const float x = (i ? cx + gap : cx - gap - w) + sinf(t_ * 75) * 5 * b.jolt * b.jolt, low = smoothstepf(0.32f, 0.16f, b.hp), beat = 0.5f + 0.5f * sinf(t_ * 9);
    vec4 c = b.hp > 0.42f ? mix4(AMBER, GREEN, sat((b.hp - 0.42f) / 0.22f)) : mix4(RED, AMBER, sat((b.hp - 0.16f) / 0.24f)); c = mix4(c, {1, 0.42f, 0.30f, 1}, low * beat * 0.7f); c = mix4(c, {1, 1, 1, 1}, b.jolt * 0.45f);
    auto fill = [&](float from, float to, float top, float tall, vec4 col, float r) { const float l = w * (to - from); if (l < 1) return; panel(i ? x + w * from : x + w * (1 - to), top, l, tall, col, minf(r, l / 2)); };                 // both run out toward the clock
    glow(x, y, w, h + thin + 8, {0, 0, 0, 0.30f * a}, 34); panel(x - 3, y - 3, w + 6, h + 6, {0.02f, 0.02f, 0.025f, 0.66f * a}, 7); outline(x - 3, y - 3, w + 6, h + 6, mix4({1, 1, 1, 0.26f * a}, {1, 0.30f, 0.20f, a}, maxf(low * beat, b.jolt * 0.6f)), 7);
    fill(0, b.was, y, h, A({0.98f, 0.95f, 0.88f, 1}, 0.90f * a), 4); fill(0, b.hp, y, h, A(c, a), 4); fill(0, b.hp, y + 2, h * 0.34f, {1, 1, 1, 0.13f * a}, 3); for (int k = 1; k < 4; k++) panel(x + w * 0.25f * float(k) - 1, y, 2, h, {0, 0, 0, 0.34f * a});
    const float y2 = y + h + 8; float gasp = b.wind < 0.22f ? 0.55f + 0.45f * sinf(t_ * 11) : 1; panel(x - 1, y2 - 1, w + 2, thin + 2, {0.02f, 0.02f, 0.025f, 0.55f * a}, 4); fill(0, sat(b.wind), y2, thin, A(PAPER, 0.80f * gasp * a), 3);
    text(BOLD, touch ? 42.0f : 30.0f, i ? x + w : x, y - 13, names[i].c_str(), A(PAPER, 0.95f * a), i ? RIGHT : LEFT, 3);
    if (say > 0) { const float z = touch ? 37.0f : 22.0f, lit = touch ? 0.80f : 0.62f; text(BOLD, z, i ? x : x + w, y - 13, "HEALTH", A(PAPER, lit * a * say), i ? LEFT : RIGHT, 3); text(BOLD, z, i ? x : x + w, y2 + thin + (touch ? 38.0f : 26.0f), "STAMINA", A(PAPER, lit * a * say), i ? LEFT : RIGHT, 3); }
  }
}

void Hud::fight(const Fight& f, const CameraRig& rig, float show, float dt) {
  const bool falling = f.f[0].state == S_KO || f.f[1].state == S_KO; barK_ += ((f.phase == PH_BREAK || (f.phase == PH_OVER && !falling) ? 0.0f : f.read > 0.35f ? 0.30f : 1.0f) - barK_) * (still ? 1 : damp(5, dt)); float a = barK_ * show;
  // ---- Lonnie's phone, and what each of them has left
  char s[32]; int sec = int(ceilf(maxf(f.clock, 0))); snprintf(s, sizeof s, "%d:%02d", sec / 60, sec % 60); bool late = f.clock < 10.5f && f.phase == PH_FIGHT; float cx = W / 2; shade(a); text(BOLD, 64, cx, 98, s, A(late ? mix4(AMBER, RED, 0.5f + 0.5f * sinf(t_ * 9)) : PAPER, a), CENTER, 1); snprintf(s, sizeof s, "ROUND %d", f.round); text(BOLD, touch ? 37.0f : 24.0f, cx, touch ? 142.0f : 130.0f, s, A(touch ? SOFT : DIM, a), CENTER, touch ? 2.0f : 5.0f);
  bars(f, a, dt);
  // ---- one instruction at a time
  bool on = f.prompt != PR_NONE; if (on && (f.prompt != last_ || f.promptDir != lastDir_)) { last_ = f.prompt; lastDir_ = f.promptDir; promptK_ = 0.45f; } promptK_ += ((on ? 1.0f : 0.0f) - promptK_) * (still ? 1 : damp(on ? 24 : 11, dt)); float k = waiting ? 0 : promptK_ * show; if (k < 0.02f || last_ == PR_NONE) return;
  const Row* row = nullptr; for (auto& r : kRows) if (r.p == last_) row = &r; if (!row) return;
  float y = 806, in = (1 - promptK_) * 26;
  if (last_ == PR_LISTEN) { float tr = 26 + 14 * promptK_; text(HEAD, 104, cx + tr / 2, 872, row->head, A(PAPER, k * (0.84f + 0.12f * sinf(t_ * 5))), CENTER, tr, 0.9f); const float z = touch ? 42.0f : 34.0f, w = 64 + width(BOLD, z, "when his back foot digs in"); button(BTN_CIRCLE, pad, cx - w / 2 + 24, 926, 50, k); text(BOLD, z, cx - w / 2 + 64, touch ? 941.0f : 938.0f, "when his back foot digs in", A(PAPER, 0.9f * k)); return; }
  if (last_ == PR_LET_GO) { text(HEAD, 128, cx + 12, 880, row->head, A(mix4(PAPER, RED, 0.35f + 0.35f * sinf(t_ * 8)), k), CENTER, 24, 0.9f); text(BOLD, touch ? 42.0f : 36.0f, cx, 940, "He's done. Hands off the buttons.", A(PAPER, 0.92f * k), CENTER); return; }
  Btn icon[2] = {Btn(0), Btn(0)}; vec2 st{}; bool stickOn = false; vec3 line = normalize(flat(f.f[TRUCK].pos - f.f[BOONE].pos)); vec3 br = cross(line, {0, 1, 0});
  switch (last_) { case PR_CIRCLE: stickOn = true; st = rig.toScreen(normalize(br + line * 0.15f)); break; case PR_JAB: icon[0] = BTN_SQUARE; break; case PR_GUARD: if (!touch) icon[0] = BTN_R2; break;      // on the glass the button is called Guard, and so is what he is asked for
    case PR_SLIP: icon[0] = BTN_CIRCLE; break; case PR_SHOOT: icon[0] = BTN_CROSS; break; case PR_CLIMB: stickOn = true; st = rig.toScreen(yawDir(f.anchorYaw)); break;
    case PR_LEAN: stickOn = true; st = rig.toScreen(rotate(yawQuat(f.anchorYaw), {f.promptDir < 0 ? 1.0f : -1.0f, 0, 0})); break; case PR_ELBOW: icon[0] = BTN_SQUARE; icon[1] = BTN_TRIANGLE; break; case PR_PEEL: icon[0] = BTN_CROSS; break; case PR_BREAK: stickOn = true; st = rig.toScreen(line * -1.0f); icon[0] = BTN_CROSS; break; default: break; }
  const char* head = touch && last_ == PR_GUARD ? "HOLD GUARD" : row->head; float size = 76, tw = width(HEAD, 66, head, 2), iw = 0; if (stickOn) iw += size * 1.7f; for (Btn b : icon) if (b) iw += size + 18; float x = cx - (iw + 18 + tw) / 2; y += in; const bool held = last_ == PR_PEEL || last_ == PR_BREAK; pull_ = maxf(pull_ - dt * 6, 0); float pulse = held ? 1.10f + 0.10f * sinf(t_ * 26) - 0.22f * pull_ : last_ == PR_SHOOT || last_ == PR_SLIP || last_ == PR_LEAN ? 1 + 0.07f * sinf(t_ * 14) : 1;
  if (held) y -= 34;
  const bool sub = row->sub[0] && f.promptAge > 20; if (sub && touch) { const float sw = width(BOLD, 42, row->sub); glow(cx - sw / 2, y + 38, sw, 40, {0, 0, 0, 0.42f * k}, 60); }
  glow(x - 10, y - 40, iw + tw + 38, 68, {0, 0, 0, 0.30f * k}, 80); if (stickOn) { stick(pad, x + size * 0.8f, y - 6, size * pulse, st, k); x += size * 1.7f; } for (Btn b : icon) if (b) { button(b, pad, x + size / 2, y - 6, size * pulse, k); x += size + 18; }
  text(HEAD, 66, x + 18, y + 17, head, A(PAPER, k), LEFT, 2, 0.9f); if (sub) text(BOLD, touch ? 42.0f : 30.0f, cx, y + (touch ? 72.0f : 66.0f), row->sub, A(touch ? PAPER : DIM, k), CENTER);
  // how far out of the hold he is: every press fills it, full is free
  out_ += (f.peel - out_) * damp(f.peel < out_ - 0.5f ? 60.0f : 20.0f, dt); if (!held) return;
  const float w = 600, h = 20, bx = cx - w / 2, by = y + 52; glow(bx, by, w, h, {0, 0, 0, 0.35f * k}, 40); panel(bx - 3, by - 3, w + 6, h + 6, {0, 0, 0, 0.62f * k}, 13); outline(bx - 3, by - 3, w + 6, h + 6, {1, 1, 1, 0.22f * k}, 13);
  if (out_ > 0.02f) panel(bx, by, maxf(w * sat(out_), h), h, A(mix4(mix4(AMBER, PAPER, out_), {1, 1, 1, 1}, pull_ * 0.7f), k), 10);
}

void Hud::talk(const Voice& v, bool film) {
  if (toastT_ > 0) { toastT_ -= step_; text(BOLD, touch ? 42.0f : 34.0f, W / 2, 210, toast_.c_str(), A(PAPER, sat(toastT_ * 2)), CENTER); }
  if (!subtitles) return;
  struct N { const char *id, *name; vec4 c; }; static const N names[] = {{"lonnie", "LONNIE", {0.98f, 0.76f, 0.36f, 1}}, {"boone", "BOONE", {0.95f, 0.93f, 0.88f, 1}}, {"truck", "TRUCK", {0.93f, 0.47f, 0.36f, 1}}, {"ofelia", "OFELIA", {0.50f, 0.82f, 0.74f, 1}}, {"wyatt", "WYATT", {0.60f, 0.76f, 0.95f, 1}}};
  bool named = false; for (auto& s : v.current()) for (auto& n : names) if (!strcmp(n.id, s.line->speaker)) named = true;
  float y = 1008; for (size_t i = v.current().size(); i-- > 0;) {
    auto& s = v.current()[i]; if (!s.line->text[0]) continue; if (called) { const char* g = s.line->group; bool big = false; for (const char* n : {"vs_name", "vs_versus", "vs_round", "vs_count"}) big |= !strcmp(g, n); if (big) continue; } const char* sp = s.line->speaker; const char* nm = nullptr; vec4 nc = DIM; for (auto& n : names) if (!strcmp(n.id, sp)) { nm = n.name; nc = n.c; } bool lot = !nm; if (lot && named) continue; float a = sat(s.t * 8) * sat((s.line->seconds + 0.05f - s.t) * 6);
    if (film) { if (lot) continue; text(BOLD, touch ? 36.0f : 24.0f, W / 2, touch ? 973.0f : 978.0f, nm, A(nc, a), CENTER, 4, 0); paragraph(TEXT, touch ? 45.0f : 35.0f, W / 2, touch ? 1019.0f : 1017.0f, 1560, s.line->text, A(PAPER, a), CENTER, 1.15f, 0); return; }
    float size = touch ? (lot ? 42.0f : 47.0f) : lot ? 29.0f : 38.0f, mw = touch ? 1000 : 1240, tw = width(TEXT, size, s.line->text), lines = maxf(ceilf(tw / mw * 1.04f), 1), h = lines * size * 1.24f, top = y - h + size; glow(W / 2 - minf(tw, mw) / 2, top - size - 14, minf(tw, mw), h + 14, {0, 0, 0, (touch ? 0.42f : 0.24f) * a}, 74);
    paragraph(TEXT, size, W / 2, top, mw, s.line->text, A(!lot ? PAPER : touch ? SOFT : DIM, a), CENTER, 1.24f, 0.9f); if (nm) text(BOLD, touch ? 37.0f : 25.0f, W / 2, top - size - 4, nm, A(nc, a), CENTER, 3); y = top - size - (nm ? 46 : 14);
  }
}

void Hud::title(const Menu& m, const std::vector<std::string>& notes, float t, float a) {
  const float k = ease((t - 0.6f) / 1.6f) * a, x = left() + 150, lamp = 0.85f + 0.15f * noise1(t * 3, 5); glow(left() - 200, 120, 1050, 1000, {0, 0, 0, 0.46f * k}, 300); glow(x + 20, 250, 720, 260, {1.0f, 0.86f, 0.62f, 0.09f * k * lamp}, 150);
  text(HEAD, 208, x - 6, 356, "DESTINY", A(PAPER, k), LEFT, 3, 0.8f); text(HEAD, 208, x - 6, 536, "FIGHTER", A(PAPER, k), LEFT, 3, 0.8f); panel(x + 4, 572, 250 * ease((t - 1.0f) / 1.0f), 6, A(AMBER, k), 3);
  const float y0 = touch ? 700.0f : 690.0f, step = touch ? minf(122, (1020 - y0) / maxf(float(m.items.size()) - 1, 1)) : 104.0f;
  for (size_t i = 0; i < m.items.size(); i++) {
    const float in = ease((t - 1.5f - 0.12f * float(i)) / 0.6f) * a, y = y0 + float(i) * step; const bool on = int(i) == m.at, lit = on || touch; const float tw = width(BOLD, 62, m.items[i].c_str(), 3); spot(m, i, x - 70, y - 66, x + 860, y + step - 66);
    if (on && !touch) panel(x - 32, y - 45, 8, 52, A(AMBER, in), 4); text(BOLD, 62, x + 4, y, m.items[i].c_str(), A(lit ? PAPER : DIM, in), LEFT, 3); if (i < notes.size()) text(TEXT, touch ? 42.0f : 30.0f, x + 4 + tw + 30, y - 3, notes[i].c_str(), A(touch ? SOFT : DIM, in * (lit ? 0.95f : 0.55f)));
  }
}
void Hud::place(const char* a, const char* b, float t) { const float k = ease(t / 0.8f) * ease((4.6f - t) / 0.8f), x = left() + 150, z = touch ? 54.0f : 46.0f; if (touch) glow(x - 40, 800, maxf(width(TEXT, 44, b), width(BOLD, z, a, 4)) + 80, 120, {0, 0, 0, 0.50f * k}, 120); text(BOLD, z, x, touch ? 846.0f : 850.0f, a, A(PAPER, k), LEFT, 4); text(TEXT, touch ? 44.0f : 30.0f, x, touch ? 905.0f : 896.0f, b, A(touch ? PAPER : DIM, k)); }
void Hud::skipHint(float a) { if (a < 0.02f) return; if (touch) { text(BOLD, 42, right() - 190, 80, "TAP AGAIN TO SKIP", A(PAPER, 0.9f * a), RIGHT, 2); return; } float x = right() - 96 - width(BOLD, 28, "SKIP"); button(BTN_CROSS, pad, x - 34 - (pad == PadKind::Keyboard ? 20 : 0), 60, 42, a * 0.85f); text(BOLD, 28, x, 70, "SKIP", A(PAPER, 0.85f * a), LEFT, 2); }
void Hud::hint(const char* s, float a) { text(BOLD, 40, W / 2, 890, s, A(PAPER, a), CENTER, 1); }

static void holdUp(const Menu& m, bool touch, float a, const char* head) {
  fade({0.01f, 0.011f, 0.014f, 0.76f * a}); const float n = float(m.items.size()), x = left() + 200, y0 = touch ? 284.0f : n > 7 ? 380.0f : 420.0f, step = minf(touch ? 128.0f : 74.0f, ((touch ? 1034 : 1010) - y0) / maxf(n - 1, 1)); text(HEAD, 110, x, touch ? 176.0f : n > 7 ? 265.0f : 300.0f, head, A(PAPER, a), LEFT, 2); for (size_t i = 0; i < m.items.size(); i++) { bool on = int(i) == m.at || touch; float y = y0 + float(i) * step; std::string s = m.items[i]; if (int(i) == m.at && !touch) panel(x - 34, y - 40, 7, 50, A(AMBER, a), 3); if (touch) panel(x - 4, y + step * 0.34f - 8, 640, 2, {1, 1, 1, 0.13f * a}, 1); text(BOLD, touch ? 54.0f : 50.0f, x, y, s.c_str(), A(on ? PAPER : DIM, a), LEFT, 1); spot(m, i, x - 70, y - step * 0.66f, x + 660, y + step * 0.34f); }
}
void Hud::settings(const Menu& m, const char* speed, float a) { holdUp(m, touch, a, "SETTINGS"); text(TEXT, touch ? 38.0f : 24.0f, left() + 200, 1046, speed, A(DIM, a * 0.8f)); }
void Hud::pause(const Menu& m, const char* speed, float a, const fight::Style* const* moves) {
  holdUp(m, touch, a, "HOLD UP"); if (moves) { moveList(moves, a); text(TEXT, touch ? 38.0f : 24.0f, touch ? 960.0f : 1010.0f, touch ? 1046.0f : 1040.0f, speed, A(DIM, a * 0.8f)); return; }
  struct Line { Btn b; const char* up; const char* down; }; const Line keys[] = {{BTN_SQUARE, "Jab", "Left elbow"}, {BTN_TRIANGLE, "Right hand", "Right elbow"}, {BTN_CIRCLE, "Slip", ""}, {BTN_CROSS, touch ? "Takedown" : "Shoot the double-leg", "Stay heavy and rest"}, {BTN_R2, touch ? "Hold it: hands up" : "Guard (hold)", ""}};
  const float cx = touch ? 960.0f : 1010.0f, two = touch ? 570.0f : 470.0f, big = touch ? 41.0f : 32.0f, small = touch ? 40.0f : 26.0f;
  text(BOLD, small, cx + 110, 290, "ON YOUR FEET", A(AMBER, a), LEFT, 3); text(BOLD, small, cx + two, 290, "ON TOP OF HIM", A(AMBER, a), LEFT, 3); stick(pad, cx, 352, 58, {}, a); text(TEXT, big, cx + 110, 364, "Move and circle", A(PAPER, a)); text(TEXT, big, cx + two, 364, "Lean against his bucks", A(PAPER, a));
  for (int i = 0; i < 5; i++) {
    const float y = 440 + float(i) * 76; const bool pill = touch && keys[i].b == BTN_R2;      // a phone has no R2: there it says what the button on the glass says
    if (pill) { panel(cx - 66, y - 38, 150, 52, {0.08f, 0.083f, 0.094f, a}, 14); outline(cx - 66, y - 38, 150, 52, {1, 1, 1, 0.24f * a}, 14); text(BOLD, 38, cx + 9, y + 1, "GUARD", A(PAPER, a), CENTER, 1, 0); } else button(keys[i].b, pad, cx, y - 12, 54, a);
    text(TEXT, big, cx + 110, y, keys[i].up, A(PAPER, a)); text(TEXT, big, cx + two, y, keys[i].down, A(PAPER, a));
  }
  text(TEXT, touch ? 42.0f : 30.0f, cx, 850, "When he taps, let go. Press nothing.", A(touch ? SOFT : DIM, a)); text(TEXT, touch ? 38.0f : 24.0f, cx, 938, speed, A(DIM, a * 0.8f));
}

void Hud::corner(const Menu& m, float a, float leftS) {
  if (a < 0.01f) return; struct Card { const char *head, *quote, *does; }; const Card c[3] = {{"STICK HIM AND MOVE", "Arms like a cattle gate. Stick the gate in his beard.", "Sharper jab, quicker feet"}, {"MAKE HIM MISS, THEN SHOOT", "He's got to be swinging when you go.", "The Read lasts longer"}, {"GET ON TOP AND STAY THERE", "Man that big can't breathe on his back.", "Takedowns cost less stamina"}};
  const float big = touch ? 1.2f : 1.0f, w = 500 * big, h = touch ? 312.0f : 226.0f, g = touch ? 24.0f : 34.0f, x0 = W / 2 - (w * 3 + g * 2) / 2, y = (touch ? 640.0f : 700.0f) + (1 - a) * 50; text(BOLD, touch ? 42.0f : 30.0f, W / 2, y - 34, "WHAT'S THE PLAN?", A(AMBER, a), CENTER, 6);
  for (int i = 0; i < 3; i++) {
    const bool on = i == m.at && !touch, lit = on || touch; const float x = x0 + float(i) * (w + g), l = on ? -12.0f : 0; spot(m, size_t(i), x, y - 16, x + w, y + h + 14); panel(x, y + l, w, h, {0.035f, 0.036f, 0.042f, (lit ? 0.94f : 0.74f) * a}, 10); if (lit) outline(x, y + l, w, h, A(on ? AMBER : DIM, on ? a : 0.55f * a), 10);
    text(HEAD, 40 * big, x + 30, y + l + 58 * big, c[i].head, A(lit ? PAPER : DIM, a), LEFT, 0, 0); paragraph(TEXT, touch ? 41.0f : 27.0f, x + 30, y + l + 104 * big, w - 60, c[i].quote, A(lit ? PAPER : DIM, 0.9f * a), LEFT, 1.24f, 0); text(BOLD, touch ? 41.0f : 27.0f, x + 30, y + l + h - 28, c[i].does, A(lit ? AMBER : DIM, a), LEFT, 0, 0);
  }
  float bw = 420; panel(W / 2 - bw / 2, y + h + 32, bw, 5, {1, 1, 1, 0.16f * a}, 2); panel(W / 2 - bw / 2 * sat(leftS), y + h + 32, bw * sat(leftS), 5, A(AMBER, a), 2);
}

void Hud::failed(const Menu& m, const char* why, const char* tip, float t) {
  fade({0.012f, 0.004f, 0.004f, 0.80f * ease(t / 0.8f)}); float k = ease((t - 0.3f) / 0.6f), x = W / 2; text(HEAD, 190, x + 4, 430, "MISSION FAILED", A(RED, k), CENTER, 8 + 10 * (1 - k), 0.8f); text(BOLD, 40, x, 500, why, A(PAPER, ease((t - 0.8f) / 0.6f)), CENTER, 1); if (tip[0]) paragraph(TEXT, touch ? 40.0f : 32.0f, x, 566, 1200, tip, A(AMBER, ease((t - 1.4f) / 0.6f)), CENTER);
  float a = ease((t - 1.2f) / 0.6f); for (size_t i = 0; i < m.items.size(); i++) { bool on = int(i) == m.at || touch; float step = touch ? 94.0f : 68.0f, y = (touch ? 690.0f : 720.0f) + float(i) * step; spot(m, i, x - 420, y - step * 0.64f, x + 420, y + step * 0.34f); if (on && !touch) { float w = width(BOLD, 46, m.items[i].c_str(), 1); panel(x - w / 2 - 34, y - 34, 7, 44, A(AMBER, a), 3); } text(BOLD, 46, x, y, m.items[i].c_str(), A(on ? PAPER : DIM, a), CENTER, 1); }
}

void Hud::phone(float t) {   // somebody's phone video of an earlier fight
  float w = 610, x0 = W / 2 - w / 2, x1 = W / 2 + w / 2; panel(left() - 40, -20, x0 - left() + 40, H + 40, {0.01f, 0.01f, 0.012f, 1}, 0); panel(x1, -20, right() - x1 + 40, H + 40, {0.01f, 0.01f, 0.012f, 1}, 0); outline(x0 - 4, -20, w + 8, H + 40, {0.2f, 0.2f, 0.22f, 1}, 4);
  if (fmodf(t, 1.0f) < 0.6f) panel(x0 + 34, 60, 20, 20, {0.9f, 0.12f, 0.08f, 0.9f}, 10); char s[24]; int c = int(t * 30); snprintf(s, sizeof s, "0:%02d.%02d", c / 30, c % 30); text(BOLD, touch ? 40.0f : 34.0f, x0 + 66, 82, s, A(PAPER, 0.85f)); text(BOLD, touch ? 40.0f : 30.0f, x1 - 34, 82, "0.3x", A(PAPER, 0.85f), RIGHT);
}
void Hud::ending(const Fight& f, int losses, const Menu& m, float t) {
  fade({0.008f, 0.009f, 0.012f, 0.62f * ease(t / 1.2f)}); float x = left() + 150, k = ease((t - 0.4f) / 1.0f); text(BOLD, touch ? 42.0f : 32.0f, x + 6, 230, "DESTINY FIGHTER", A(AMBER, k), LEFT, 9); text(HEAD, 170, x - 4, 380, "HEADLIGHTS", A(PAPER, k), LEFT, 2); text(TEXT, touch ? 42.0f : 34.0f, x + 6, touch ? 444.0f : 440.0f, "Everybody works for Strother. For now.", A(touch ? SOFT : DIM, ease((t - 1.0f) / 1.0f)));
  char v[7][64]; const Stats& s = f.stats; const char* how = f.result == R_WIN_TAP ? (f.late ? "Tap, and one after it" : "Tap") : f.result == R_WIN_KO ? "Knockout" : "Ofelia's call"; snprintf(v[0], 64, "%s, round %d", how, f.round); snprintf(v[1], 64, "%d of %d", s.jabsLanded, s.jabs); snprintf(v[2], 64, "%d of %d", s.rightsLanded, s.rights); snprintf(v[3], 64, "%d heard, %d missed", s.tellsHeard, s.tellsMissed); snprintf(v[4], 64, "%d of %d", s.takedowns, s.shots); snprintf(v[5], 64, "%d", s.elbows); snprintf(v[6], 64, losses == 0 ? "First try" : losses == 1 ? "1 loss first" : "%d losses first", losses); const char* n[7] = {"Finish", "Jabs landed", "Right hands landed", "His back foot", "Takedowns", "Elbows", "How it went"};
  for (int i = 0; i < 7; i++) { float a = ease((t - 1.4f - float(i) * 0.16f) / 0.5f), y = 560 + float(i) * (touch ? 64.0f : 52.0f); text(TEXT, touch ? 40.0f : 32.0f, x + 6, y, n[i], A(DIM, a)); text(BOLD, touch ? 45.0f : 36.0f, x + (touch ? 490.0f : 400.0f), y, v[i], A(PAPER, a)); }
  struct Goal { bool done; const char* what; }; const Goal goals[3] = {{f.round == 1 && f.result != R_WIN_DECISION, "Finish him in round one"}, {s.shots > 0 && s.takedowns == s.shots, "Never get stuffed"}, {f.result == R_WIN_TAP && !f.late, "Let go when he taps"}}; float gx = right() - 150;
  text(BOLD, touch ? 42.0f : 28.0f, gx, touch ? 440.0f : 510.0f, "SIDE BETS", A(AMBER, ease((t - 2.2f) / 0.5f)), RIGHT, 5); for (int i = 0; i < 3; i++) { float a = ease((t - 2.4f - float(i) * 0.22f) / 0.4f), y = touch ? 504.0f + float(i) * 62 : 566 + float(i) * 54; vec4 c = goals[i].done ? PAPER : DIM; text(BOLD, touch ? 42.0f : 34.0f, gx - 44, y, goals[i].what, A(c, a), RIGHT); outline(gx - 26, y - 24, 24, 24, A(goals[i].done ? AMBER : DIM, a), 12); if (goals[i].done) panel(gx - 21, y - 19, 14, 14, A(AMBER, a), 7); }
  float a = ease((t - 2.9f) / 0.6f); for (size_t i = 0; i < m.items.size(); i++) { bool on = int(i) == m.at || touch; float step = touch ? 90.0f : 66.0f, y = (touch ? 968.0f : 926.0f) + (float(i) - float(m.items.size()) + 1) * step, rx = right() - 150; spot(m, i, rx - 620, y - step * 0.64f, rx + 60, y + step * 0.34f); text(BOLD, 48, rx, y, m.items[i].c_str(), A(on ? PAPER : DIM, a), RIGHT, 1); if (on && !touch) panel(rx + 18, y - 36, 7, 46, A(AMBER, a), 3); }
}
}  // namespace game
