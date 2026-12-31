// Versus: the lot. How loud forty people with money on it are, whose side they are on, and who gets the round when nobody is finished.
#include "fight/versus_tuning.h"

namespace fight {

void Versus::lot() {
  float noise = 0, sway = 0;                                           // sway: above 0 for the first man
  for (int i = 0; i < numEv; i++) {
    const Event& e = ev[i]; const float side = e.who == 0 ? 1.0f : -1.0f;
    switch (e.type) {
      case E_BELL: noise += 0.25f; break;
      case E_TEN_SECONDS: noise += 0.18f; break;
      case E_HIT: noise += 0.05f + 0.38f * e.power * e.power; sway += side * 0.24f * e.power * e.power; break;
      case E_BLOCK: noise += 0.10f * e.power; break;
      case E_WHIFF: noise += e.power > 0.8f ? 0.12f : 0; break;
      case E_SLIPPED: noise += 0.10f + 0.14f * e.power; sway += side * 0.10f; break;
      case E_SHOVE: noise += 0.16f; break;
      case E_SHOT: noise += 0.10f; break;
      case E_LAND: noise += 0.55f; sway -= side * 0.40f; break;
      case E_STUFFED: noise += 0.22f; sway += side * 0.22f; break;
      case E_SQUEEZE: noise += 0.03f; break;
      case E_CHOKE_OUT: noise += 0.20f; sway += side * 0.20f; break;
      case E_BUCK: noise += 0.12f; break;
      case E_SAVE: noise += 0.08f; sway += side * 0.06f; break;
      case E_THROWN: noise += 0.32f; sway += side * 0.35f; break;
      case E_ELBOW: noise += 0.12f * e.power; sway += side * 0.05f * e.power; break;
      case E_TAP: noise += 0.07f; break;
      case E_LET_GO: noise += 0.50f; sway += side * 0.60f; break;
      case E_COMBO: noise += 0.28f; sway += side * 0.20f; break;
      case E_HEAT: noise += 0.08f; break;
      case E_SIGNATURE: noise += 0.30f; break;
      case E_DOWN: noise += 0.80f; sway -= side * 0.70f; break;
      case E_COUNT: noise += 0.07f; break;
      case E_RISE: noise += 0.40f * e.power; sway += side * 0.40f * e.power; break;
      case E_BREAK_UP: noise += 0.10f; break;
      case E_KO: noise += 0.90f; sway -= side * 0.80f; break;
      case E_CHOKED: noise += 0.40f; sway -= side * 0.60f; break;
      default: break;
    }
  }
  energy = minf(1, energy + noise * (1 - 0.45f * energy)); mood = clampf(mood + sway, -1, 1);
  // Between things they settle: louder in a later or a closer fight, leaning toward whoever is winning.
  const float lead = man[0].total + man[0].score - man[1].total - man[1].score, restless = 0.24f + 0.06f * float(round) + 0.10f * (1 - sat(fabsf(lead) * 2));
  if (ending == END_NONE) { energy += (restless - energy) * damp(0.20f, DT); mood += (clampf(lead * 0.8f, -0.45f, 0.45f) - mood) * damp(0.075f, DT); }
}

// There are no judges in a parking lot. Whoever did the damage and ran the fight has the round; if nobody can tell, nobody gets it.
void Versus::judgeRound() {
  const float lead = man[0].score - man[1].score; if (fabsf(lead) > SCORE_EVEN) points[lead > 0 ? 0 : 1]++;
  for (Man& m : man) { m.total += m.score; m.score = 0; }
}

void Versus::decide() {
  int best = points[0] == points[1] ? -1 : points[0] > points[1] ? 0 : 1;
  if (best < 0) { const float lead = man[0].total - man[1].total; if (fabsf(lead) > SCORE_EVEN) best = lead > 0 ? 0 : 1; }
  finish(best < 0 ? END_DRAW : END_DECISION, best);
}

const char* endingName(Ending e) {
  static const char* const n[] = {"none", "ko", "stopped", "tap", "choke", "decision", "draw"};
  static_assert(sizeof n / sizeof *n == END_DRAW + 1); return e <= END_DRAW ? n[e] : "?";
}

}  // namespace fight
