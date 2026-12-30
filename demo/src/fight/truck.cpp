// Truck's mind. He is slow, enormous and honest about it: walk forward, paw to find the range, dig the back foot in, throw the big one.
#include "fight/tuning.h"

namespace fight {

// How close he likes to be before he throws each one.
static constexpr float RANGE[MOVE_COUNT] = {1.30f, 0, 0, 1.44f, 1.32f, 1.48f};

void Fight::think() {
  Fighter& t = f[TRUCK]; const Fighter& b = f[BOONE];
  walk = {}; if (sinceWide < NEVER) sinceWide++;
  anger = clampf(anger + DT * (stillFor > 1 ? 0.25f : -0.03f), 0, 1);
  int* const timers[] = {&shrug, &open, &windedWait, &laughWait}; for (int* n : timers) if (*n > 0) --*n;
  if (lesson == L_CAUGHT) { catchHim(); return; }
  if (t.state != S_IDLE) return;
  if (plant > 0) { if (--plant == 0) dig(); return; }                   // he stands still for a moment before the foot digs in, and that is a tell too

  const float d = gap(), off = bearing(TRUCK); const bool facing = fabsf(off) < (round == 3 ? 0.50f : 0.40f);
  if (wait > 0) wait--;
  if (planFor > 0 && --planFor == 0) plan = T_STALK;
  far = d > 2.0f ? far + 1 : 0;
  if (leash == HANDS_OFF) { walkTo(1.45f, SPEED_STALK); return; }

  // Two hard minutes and there is nothing left in the tank.
  if (leash == OFF_LEASH && t.stamina < 0.09f && windedWait == 0 && d > 1.1f) { enter(TRUCK, S_WINDED, WINDED); emit(E_WINDED, TRUCK, 1); windedWait = 900; pickNext(); return; }

  // A man who won't come near gets chased.
  if (leash == OFF_LEASH && plan == T_STALK && far > 210) { plan = T_CHARGE; planFor = 85; next = MV_WIDE_RIGHT; wait = 0; }

  switch (plan) {
    case T_CHARGE: walkTo(1.30f, SPEED_CHARGE); if (d < 1.62f && facing) { plan = T_STALK; loadUp(); } return;
    case T_BREATHE: if (d > 1.7f || wait > 0) return; break;
    case T_LEAN:
      walkTo(0.80f, 1.25f);
      if (d < 1.02f && facing && (b.state == S_IDLE || b.state == S_GUARD_HIT || b.state == S_HIT)) {
        const vec3 to = normalize(flat(t.pos - b.pos)); anchorYaw = yawOf(to); anchor = b.pos + to * ((d - 0.95f) * 0.6f);
        tie(P_CLINCH_IN, F_CLINCH_IN); emit(E_CLINCH, TRUCK, 0.4f); pickNext();
      }
      return;
    default: walkTo(RANGE[next], SPEED_STALK * (round == 3 ? 1.08f : 1)); break;
  }

  // Close enough, facing him, and Boone has had a fair chance to get his feet back under him.
  if (wait > 0 || !facing || d > RANGE[next] + 0.14f) return;
  if (freeIn() > (next == MV_WIDE_RIGHT ? 18 : 4)) return;
  if (next == MV_WIDE_RIGHT) loadUp(); else swing(next, BLOW[next].hit + (t.stamina < 0.25f ? 3 : 0));
}

// He walks where he is facing, so a man who circles close leaves him turning on the spot.
void Fight::walkTo(float distance, float speed) {
  const Fighter& t = f[TRUCK]; const float d = gap();
  if (d > distance) walk = yawDir(t.yaw) * (speed * pace(TRUCK) * clampf(cosf(bearing(TRUCK)), 0.15f, 1) * sat((d - distance) / 0.25f + 0.35f));
  else if (d < distance - 0.45f) walk = yawDir(t.yaw) * -0.35f;
  const float r = length(t.pos); if (r < 3.8f) return;                  // he keeps out of the crowd
  const vec3 out = t.pos * (1 / r); const float v = dot(walk, out); if (v > 0) walk -= out * (v * sat((r - 3.8f) / 0.3f));
}

// What next? A paw or two, then the big one. Later on the left hook joins in, for men who only ever circle one way.
void Fight::pickNext() {
  const Fighter &b = f[BOONE], &t = f[TRUCK]; const float tired = 1 - smoothstepf(GASSED, 0.45f, t.stamina);
  const float to = yawOf(t.pos - b.pos); const float right = -dot(b.vel, vec3{cosf(to), 0, -sinf(to)});      // how fast Boone is circling to his right
  float paw = round == 1 ? 0.66f : round == 2 ? 0.48f : 0.24f, wide = (round == 1 ? 0.18f : round == 2 ? 0.20f : 0.55f) * (0.4f + float(sinceWide) / 400) + 0.45f * anger, hook = round == 1 ? 0 : 0.22f;
  if (b.guard) wide += 0.20f;
  if (round > 1 && right > 0.8f) hook += 0.14f;
  if (widesInARow >= 2) wide *= 0.15f;
  if (pawsInARow >= 2) paw *= 0.2f;
  if (leash == PAWS_ONLY) wide = hook = 0;
  const float r = rng.f() * (paw + wide + hook);
  next = r < paw ? MV_PAW : r < paw + wide ? MV_WIDE_RIGHT : MV_HOOK;
  wait = int(rng.range(round == 1 ? 62.f : round == 2 ? 50.f : 34.f, round == 1 ? 120.f : round == 2 ? 104.f : 84.f) * (1 + 0.3f * tired));
  plan = T_STALK; planFor = 0;
  if (leash != OFF_LEASH) return;
  if (round > 1 && rng.f() < 0.13f + 0.12f * tired) { plan = T_LEAN; planFor = 130; }
  else if (tired > 0.4f && rng.f() < 0.30f) { plan = T_BREATHE; planFor = int(rng.range(50, 110)); }
}

void Fight::swing(Move m, int windup) {
  Fighter& t = f[TRUCK]; const Blow& w = BLOW[m];
  enter(TRUCK, S_ATTACK, windup + w.afterMiss); t.move = m; t.hitFrame = windup; stepLeft[TRUCK] = sure ? 1.1f : w.step; spend(TRUCK, w.cost * (setup.truckTired ? 1.4f : 1));
  if (m == MV_WIDE_RIGHT) { sinceWide = 0; anger *= 0.35f; }
  widesInARow = m == MV_WIDE_RIGHT ? widesInARow + 1 : 0; pawsInARow = m == MV_PAW ? pawsInARow + 1 : 0;
  const bool measured = m == MV_PAW && leash == OFF_LEASH && rng.f() < 0.18f + 0.08f * float(round);
  pickNext();
  if (measured) { next = MV_WIDE_RIGHT; wait = int(rng.range(6, 18)); plan = T_STALK; }       // the paw was only finding the range
}

// He means it now. The crowd drops away, a little less each time, and he plants his feet.
void Fight::loadUp() {
  const bool lessonRead = lesson == L_READ; const int k = lessonRead ? 0 : reads < 3 ? reads : 3; if (!lessonRead) reads++;
  float depth = lessonRead ? maxf(0.6f, 1 - 0.2f * float(lessonTries)) : READ_DEPTH[k]; const bool longer = advice == C_MAKE_HIM_MISS;
  if (longer) depth = minf(1, depth + 0.2f);
  tellPower = lessonRead ? 1.0f : TELL_POWER[k]; plant = (lessonRead ? 20 : 8) + (longer ? 6 : 0);
  readGoal = depth; emit(E_READ, TRUCK, depth);
}

// The back foot digs in, the left hand drifts down to his chest, and here it comes.
void Fight::dig() {
  const Fighter& t = f[TRUCK]; const float tired = 1 - smoothstepf(GASSED, 0.45f, t.stamina);
  int windup = lesson == L_READ ? 42 : round == 3 ? 36 : round == 2 ? 38 : 40; windup += int(5 * tired);
  if (advice == C_MAKE_HIM_MISS) windup += 8;
  if (setup.truckTired) windup += 3;
  swing(MV_WIDE_RIGHT, windup); tellIsOut = true; emit(E_TELL, TRUCK, tellPower, 0, MV_WIDE_RIGHT, t.pos - yawDir(t.yaw) * 0.35f);
}

// Under a man he bucks every 2.5 to 4 seconds. // The longer a fresh man is held down, the harder he works to get up.
int Fight::nextBuck() { return int(rng.range(165, 215) * lerpf(1.25f, 1.0f, strength(TRUCK)) - 14 * strength(TRUCK) * minf(float(bucks), 4)); }
int Fight::leanWindow() const { return LEAN_WINDOW - int(strength(TRUCK) * minf(float(LEAN_WINDOW - LEAN_LEAST), 3.0f * float(bucks - 1))); }

}  // namespace fight
