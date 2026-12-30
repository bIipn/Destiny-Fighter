// Round one is a lesson nobody should notice is one. Each step asks for one thing, waits until the player has really done it or time runs out, and moves on.
// Also here: the one instruction on screen, in the lesson and out of it.
#include "fight/tuning.h"

namespace fight {

constexpr int ASK_TO_CIRCLE = 50;                           // frames of looking at each other before the first instruction
constexpr float CAUGHT_EARLY = 129, CAUGHT_LATE = 120;      // seconds left on the clock when the right hand nobody dodges is due: sooner for a quick learner

void Fight::learned(Lesson n) { if (n != lesson) lessonTries = 0; lesson = n; lessonFor = 0; }
void Fight::schoolsOut() { lesson = L_OFF; reads = reads > 1 ? reads : 1; }

// Runs at the end of every step, so it can see what has just happened.
void Fight::teach() {
  leash = OFF_LEASH; if (lesson == L_OFF) return;
  Fighter &b = f[BOONE], &t = f[TRUCK]; const bool ready = t.state == S_IDLE && plant == 0, down = together(b.state);
  if (!down) lessonFor++;

  bool caught = false, missed = false, landed = false;
  for (int i = 0; i < numEv; i++) {
    const Event& e = ev[i]; const bool big = e.who == TRUCK && e.move == MV_WIDE_RIGHT;
    caught |= big && (e.type == E_HIT || e.type == E_BLOCK); missed |= e.type == E_SLIPPED || (big && e.type == E_WHIFF); landed |= e.type == E_LAND;
  }
  if (landed) learned(L_GROUND);

  switch (lesson) {
    case L_CIRCLE:                                            // walk around him, away from the right hand
      leash = PAWS_ONLY; if (lessonFor <= ASK_TO_CIRCLE) circled = 0;
      if ((lessonFor > ASK_TO_CIRCLE + HZ && (circled > 1.2f || circled < -2.4f)) || lessonFor > 11 * HZ) learned(L_JAB);
      break;
    case L_JAB:                                               // stick it in his beard. It stings him; he laughs
      leash = PAWS_ONLY; if (stats.jabsLanded >= 3 && ready) { laugh(); learned(L_SPAR); } break;
    case L_SPAR:
      leash = PAWS_ONLY; if (clock < CAUGHT_EARLY && lessonFor > 3 * HZ) learned(L_CAUGHT); break;
    case L_CAUGHT:                                            // see catchHim()
      leash = HANDS_OFF; if (caught) learned(L_GUARD); break;
    case L_GUARD:                                             // hands up. He takes his bow first
      leash = PAWS_ONLY; if (lessonTries == 0 && ready) { lessonTries = 1; laugh(); next = MV_PAW; wait = 10; }
      if (lessonTries && t.state != S_TAUNT && (guardFor > 45 || b.state == S_GUARD_HIT || lessonFor > 8 * HZ)) learned(L_READ);
      break;
    case L_READ:                                              // the crowd drops out. Listen
      leash = lessonTries && lessonFor < 150 ? PAWS_ONLY : HANDS_OFF;
      if (missed) learned(L_OPENING); else if (caught) { lessonTries++; lessonFor = 0; }
      else if (ready && !down && lessonFor > (lessonTries ? 150 : 50) && gap() < 1.58f && fabsf(bearing(TRUCK)) < 0.35f && freeIn() < 6) loadUp();
      break;
    case L_OPENING:                                           // under it and through his hips
      leash = HANDS_OFF; if (down || open > 0 || !ready) break;
      if (stats.slips > 1) schoolsOut(); else { const int tries = lessonTries + 1; learned(L_READ); lessonTries = tries; }       // once more. After that he knows, and would rather box
      break;
    case L_GROUND: if (!down) schoolsOut(); break;            // thrown off
    default: break;
  }
  if (lesson < L_CAUGHT && lesson != L_OFF && clock < CAUGHT_LATE && !down) learned(L_CAUGHT);
}

void Fight::laugh() { enter(TRUCK, S_TAUNT, TAUNT); emit(E_LAUGH, TRUCK, 1, 0, MV_NONE, f[TRUCK].pos + vec3{0, 1.7f, 0}); }

// Whatever the player does, one gets through: he walks Boone down, sticks the paw in his face and throws the right behind it.
void Fight::catchHim() {
  Fighter& t = f[TRUCK]; const float d = gap();
  shrug = 30;
  if (t.state == S_ATTACK && t.move == MV_PAW && t.frame == t.hitFrame + 5) {
    sure = true; swing(MV_WIDE_RIGHT, 27); emit(E_TELL, TRUCK, 0.25f, 0, MV_WIDE_RIGHT, t.pos - yawDir(t.yaw) * 0.35f); return;
  }
  if (t.state != S_IDLE) return;
  if (d < 1.5f && fabsf(bearing(TRUCK)) < 0.5f && f[BOONE].state != S_SLIP) { swing(MV_PAW, 12); return; }
  walkTo(1.2f, lerpf(1.2f, 2.3f, sat(float(lessonFor) / 120)));
}

// ---------------------------------------------------------------- the one instruction on screen
void Fight::prompts() {
  Prompt p = PR_NONE; int dir = 0; const Fighter& b = f[BOONE]; const bool taught = lesson != L_OFF;
  if (result == R_NONE) switch (b.state) {
    case P_STUFF: if (b.frame > 14) p = PR_PEEL; break;
    case P_CHOKE: p = PR_PEEL; break;
    case P_CLINCH: p = PR_BREAK; break;
    case P_SHOT: if (taught && b.frame >= F_SHOT_LAND) p = PR_CLIMB; break;
    case P_BUCK: p = PR_LEAN; dir = -b.dir; break;
    case P_MOUNT: case P_REST: case P_ELBOW: if ((taught && bucks > 0 && stats.elbows < 5) || idleOnTop > 75) p = PR_ELBOW; break;
    case P_TAP: p = PR_LET_GO; break;
    default: if (!together(b.state)) p = askOnTheFeet(); break;
  }
  if (p == PR_CIRCLE) dir = 1;
  if (p != prompt || dir != promptDir) { prompt = p; promptDir = dir; promptAge = 0; }
}

Prompt Fight::askOnTheFeet() {
  const Fighter &b = f[BOONE], &t = f[TRUCK];
  switch (lesson) {
    case L_CIRCLE: return lessonFor > ASK_TO_CIRCLE ? PR_CIRCLE : PR_NONE;
    case L_JAB: return PR_JAB;
    case L_SPAR: case L_CAUGHT: return PR_NONE;
    case L_GUARD: return b.state == S_HIT && b.frame < 36 ? PR_NONE : PR_GUARD;
    case L_READ: return plant > 0 || tellIsOut ? (lessonTries > 0 && tellIsOut ? PR_SLIP : PR_LISTEN) : PR_NONE;
    case L_OPENING: return truckOpen() ? PR_SHOOT : PR_NONE;
    default: break;
  }
  if (stats.takedowns < 2 && gap() < 2.0f && (t.state == S_WINDED || (open > 0 && t.state == S_ATTACK && t.move == MV_WIDE_RIGHT))) return PR_SHOOT;
  if (tellIsOut && missedInARow >= 2) return PR_SLIP;
  return PR_NONE;
}

}  // namespace fight
