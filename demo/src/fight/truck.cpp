// Truck's mind. He is slow, enormous and honest about it: walk forward, paw to find the range, dig the back foot in, throw the big one.
#include "fight/tuning.h"

namespace fight {

void Fight::think() {
  Fighter& t = f[TRUCK]; const Fighter& b = f[BOONE];
  walk = {};
  anger = clampf(anger + DT * (stillFor > 1 ? 0.25f : -0.03f), 0, 1);
  due -= DT * (1 + DUE_ANGRY * anger + (b.guard ? DUE_GUARD : 0));
  int* const timers[] = {&shrug, &open, &windedWait}; for (int* n : timers) if (*n > 0) --*n;
  if (lesson == L_CAUGHT) { catchHim(); return; }
  if (t.state != S_IDLE) return;
  if (plant > 0) { if (--plant == 0) dig(); return; }                   // he stands still for a moment before the foot digs in, and that is a tell too

  const float d = gap(), off = bearing(TRUCK); const bool facing = fabsf(off) < (round == 3 ? 0.50f : 0.40f);
  if (wait > 0) wait--;
  if (planFor > 0 && --planFor == 0) plan = T_STALK;
  lull++;
  if (leash == HANDS_OFF) { walkTo(1.45f, SPEED_STALK * lerpf(1, 2.2f, sat((float(lessonFor) - 200) / 200))); return; }               // keep away for long and he comes faster

  // Two hard minutes and there is nothing left in the tank.
  if (leash == OFF_LEASH && t.stamina < 0.09f && windedWait == 0 && d > 1.1f) { enter(TRUCK, S_WINDED, WINDED); emit(E_WINDED, TRUCK, 1); windedWait = 900; pickNext(); return; }

  // Nothing has happened for a while. A man who won't come near gets laughed at, and then run down.
  if (plan == T_STALK && lull > LULL) {
    lull = LULL - 50;
    if (!dared && t.stamina > 0.35f && leash == OFF_LEASH) { dared = true; laugh(); return; }
    dared = false; plan = T_CHARGE; planFor = 130;
  }

  // It's time: whatever he had in mind, he wants to throw the big one now.
  if (leash == OFF_LEASH && due <= 0 && plan != T_LEAN && next != MV_WIDE_RIGHT) { next = MV_WIDE_RIGHT; wait = wait < 20 ? wait : 20; }

  switch (plan) {
    case T_CHARGE: {
      const Move m = leash != OFF_LEASH ? MV_PAW : clock > ROUND_SECONDS - 7 ? MV_HOOK : MV_WIDE_RIGHT;       // straight from the bell he comes out swinging, but not the big one yet
      walkTo(1.20f, SPEED_CHARGE); if (d > RANGE[m] + 0.12f || !facing) return;
      plan = T_STALK; if (m == MV_WIDE_RIGHT) loadUp(); else swing(m, BLOW[m].hit);
      return;
    }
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

// He walks where he is facing, so a man who circles close leaves him turning on the spot. He never walks far off his line, or a runner would have him chasing his own tail.
void Fight::walkTo(float distance, float speed) {
  const Fighter& t = f[TRUCK]; const float d = gap();
  if (d > distance) walk = yawDir(t.yaw) * (speed * pace(TRUCK) * sat((cosf(bearing(TRUCK)) - 0.55f) / 0.35f) * sat((d - distance) / 0.25f + 0.35f));
  else if (d < distance - 0.45f) walk = yawDir(t.yaw) * -0.35f;
  const float r = length(t.pos); if (r < 3.8f) return;                  // he keeps out of the crowd
  const vec3 out = t.pos * (1 / r); const float v = dot(walk, out); if (v > 0) walk -= out * (v * sat((r - 3.8f) / 0.3f));
}

// What next? Paws to find the range, and later on the left hook, for men who only ever circle one way. The big right comes when it is due.
void Fight::pickNext() {
  const Fighter &b = f[BOONE], &t = f[TRUCK]; const int r = round - 1; const float tired = 1 - smoothstepf(GASSED, 0.45f, t.stamina);
  const float right = dot(b.vel, rightOf(yawOf(t.pos - b.pos)));        // how fast Boone is circling to his right
  next = leash == OFF_LEASH && rng.f() < HOOKS[r] + (r && right > 0.8f ? 0.2f : 0) ? MV_HOOK : MV_PAW;
  wait = int(HZ * rng.range(WAIT[r][0], WAIT[r][1]) * (1 + 0.3f * tired)); plan = T_STALK; planFor = 0;
  if (leash != OFF_LEASH) return;
  if (r && rng.f() < 0.13f + 0.12f * tired) { plan = T_LEAN; planFor = 130; }
  else if (tired > 0.4f && rng.f() < 0.30f) { plan = T_BREATHE; planFor = int(rng.range(50, 110)); }
}

void Fight::swing(Move m, int windup) {
  Fighter& t = f[TRUCK]; const Blow& w = BLOW[m];
  enter(TRUCK, S_ATTACK, windup + w.afterMiss); t.move = m; lull = 0; t.hitFrame = windup; stepLeft[TRUCK] = sure ? 1.1f : w.step; spend(TRUCK, w.cost * (setup.truckTired ? 1.4f : 1));
  if (m == MV_WIDE_RIGHT) { due = rng.range(DUE[round - 1][0], DUE[round - 1][1]); anger *= 0.35f; }
  pickNext();
  if (m == MV_PAW && leash == OFF_LEASH && due < 1.5f) { next = MV_WIDE_RIGHT; wait = int(rng.range(6, 18)); plan = T_STALK; }        // the paw was only finding the range
}

// He means it now. The crowd drops away, a little less each time, and he plants his feet.
void Fight::loadUp() {
  const bool lessonRead = lesson == L_READ; const int k = lessonRead ? 0 : reads < 3 ? reads : 3; if (!lessonRead) reads++;
  float depth = lessonRead ? maxf(0.6f, 1 - 0.2f * float(lessonTries)) : READ_DEPTH[k]; const bool longer = advice == C_MAKE_HIM_MISS;
  tellPower = lessonRead ? 1.0f : TELL_POWER[k]; plant = lessonRead ? 20 : 8;
  if (longer) { depth = minf(1, depth + 0.2f); tellPower = minf(1, tellPower + 0.12f); plant += 6; }      // Boone knows what to listen for now
  if (missedInARow >= 2) tellPower = minf(1, tellPower + 0.2f);
  readGoal = depth; emit(E_READ, TRUCK, depth);
}

// The back foot digs in, the left hand drifts down to his chest, and here it comes.
void Fight::dig() {
  const Fighter& t = f[TRUCK]; const float tired = 1 - smoothstepf(GASSED, 0.45f, t.stamina);
  int windup = (lesson == L_READ ? 42 : WINDUP[round - 1]) + int(5 * tired);
  if (advice == C_MAKE_HIM_MISS) windup += A_BEAT_LONGER;
  if (missedInARow >= 2) windup += GREEDY;
  if (setup.truckTired) windup += 3;
  swing(MV_WIDE_RIGHT, windup); tellIsOut = true; emit(E_TELL, TRUCK, tellPower, 0, MV_WIDE_RIGHT, t.pos - yawDir(t.yaw) * 0.35f);
}

// Under a man he bucks every 2.5 to 4 seconds, harder and more often while he still has something left. His legs outlast his wind, but not the whole night.
float Fight::fresh() const { return maxf(smoothstepf(SPENT, FRESH, f[TRUCK].stamina), LEGS[round - 1] * (setup.truckTired ? LEGS_TIRED : 1)); }
int Fight::nextBuck() { const float k = rng.f(), n = fresh(); return int(lerpf(lerpf(BUCK_SPENT[0], BUCK_SPENT[1], k), lerpf(BUCK_FRESH[0], BUCK_FRESH[1], k), n)); }
int Fight::leanWindow() const { return int(lerpf(float(LEAN_MOST), maxf(float(LEAN_LEAST), float(LEAN_WINDOW) - 1.5f * float(bucks - 1)), fresh())); }

}  // namespace fight
