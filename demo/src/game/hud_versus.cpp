// The screens of Versus: picking a fighter, face to face, the fight for two players, and who won.
#include "game/hud_parts.h"
#include "game/roster.h"

namespace game {
using namespace fight; using namespace ui;
namespace {
float mid() { return (left() + right()) * 0.5f; }
// What a player can do about it, in as few words as there are.
struct Row { Prompt p; const char* head; Btn icon; bool mash; };
const Row kRows[] = {{PR_PEEL, "PULL FREE", BTN_CROSS, true}, {PR_BREAK, "BREAK IT", BTN_CIRCLE, true}, {PR_SPRAWL, "SPRAWL", BTN_CROSS, false}, {PR_BUCK, "THROW HIM OFF", BTN_CROSS, true}, {PR_GET_UP, "GET UP", BTN_CROSS, true}, {PR_LEAN, "LEAN", Btn(0), false}, {PR_ELBOW, "HIT HIM", BTN_SQUARE, false}, {PR_SLIP, "SLIP", BTN_CIRCLE, false}, {PR_GUARD, "HANDS UP", BTN_R2, false}, {PR_LET_GO, "LET GO", Btn(0), false}};
const char* kNumbers[] = {"", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"};
// Where the words about a fighter go: on a TV, and on a phone, where small print cannot be read and there are no buttons to show.
struct Sheet { float tag, tagY, name, nameY, room, kind, kindY, size, sizeY, stat, statY, step, bar, long_, thick, about, aboutY, wide; };
const Sheet kFar{28, 150, 100, 246, 500, 36, 296, 28, 338, 23, 398, 38, 158, 210, 8, 29, 624, 440}, kNear{42, 122, 112, 226, 540, 47, 284, 42, 336, 41, 404, 50, 222, 200, 14, 42, 668, 540};
struct Hand { Btn b; const char* word; };
Hand handOf(Move m) { switch (m) { case MV_JAB: case MV_HOOK: case MV_BODY_L: return {BTN_SQUARE, m == MV_JAB ? "" : m == MV_HOOK ? "at him" : "low"}; case MV_LOW_KICK: case MV_HIGH_KICK: case MV_BODY_KICK: return {BTN_R1, m == MV_LOW_KICK ? "" : m == MV_HIGH_KICK ? "at him" : "low"}; default: return {BTN_TRIANGLE, m == MV_RIGHT ? "" : m == MV_OVERHAND ? "at him" : m == MV_UPPER ? "slip" : "low"}; } }
}

// ---------------------------------------------------------------- picking a fighter
void Hud::fighters(const FighterScreen& s, float t, float a) {
  if (a < 0.01f) return; const float L = left(), R = right(), cx = mid();
  // ---- shade where the words go, so that they read on any light
  glow(L - 160, 40, 640, 780, {0, 0, 0, 0.66f * a}, 230); glow(R - 480, 40, 640, 780, {0, 0, 0, 0.66f * a}, 230); glow(cx - 520, -120, 1040, 270, {0, 0, 0, 0.62f * a}, 130);
  // ---- the pictures, all in one row
  std::vector<int> who; for (int i = 0; i < kRosterSize; i++) if (available(i)) who.push_back(i);
  const float n = float(who.size()), gap = 10, w = minf(150.0f, (R - L - 112 - gap * (n - 1)) / maxf(n, 1)), h = w * 1.24f, x0 = cx - (w * n + gap * (n - 1)) * 0.5f, y0 = H - 46 - h, in = (1 - ease(t * 2.2f)) * 60; tiles.assign(size_t(kRosterSize), {-1, -1, -1, -1});
  glow(x0 - 30, y0 - 10, w * n + gap * (n - 1) + 60, h + 60, {0, 0, 0, 0.55f * a}, 90);
  for (size_t k = 0; k < who.size(); k++) {
    const int i = who[k]; const float x = x0 + float(k) * (w + gap); bool on[2] = {s.side[0].at == i, s.side[1].at == i}; const bool lit = on[0] || on[1]; const float up = lit ? 12.0f : 0.0f, y = y0 - up + in; tiles[size_t(i)] = onPage(x - gap * 0.5f, y0 - 16, x + w + gap * 0.5f, H);
    char p[64]; snprintf(p, sizeof p, "ui/%s.jpg", kRoster[i].id); const GLuint im = image(p); panel(x, y, w, h, {0.05f, 0.052f, 0.060f, 0.92f * a}, 9); if (im) picture(im, x, y, w, h, {1, 1, 1, (lit ? 1.0f : 0.62f) * a}, 9); else { const float z = fit(HEAD, 40, kRoster[i].name, w - 14); text(HEAD, z, x + w * 0.5f, y + h * 0.56f, kRoster[i].name, A(lit ? PAPER : DIM, a), CENTER, 0, 0); }
    if (!lit) { outline(x, y, w, h, {1, 1, 1, 0.12f * a}, 9); continue; }
    for (int q = 1; q >= 0; q--) if (on[q]) { const float o = on[0] && on[1] && q ? 6.0f : 2.0f; const Picker& P = s.side[q]; const float beat = P.ready ? 1.0f : 0.72f + 0.28f * sinf(t_ * 6); outline(x - o, y - o, w + 2 * o, h + 2 * o, A(mine(q), a * beat), 9 + o); const char* tag = P.here ? (q ? "2" : "1") : "CPU"; const float tz = touch ? 36.0f : 22.0f, tw = width(BOLD, tz, tag) + 18, tx = q ? x + w - tw : x; panel(tx, y - tz - 6, tw, tz + 6, A(mine(q), a), 6); text(BOLD, tz, tx + tw * 0.5f, y - 7, tag, {0.05f, 0.05f, 0.06f, a}, CENTER, 0, 0); }
  }
  if (moreComing()) { const char* dots[4] = {"", ".", "..", "..."}; char m[48]; snprintf(m, sizeof m, "More fighters are on their way%s", dots[int(t_ * 2.5f) & 3]); const float z = touch ? 38.0f : 26.0f; text(TEXT, z, cx - width(TEXT, z, "More fighters are on their way") * 0.5f, H - 10, m, A(touch ? SOFT : DIM, a)); }
  // ---- who they are
  for (int q = 0; q < 2; q++) {
    const Picker& P = s.side[q]; if (P.at < 0) continue; const Entry& e = kRoster[P.at]; const vec4 c = mine(q); const float x = q ? R - 76 : L + 76, sg = q ? -1.0f : 1.0f; const Align al = q ? RIGHT : LEFT; const bool idle = !s.two && s.turn != q && !P.ready; const float k = a * (!idle ? 1.0f : touch ? 0.90f : 0.72f); const vec4& dim = touch ? SOFT : DIM;
    const Sheet& z = touch ? kNear : kFar; const char* tag = P.here ? (q ? "PLAYER 2" : touch ? "YOU" : "PLAYER 1") : "COMPUTER"; text(BOLD, z.tag, x, z.tagY, tag, A(c, k), al, 5); if (P.ready) { const float tw = width(BOLD, z.tag, tag, 5) + 26; text(BOLD, z.tag, x + sg * tw, z.tagY, "READY", A(GREEN, k), al, 5); }
    const std::string& name = nameOf(P.at); text(HEAD, fit(HEAD, z.name, name.c_str(), z.room, 1), x, z.nameY, name.c_str(), A(PAPER, k), al, 1, 0.8f); text(BOLD, z.kind, x, z.kindY, e.kind, A(c, k), al, 1); text(TEXT, z.size, x, z.sizeY, e.size, A(dim, k), al);
    for (int j = 0; j < STATS; j++) { const float y = z.statY + float(j) * z.step, bw = z.long_, bx = q ? x - z.bar - bw : x + z.bar, v = statOf(P.at, j) * ease(P.shown * 3 - 0.12f * float(j)), by = y - z.stat * 0.35f - z.thick * 0.5f - 1; text(BOLD, z.stat, x, y, kStatNames[j], A(dim, k), al, 1); panel(bx, by, bw, z.thick, {1, 1, 1, 0.14f * k}, z.thick * 0.5f); if (v > 0.03f) panel(q ? bx + bw * (1 - v) : bx, by, bw * v, z.thick, A(mix4(c, PAPER, 0.25f), k), z.thick * 0.5f); }
    paragraph(TEXT, z.about, x, z.aboutY, z.wide, e.about, A(PAPER, 0.92f * k), al, 1.24f); const fight::Style& st = kStyles[maxf(float(styleIndex(e.id)), 0.0f) > 0 ? styleIndex(e.id) : 0];
    if (touch) { text(BOLD, 47, x, 794, st.sig.name, A(c, k), al, 1); continue; }
    button(BTN_L1, pad, x + sg * 30, 738, 46, k); text(BOLD, 34, x + sg * 72, 734, st.sig.name, A(c, k), al, 1); paragraph(TEXT, 25, x + sg * 72, 768, 380, e.special, A(DIM, k), al, 1.2f);
  }
  // ---- the top: what to do, and two things to choose
  text(BOLD, touch ? 42.0f : 34.0f, cx + 4, touch ? 80.0f : 84.0f, s.two ? "CHOOSE YOUR FIGHTERS" : s.turn ? "NOW PICK HIM SOMEBODY TO FIGHT" : "CHOOSE YOUR FIGHTER", A(PAPER, a), CENTER, 6);
  static const char* const lights[3] = {"Night", "Sunset", "Day"}; static const char* const levels[3] = {"Computer: easy", "Computer: normal", "Computer: hard"}; const char* word[2] = {lights[s.light < 0 || s.light > 2 ? 0 : s.light], levels[s.level < 0 || s.level > 2 ? 1 : s.level]}; const Btn key[2] = {BTN_TRIANGLE, BTN_SQUARE}; const int chipsOn = s.two ? 1 : 2; const float z = touch ? 42.0f : 27.0f, icon = touch ? 0.0f : 46.0f;
  float total = 0; for (int i = 0; i < chipsOn; i++) total += icon + width(BOLD, z, word[i]) + 44 + (i ? 18 : 0); float x = cx - total * 0.5f; chips[0] = chips[1] = {-1, -1, -1, -1};
  for (int i = 0; i < chipsOn; i++) { const float cw = icon + width(BOLD, z, word[i]) + 44, ch = touch ? 84.0f : 50.0f, cy = touch ? 112.0f : 116.0f; panel(x, cy, cw, ch, {0.05f, 0.052f, 0.060f, 0.72f * a}, ch * 0.5f); outline(x, cy, cw, ch, {1, 1, 1, 0.20f * a}, ch * 0.5f); if (!touch) button(key[i], pad, x + 34, cy + ch * 0.5f, 34, a); text(BOLD, z, x + icon + 22, cy + ch * 0.5f + z * 0.34f, word[i], A(PAPER, a), LEFT, 0, 0); chips[i] = onPage(x, cy - 14, x + cw, cy + ch + 14); x += cw + 18; }
  // ---- the bottom of the middle: the next thing to press
  go = {-1, -1, -1, -1}; const float gy = y0 - 104; if (!touch) glow(cx - 260, gy - 40, 520, 84, {0, 0, 0, 0.42f * a}, 90); const bool all = s.side[0].ready && s.side[1].ready;
  if (all) return; if (touch) { const char* b = s.turn ? "FIGHT" : "PICK"; const float bw = 330, bh = 92; panel(cx - bw / 2, gy - 58, bw, bh, A(mine(s.turn), 0.95f * a), bh / 2); text(HEAD, 54, cx, gy + 7, b, {0.05f, 0.05f, 0.06f, a}, CENTER, 3, 0); go = onPage(cx - bw / 2, gy - 74, cx + bw / 2, gy + 46); return; }
  const bool wait = s.two && (s.side[0].ready || s.side[1].ready); const char* say = wait ? (s.side[0].ready ? "WAITING FOR PLAYER 2" : "WAITING FOR PLAYER 1") : "PICK"; const float tw = width(BOLD, 34, say, 3) + (wait ? 0.0f : 62.0f), px = cx - tw * 0.5f; if (!wait) button(BTN_CROSS, pad, px + 22, gy - 12, 46, a); text(BOLD, 34, px + (wait ? 0.0f : 62.0f), gy, say, A(PAPER, a * (wait ? 0.7f + 0.3f * sinf(t_ * 4) : 1)), LEFT, 3);
  if (!s.two && !s.turn) text(TEXT, 26, cx, gy + 38, "A second controller can join: press a button on it", A(DIM, a), CENTER); else if (!wait) { const char* back = "Back"; const float w2 = width(TEXT, 26, back) + 40; button(BTN_CIRCLE, pad, cx - w2 * 0.5f + 12, gy + 30, 30, 0.8f * a); text(TEXT, 26, cx - w2 * 0.5f + 40, gy + 39, back, A(DIM, a), LEFT); }
}

// ---------------------------------------------------------------- face to face
void Hud::faceOff(const int who[2], float t, float a) {
  const float L = left(), R = right(), cx = mid(); glow(L - 100, 760, R - L + 200, 420, {0, 0, 0, 0.62f * a}, 200);
  for (int q = 0; q < 2; q++) { const float in = ease((t - 0.10f - 0.25f * float(q)) / 0.45f), x = q ? R - 90 + (1 - in) * 260 : L + 90 - (1 - in) * 260, room = (R - L) * 0.5f - 210; const std::string& n = nameOf(who[q]); const Align al = q ? RIGHT : LEFT; const float z = fit(HEAD, 170, n.c_str(), room, 1); text(HEAD, z, x, 930, n.c_str(), A(PAPER, in * a), al, 1, 0.9f); text(BOLD, touch ? 48.0f : 40.0f, x, touch ? 996.0f : 992.0f, kRoster[who[q]].kind, A(mine(q), in * a), al, 2); }
  const float k = ease((t - 0.45f) / 0.25f), z = 150 + 120 * (1 - k); text(HEAD, z, cx, 940, "VS", A(AMBER, k * a), CENTER, 2, 0.9f);
  if (touch) return;      // his buttons have their names on them already
  // the buttons in one row, for whoever has just been handed a controller
  struct Key { Btn b; const char* word; }; static const Key keys[] = {{BTN_SQUARE, "Left"}, {BTN_TRIANGLE, "Right"}, {BTN_R1, "Kick"}, {BTN_CROSS, "Takedown"}, {BTN_CIRCLE, "Slip"}, {BTN_R2, "Guard"}, {BTN_L1, "Signature"}}; const float show = ease((t - 0.55f) / 0.35f) * a, size = 44, gap = 40; float room = -gap;
  for (auto& q : keys) room += size + 14 + width(BOLD, 29, q.word, 1) + gap;
  glow(L - 100, -120, R - L + 200, 330, {0, 0, 0, 0.60f * show}, 200); float x = cx - room * 0.5f; for (auto& q : keys) { button(q.b, pad, x + size * 0.5f, 84, size, show); text(BOLD, 29, x + size + 14, 94, q.word, A(PAPER, show), LEFT, 1); x += size + 14 + width(BOLD, 29, q.word, 1) + gap; }
}

// ---------------------------------------------------------------- the fight
void Hud::heat(const Versus& f, float a, float dt) {
  const float cx = W / 2, gap = 124, w = touch ? 500.0f : 450.0f, y = 70 + (touch ? 27.0f + 8 + 10 : 21.0f + 8 + 7) + 9, h = touch ? 12.0f : 9.0f;
  for (int i = 0; i < 2; i++) {
    const float x = i ? cx + gap : cx - gap - w; heat_[i] += (f.heat[i] - heat_[i]) * (still ? 1 : damp(9, dt)); const bool hot = f.heat[i] >= 1; const float beat = 0.6f + 0.4f * sinf(t_ * 8), v = sat(heat_[i]); const vec4 c = mine(i);
    panel(x - 1, y - 1, w + 2, h + 2, {0.02f, 0.02f, 0.025f, 0.55f * a}, 4); if (v > 0.01f) { const float l = w * v; panel(i ? x : x + w - l, y, l, h, A(hot ? mix4(c, {1, 1, 1, 1}, 0.45f * beat) : mix4(c, {0.35f, 0.33f, 0.30f, 1}, 0.30f), a), 3); }
    if (hot) { glow(x, y - 2, w, h + 4, A(c, 0.30f * beat * a), 26); const float ix = i ? x + w - 26 : x + 26; if (!touch) button(BTN_L1, pad, ix, y + 44, 44 + 3 * beat, a); text(BOLD, touch ? 44.0f : 32.0f, i ? x + w - (touch ? 0.0f : 62.0f) : x + (touch ? 0.0f : 62.0f), y + 55, f.style[i]->sig.name, A(mix4(c, {1, 1, 1, 1}, 0.35f * beat), a), i ? RIGHT : LEFT, 1); }
    else if (f.round == 1) { const float say = sat(9 - float(f.tick) / 60); if (say > 0) text(BOLD, touch ? 37.0f : 22.0f, i ? x + w : x, y + h + (touch ? 37.0f : 26.0f), touch ? "SPECIAL MOVE" : "SIGNATURE MOVE", A(c, (touch ? 0.95f : 0.80f) * say * a), i ? RIGHT : LEFT, 3); }
    // knocked down so often; three is all there is. And the rounds he has won, by the clock
    for (int d = 0; d < 3; d++) { const float q = 13, px = i ? x + w - q - float(d) * 20 : x + float(d) * 20, py = hot ? y + 78 : y + 24; if (d < f.downs[i]) panel(px, py, q, q, A(RED, a), 3); else if (f.downs[i]) outline(px, py, q, q, {1, 1, 1, 0.28f * a}, 3); }
    for (int r = 0; r < f.points[i]; r++) panel(i ? cx + 88 + float(r) * 18 : cx - 100 - float(r) * 18, 114, 12, 12, A(c, a), 6);
  }
}

void Hud::match(const Versus& f, const CameraRig& rig, const bool human[2], float show, float dt) {
  const bool over = f.phase == PH_OVER; barK_ += ((f.phase == PH_BREAK || over ? 0.0f : 1.0f) - barK_) * (still ? 1 : damp(5, dt)); const float a = barK_ * show, cx = W / 2, L = left(), R = right(); char s[32]; const int sec = int(ceilf(maxf(f.clock, 0))); snprintf(s, sizeof s, "%d:%02d", sec / 60, sec % 60); const bool late = f.clock < 10.5f && f.phase == PH_FIGHT;
  shade(a); text(BOLD, 64, cx, 98, s, A(late ? mix4(AMBER, RED, 0.5f + 0.5f * sinf(t_ * 9)) : PAPER, a), CENTER, 1); snprintf(s, sizeof s, "ROUND %d", f.round); text(BOLD, touch ? 37.0f : 24.0f, cx, touch ? 142.0f : 130.0f, s, A(touch ? SOFT : DIM, a), CENTER, touch ? 2.0f : 5.0f); bars(f, a, dt, false); heat(f, a, dt);
  // ---- one thing at a time for each of them, on his own side
  for (int i = 0; i < 2; i++) {
    Ask& q = ask_[i]; const bool on = human[i] && f.prompt[i] != PR_NONE && f.phase == PH_FIGHT; if (on && (q.p != f.prompt[i] || q.dir != f.promptDir[i])) { q.p = f.prompt[i]; q.dir = f.promptDir[i]; q.k = 0.45f; } q.k += ((on ? 1.0f : 0.0f) - q.k) * (still ? 1 : damp(on ? 24 : 11, dt)); const float k = waiting ? 0 : q.k * show; if (k < 0.02f) continue;
    const Row* row = nullptr; for (auto& r : kRows) if (r.p == q.p) row = &r; if (!row) continue; const bool named = touch && row->icon == BTN_R2; const char* head = named ? "HOLD GUARD" : row->head; const Btn key = named ? Btn(0) : row->icon;      // on the glass that button is called Guard
    const float x = human[0] && human[1] ? (i ? R - (R - L) * 0.21f : L + (R - L) * 0.21f) : cx, y = (touch ? 700.0f : 880.0f) + (1 - q.k) * 24, z = 58, icon = 66, beat = row->mash ? 1.10f + 0.10f * sinf(t_ * 26) : 1 + 0.06f * sinf(t_ * 12), tw = width(HEAD, z, head, 2), iw = (key ? icon + 16 : 0) + (q.p == PR_LEAN ? icon * 1.6f : 0); float px = x - (iw + tw) * 0.5f;
    glow(px - 10, y - 46, iw + tw + 20, 60, {0, 0, 0, 0.34f * k}, 80); if (q.p == PR_LEAN) { stick(pad, px + icon * 0.7f, y - 18, icon * beat, rig.toScreen(rotate(yawQuat(f.anchorYaw), {q.dir < 0 ? 1.0f : -1.0f, 0, 0})), k); px += icon * 1.6f; } if (key) { button(key, pad, px + icon * 0.5f, y - 18, icon * beat, k); px += icon + 16; }
    text(HEAD, z, px, y, head, A(mix4(PAPER, mine(i), 0.25f), k), LEFT, 2, 0.9f);
    if (row->mash && (q.p == PR_PEEL || q.p == PR_BREAK || q.p == PR_GET_UP)) { const float v = q.p == PR_GET_UP ? f.up : f.peel, bw = 380, bh = 16, bx = x - bw / 2, by = y + 24; q.fill += (v - q.fill) * damp(v < q.fill - 0.5f ? 60.0f : 20.0f, dt); panel(bx - 3, by - 3, bw + 6, bh + 6, {0, 0, 0, 0.62f * k}, 11); outline(bx - 3, by - 3, bw + 6, bh + 6, {1, 1, 1, 0.22f * k}, 11); if (q.fill > 0.03f) panel(bx, by, maxf(bw * sat(q.fill), bh), bh, A(mix4(mine(i), PAPER, q.fill * 0.6f), k), 8); }
  }
  // ---- a whole combination, by its name
  for (int i = 0; i < 2; i++) if (chainT_[i] > 0) { const float in = ease((1.9f - chainT_[i]) / 0.14f), k = waiting ? 0 : in * sat(chainT_[i] * 3) * show, x = (i ? cx + 124 + (touch ? 500 : 450) : cx - 124 - (touch ? 500 : 450)) + (i ? 1 : -1) * (1 - in) * 120; text(HEAD, 62, x, 262, chain_[i].c_str(), A(mine(i), k), i ? RIGHT : LEFT, 2, 0.9f); }
  // ---- the count
  if (f.count != count_) { count_ = f.count; countT_ = 0; } if (f.count > 0 && f.phase == PH_FIGHT && (f.f[0].state == S_DOWN || f.f[1].state == S_DOWN)) { const float in = still ? 1 : ease(countT_ / 0.12f), z = 300 + 130 * (1 - in), k = show * (1 - 0.55f * sat((countT_ - 0.55f) / 0.45f)); snprintf(s, sizeof s, "%d", f.count); text(HEAD, z, cx, 520, s, A(f.count > 7 ? mix4(PAPER, RED, 0.7f) : PAPER, k), CENTER, 0, 0.9f); if (f.count <= 10) text(BOLD, touch ? 44.0f : 34.0f, cx, touch ? 580.0f : 572.0f, kNumbers[f.count], A(touch ? SOFT : DIM, k), CENTER, 8); }
  // ---- the big words
  if (callT_ > 0) { const float t = callFor_ - callT_, in = still ? 1 : ease(t / 0.14f), k = in * sat(callT_ * 4) * show, z = 190 + 90 * (1 - in); const vec4 c = callSide_ < 0 ? PAPER : mix4(mine(callSide_), PAPER, 0.35f); text(HEAD, fit(HEAD, z, call_.c_str(), (R - L) - 240, 5), cx, 486, call_.c_str(), A(c, k), CENTER, 5 + 14 * (1 - in), 0.9f); if (!callSmall_.empty()) text(BOLD, touch ? 46.0f : 40.0f, cx, touch ? 552.0f : 548.0f, callSmall_.c_str(), A(PAPER, k), CENTER, 3); }
}
void Hud::call(const char* big, const char* small, float s, int side) { call_ = big; callSmall_ = small; callT_ = callFor_ = s; callSide_ = side; }

void Hud::roundOver(const Versus& f, const int wins[2], float t, float a) {
  const float k = ease((t - 0.5f) / 0.4f) * a, cx = mid(); if (k < 0.01f) return; (void)wins; char s[48]; snprintf(s, sizeof s, "ROUND %d", f.round); text(BOLD, 40, cx, 380, s, A(AMBER, k), CENTER, 8); const int d = f.points[0] - f.points[1];
  for (int i = 0; i < 2; i++) { const float x = i ? cx + 60 : cx - 60; text(HEAD, fit(HEAD, 92, names[i].c_str(), 620, 1), x, 490, names[i].c_str(), A((i ? d < 0 : d > 0) || !d ? PAPER : DIM, k), i ? LEFT : RIGHT, 1); for (int r = 0; r < maxf(float(f.card.rounds / 2 + 1), 1); r++) { const float px = i ? x + float(r) * 40 : x - 26 - float(r) * 40; if (r < f.points[i]) panel(px, 522, 26, 26, A(mine(i), k), 13); else outline(px, 522, 26, 26, {1, 1, 1, 0.35f * k}, 13); } }
  panel(cx - 1.5f, 420, 3, 128, {1, 1, 1, 0.25f * k}, 1);
}

// ---------------------------------------------------------------- who won
void Hud::result(const Versus& f, const Menu& m, const int score[2], float t) {
  const float L = left(), R = right(), x = L + 110, k = ease((t - 0.35f) / 0.6f); glow(L - 200, -60, 1150, H + 120, {0, 0, 0, 0.66f * ease(t / 0.8f)}, 300); const int w = f.winner; char s[64];
  if (w < 0) text(HEAD, 170, x - 4, 300, "A DRAW", A(PAPER, k), LEFT, 2, 0.8f); else { text(HEAD, fit(HEAD, 170, names[w].c_str(), 900, 2), x - 4, 246, names[w].c_str(), A(mine(w), k), LEFT, 2, 0.8f); text(HEAD, 92, x - 2, 336, "WINS", A(PAPER, ease((t - 0.6f) / 0.5f)), LEFT, 3, 0.8f); }
  static const char* const how[] = {"", "Knockout", "Three knockdowns", "Tapped out", "Choked out", "On points", "Nobody could split them"}; if (f.ending == END_DECISION || f.ending == END_DRAW) snprintf(s, sizeof s, "%s", how[f.ending]); else snprintf(s, sizeof s, "%s, round %d", how[f.ending < 7 ? f.ending : 0], f.round); text(BOLD, 40, x, w < 0 ? 356 : 392, s, A(DIM, ease((t - 0.8f) / 0.5f)), LEFT, 1);
  // ---- the numbers, side by side
  const float big = touch ? 1.26f : 1.0f, c0 = x + 470 * big, c1 = x + 660 * big, top = touch ? 468.0f : 480.0f; for (int i = 0; i < 2; i++) { const float z = fit(BOLD, touch ? 42.0f : 28.0f, names[i].c_str(), touch ? 224.0f : 176.0f, 1); text(BOLD, z, i ? c1 : c0, top, names[i].c_str(), A(mine(i), ease((t - 1.0f) / 0.4f)), CENTER, 1); }
  const char* label[6] = {"Punches landed", "Kicks landed", "Takedowns", "Made him miss", "Knockdowns", "Combinations"};
  for (int j = 0; j < 6; j++) { const float in = ease((t - 1.1f - 0.08f * float(j)) / 0.35f), y = top + (54 + float(j) * 46) * big; text(TEXT, touch ? 41.0f : 30.0f, x, y, label[j], A(touch ? SOFT : DIM, in)); int v[2]; for (int i = 0; i < 2; i++) { const Tally& T = f.tally[i]; const int all[6] = {T.landed - T.kicksLanded, T.kicksLanded, T.takedowns, T.slips, T.downs, T.combos}; v[i] = all[j] < 0 ? 0 : all[j]; } for (int i = 0; i < 2; i++) { snprintf(s, sizeof s, "%d", v[i]); text(BOLD, 34 * big, i ? c1 : c0, y, s, A(v[i] >= v[1 - i] ? PAPER : DIM, in), CENTER); } }
  // ---- how it stands between the two of them, and what next
  const float in = ease((t - 1.5f) / 0.5f), rx = R - 110; if (score[0] + score[1] > 0) { text(BOLD, touch ? 42.0f : 28.0f, rx, 120, "TONIGHT", A(touch ? SOFT : DIM, in), RIGHT, 5); snprintf(s, sizeof s, "%d", score[1]); float px = rx; text(HEAD, 84, px, 210, s, A(mine(1), in), RIGHT); px -= width(HEAD, 84, s) + 26; text(HEAD, 60, px, 203, "-", A(DIM, in), RIGHT); px -= width(HEAD, 60, "-") + 26; snprintf(s, sizeof s, "%d", score[0]); text(HEAD, 84, px, 210, s, A(mine(0), in), RIGHT); }
  glow(rx - 400, 700, 900, 480, {0, 0, 0, 0.62f * in}, 200);      // the choices stand on bright ground: wet gravel and headlights
  for (size_t i = 0; i < m.items.size(); i++) { const bool on = int(i) == m.at || touch; const float step = touch ? 98.0f : 72.0f, y = (touch ? 960.0f : 980.0f) + (float(i) - float(m.items.size()) + 1) * step; spot(m, i, rx - 620, y - step * 0.66f, rx + 60, y + step * 0.34f); text(BOLD, 52, rx, y, m.items[i].c_str(), A(on ? PAPER : DIM, in), RIGHT, 1); if (int(i) == m.at && !touch) panel(rx + 20, y - 39, 7, 48, A(AMBER, in), 3); }
}

// ---------------------------------------------------------------- while the game waits: what every button does, and both fighters' own combinations
void Hud::moveList(const fight::Style* const* s, float a) {
  if (touch) {
    const float room = (right() - 60 - 960) * 0.5f; const char* tips[3][2] = {{"Stick at him:", "hook, overhand, high kick"}, {"Stick down:", "low, to the body"}, {"Slip first:", "your next punch counts for more"}};
    for (int i = 0; i < 3; i++) { const float y = 176 + float(i) * 50; text(BOLD, 42, 960, y, tips[i][0], A(PAPER, a)); text(TEXT, 40, 1210, y, tips[i][1], A(SOFT, a)); }
    for (int i = 0; i < 2; i++) {
      const float cx = 960 + float(i) * room; float cy = 388; text(BOLD, fit(BOLD, 42, names[i].c_str(), room - 60, 3), cx, cy, names[i].c_str(), A(mine(i), a), LEFT, 3); cy += 74;
      for (const Combo& c : s[i]->combo) { if (!c.name || c.n < 1) continue; text(BOLD, 42, cx, cy, c.name, A(PAPER, a)); float px = cx; for (int j = 0; j < c.n; j++) { const Hand h = handOf(c.move[j]); if (h.b == BTN_R1) { const float kw = width(BOLD, 37, "KICK") + 24; panel(px, cy + 26, kw, 44, {0.08f, 0.083f, 0.094f, a}, 12); outline(px, cy + 26, kw, 44, {1, 1, 1, 0.24f * a}, 12); text(BOLD, 37, px + kw * 0.5f, cy + 61, "KICK", A(PAPER, a), CENTER, 0, 0); px += kw + 10; } else { button(h.b, pad, px + 24, cy + 48, 48, a); px += 58; }
        if (h.word[0]) { text(BOLD, 39, px - 2, cy + 61, h.word, A(SOFT, a)); px += width(BOLD, 39, h.word) + 12; } } cy += 142; }
    }
    return;
  }
  const float x = 930, x2 = 1240; struct Line { Btn b; const char *plain, *more; }; const Line keys[] = {{BTN_SQUARE, "Left hand", "Stick at him: hook"}, {BTN_TRIANGLE, "Right hand", "Stick at him: overhand. After a slip: uppercut"}, {BTN_R1, "Kick", "Stick at him: high"}, {BTN_L2, "Hold: go low", "Any of the three, to the body"}, {BTN_CROSS, "Take him down", "Close up: grab him. When he shoots: sprawl"}, {BTN_CIRCLE, "Slip", "Then your next punch counts for more"}, {BTN_R2, "Guard (hold)", ""}, {BTN_L1, "Signature move", "When the bar is full"}};
  float y = 150; text(BOLD, 26, x - 26, 92, "THE BUTTONS", A(AMBER, a), LEFT, 3); for (auto& k : keys) { button(k.b, pad, x, y - 10, 44, a); text(BOLD, 29, x + 52, y, k.plain, A(PAPER, a)); text(TEXT, 26, x2 + 60, y, k.more, A(DIM, a)); y += 51; }
  for (int i = 0; i < 2; i++) { const float cx = i ? 1400.0f : 904.0f; float cy = 620; text(BOLD, 26, cx, cy, names[i].c_str(), A(mine(i), a), LEFT, 3); cy += 50; for (const Combo& c : s[i]->combo) { if (!c.name || c.n < 1) continue; text(BOLD, 27, cx, cy, c.name, A(PAPER, a)); float px = cx + 14; const float iy = cy + 32; for (int j = 0; j < c.n; j++) { const Hand h = handOf(c.move[j]); button(h.b, pad, px + 12, iy, 32, a); px += 40; if (h.word[0]) { text(TEXT, 21, px - 6, iy + 8, h.word, A(DIM, a)); px += width(TEXT, 21, h.word) + 8; } } cy += 88; } }
}
}  // namespace game
