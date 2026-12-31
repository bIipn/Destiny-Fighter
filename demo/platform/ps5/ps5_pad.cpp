// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_pad.h"
#include <cstdio>
#include "ps5_console.h"
#include "ps5_log.h"

namespace ps5 {
namespace {
ScePadColor gLight = {64, 40, 16, 255};
struct Slot {                                                                               // one per signed-in person
  int user = -1, handle = -1; bool connected = false; u32 quiet = 0;
  ScePadData now = {}; u32 held = 0, tapped = 0; double heard = -1;                         // held and tapped: buttons of the game
  ScePadColor light = gLight; bool lightSent = false; double lightNext = 0;
  ScePadVibration shake = {0, 0}; bool shakeSent = true; double shakeEnd = 0;
};
Slot gSlots[4]; int gActive = 0, gPlayer[2] = {-1, -1}; bool gStarted = false; double gNextLook = 0;

struct Map { u32 pad, btn; };
constexpr Map kButtons[] = {
  {PAD_CROSS, BTN_CROSS}, {PAD_CIRCLE, BTN_CIRCLE}, {PAD_SQUARE, BTN_SQUARE}, {PAD_TRIANGLE, BTN_TRIANGLE}, {PAD_L1, BTN_L1}, {PAD_R1, BTN_R1}, {PAD_L3, BTN_L3}, {PAD_R3, BTN_R3},
  {PAD_UP, BTN_UP}, {PAD_DOWN, BTN_DOWN}, {PAD_LEFT, BTN_LEFT}, {PAD_RIGHT, BTN_RIGHT}, {PAD_OPTIONS, BTN_OPTIONS}, {PAD_TOUCH, BTN_TOUCH},
};                                                                                          // the Create button belongs to the system; apps never see it

void openSlot(Slot& s, int user) {
  s = Slot(); s.user = user; s.handle = scePadOpen(user, 0, 0, nullptr);
  if (s.handle < 0) { int again = scePadGetHandle(user, 0, 0); if (again >= 0) s.handle = again; else { logf("controller: opening it for user %x failed (0x%08x)", unsigned(user), unsigned(s.handle)); return; } }
  int rc = scePadSetVibrationMode(s.handle, 2); logf("controller: ready for user %x%s", unsigned(user), rc ? ", without rumble" : "");
}
// People can sign in and out while we run, so the list is looked at again twice a second.
void lookForPeople() {
  int users[4] = {-1, -1, -1, -1}; if (sceUserServiceGetLoginUserIdList(users) != 0) users[0] = users[1] = users[2] = users[3] = -1;
  bool nobody = true; for (int u : users) nobody = nobody && u == -1;
  if (nobody && sceUserServiceGetForegroundUser(&users[0]) != 0) users[0] = -1;
  for (Slot& s : gSlots) { bool still = false; for (int u : users) still = still || (u != -1 && u == s.user); if (s.user != -1 && !still) { if (s.handle >= 0) scePadClose(s.handle); logf("controller: user %x left", unsigned(s.user)); s = Slot(); } }
  for (int u : users) {
    if (u == -1) continue;
    bool known = false; for (Slot& s : gSlots) known = known || (s.user == u && s.handle >= 0);
    if (!known) for (Slot& s : gSlots) if (s.user == -1 || (s.user == u && s.handle < 0)) { bool retry = s.user == u; if (retry && ++s.quiet % 20) break; openSlot(s, u); break; }
  }
}
void stick(u8 x, u8 y, float& ox, float& oy) {
  float fx = (float(x) - 127.5f) / 127.5f, fy = -(float(y) - 127.5f) / 127.5f, l = sqrtf(fx * fx + fy * fy);
  if (l < 0.18f) { ox = oy = 0; return; }                                                   // the same dead zone as on the PC
  float k = minf(1, (l - 0.18f) / 0.78f) / l; ox = fx * k; oy = fy * k;
}
bool busy(const Slot& s) {
  auto far = [](u8 v) { return v < 78 || v > 178; }; const ScePadData& d = s.now;
  return (d.buttons & ~u32(PAD_TAKEN)) || s.tapped || far(d.left.x) || far(d.left.y) || far(d.right.x) || far(d.right.y);
}
u32 buttonsOf(const ScePadData& d) {
  if (!d.connected || (d.buttons & PAD_TAKEN)) return ~0u;                                  // as if all were held: what is still down when the controller is ours again is no new press
  u32 b = 0; for (const Map& m : kButtons) if (d.buttons & m.pad) b |= m.btn;
  return b | (d.trigger.l2 > 127 ? u32(BTN_L2) : 0) | (d.trigger.r2 > 127 ? u32(BTN_R2) : 0);
}
// Everything a controller did since the last look, so that a quick press between two slow pictures still counts. This way of reading was tried on consoles by the makers of our app template;
// the other one, which only knows the present, by those of Quake II. They get in each other's way, so that one is only asked when the first has nothing to say.
bool look(Slot& s, double now) {
  static ScePadData past[64]; const int n = scePadRead(s.handle, past, 64); s.tapped = 0;
  auto take = [&](const ScePadData& d) { const u32 b = buttonsOf(d); if (b != ~0u) s.tapped |= b & ~s.held; s.held = b; s.now = d; };
  if (n > 0) { const bool backwards = past[0].timestamp > past[n - 1].timestamp; s.heard = now; for (int i = 0; i < n; i++) take(past[backwards ? n - 1 - i : i]); }
  else if (n < 0 || now - s.heard > 0.25) { ScePadData d = {}; if (scePadReadState(s.handle, &d) != 0) d.connected = 0; take(d); }      // silent for a quarter of a second: ask the other way
  return s.now.connected;
}
void sendExtras(Slot& s, double now) {
  if (!s.lightSent && now >= s.lightNext) { s.lightSent = true; s.lightNext = now + 0.03; scePadSetLightBar(s.handle, &s.light); }
  if (s.shakeEnd > 0 && now >= s.shakeEnd) { s.shakeEnd = 0; s.shake = {0, 0}; s.shakeSent = false; }
  if (!s.shakeSent) { s.shakeSent = true; scePadSetVibration(s.handle, &s.shake); }
}
// What the game gets to see. While the system menu is open, that is "not connected", so that the game can pause.
void give(const Slot& s, PadState& out) {
  out = PadState(); out.kind = PadKind::PlayStation; const ScePadData& d = s.now; if (!s.connected || (d.buttons & PAD_TAKEN)) return;
  out.connected = true; out.buttons = s.held; out.tapped = s.tapped;
  stick(d.left.x, d.left.y, out.lx, out.ly); stick(d.right.x, d.right.y, out.rx, out.ry); out.l2 = d.trigger.l2 / 255.0f; out.r2 = d.trigger.r2 / 255.0f;
}
Slot* whose(int player) { const int i = player < 0 ? gActive : player < 2 ? gPlayer[player] : -1; return i < 0 ? nullptr : &gSlots[i]; }
}

bool padStart() {
  if (gStarted) return true;
  int rc = sceUserServiceInitialize(nullptr); if (rc != 0 && rc != USER_ALREADY_STARTED) logf("controller: the user service answered 0x%08x", unsigned(rc));
  rc = scePadInit(); if (rc != 0) { logf("controller: starting the service failed (0x%08x)", unsigned(rc)); return false; }
  gStarted = true; lookForPeople(); return true;
}

void padRead(PadState& out) {
  out = PadState(); out.kind = PadKind::PlayStation; if (!gStarted) return;
  double now = seconds(); if (now >= gNextLook) { gNextLook = now + 0.5; lookForPeople(); }
  for (Slot& s : gSlots) {
    if (s.handle < 0) continue;
    const bool on = look(s, now); if (on != s.connected) { s.connected = on; logf("controller: %s (user %x)", on ? "connected" : "lost", unsigned(s.user)); if (on) { scePadSetVibrationMode(s.handle, 2); s.lightSent = s.shakeSent = false; } }
    if (on) sendExtras(s, now);
  }
  // The person who last pressed something plays.
  const Slot& a = gSlots[gActive]; if (!a.connected || !busy(a)) for (int i = 0; i < 4; i++) if (i != gActive && gSlots[i].connected && (!a.connected || busy(gSlots[i]))) { gActive = i; break; }
  give(gSlots[gActive], out);
}

// Two people, each with a user and a controller of their own. Whoever pressed something last becomes player one, and the next controller that is on belongs to player two.
// Both keep their place while their controller is away; it only goes to someone else if that person leaves, or if a third one presses a button meanwhile.
int padBoth(PadState out[2]) {
  int there = 0;
  for (int p = 0; p < 2; p++) {
    int& mine = gPlayer[p]; const int other = gPlayer[1 - p]; auto free = [&](int i) { return i != other && gSlots[i].connected; };
    if (mine < 0 || !gSlots[mine].connected) {
      const bool open = mine < 0 || gSlots[mine].user == -1; int next = open && !p && free(gActive) ? gActive : -1;
      for (int i = 0; i < 4 && next < 0; i++) if (free(i) && (open || busy(gSlots[i]))) next = i;
      if (next >= 0) { mine = next; logf("controller: user %x is player %d", unsigned(gSlots[mine].user), p + 1); }
    }
    if (mine >= 0) give(gSlots[mine], out[p]); else out[p] = PadState();
    there += out[p].connected;
  }
  return there;
}

bool padHolding(u32 buttons) { PadState p; gNextLook = 0; padRead(p); return (p.buttons & buttons) == buttons; }

void padRumble(float low, float high, int ms, int player) {
  Slot* s = whose(player); if (!s) return;
  ScePadVibration v = {u8(sat(low) * 255), u8(sat(high) * 255)}; if (ms <= 0) v = {0, 0};
  s->shakeEnd = v.large || v.small ? seconds() + ms * 0.001 : 0; if (v.large != s->shake.large || v.small != s->shake.small) { s->shake = v; s->shakeSent = false; }
}
void padLight(float r, float g, float b, int player) {
  ScePadColor c = {u8(sat(r) * 255), u8(sat(g) * 255), u8(sat(b) * 255), 255}; if (c.r < 14 && c.g < 14 && c.b < 14) c.r = 14;       // the console refuses a light that is fully off
  auto set = [&](Slot& s) { if (c.r != s.light.r || c.g != s.light.g || c.b != s.light.b) { s.light = c; s.lightSent = false; } };
  if (player < 0) { gLight = c; for (Slot& s : gSlots) set(s); } else if (Slot* s = whose(player)) set(*s);
}
void padStatus(char* out, size_t room) {
  int people = 0, pads = 0; for (Slot& s : gSlots) { people += s.user != -1; pads += s.connected; }
  snprintf(out, room, "%d signed in, %d connected", people, pads);
}
}
