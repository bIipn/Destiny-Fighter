// The lot: forty people with money on it. How loud they are, whose side they are on, who Ofelia would give it to, and what Lonnie will say after a loss.
#include "fight/tuning.h"

namespace fight {

void Fight::lot() {
  float noise = 0, sway = 0;
  for (int i = 0; i < numEv; i++) {
    const Event& e = ev[i]; const float side = e.who == BOONE ? 1.0f : -1.0f;
    switch (e.type) {
      case E_BELL: noise += 0.25f; break;
      case E_TEN_SECONDS: noise += 0.18f; break;
      case E_HIT: noise += 0.05f + 0.38f * e.power * e.power; sway += side * 0.24f * e.power * e.power; break;
      case E_BLOCK: noise += 0.12f * e.power; break;
      case E_WHIFF: noise += e.move == MV_WIDE_RIGHT ? 0.14f : 0; break;
      case E_SLIPPED: noise += 0.26f; sway += 0.20f; break;
      case E_LAUGH: noise += 0.12f; sway -= 0.10f; break;
      case E_WINDED: noise += 0.14f; sway += 0.10f; break;
      case E_SHOVE: noise += 0.18f; break;
      case E_SHOT: noise += 0.10f; break;
      case E_LAND: noise += 0.60f; sway += 0.45f; break;
      case E_STUFFED: noise += 0.22f; sway -= 0.22f; break;
      case E_SQUEEZE: noise += 0.08f; break;
      case E_CHOKE_OUT: noise += 0.25f; sway += 0.25f; break;
      case E_BUCK: noise += 0.14f; break;
      case E_SAVE: noise += 0.10f; sway += 0.08f; break;
      case E_THROWN: noise += 0.32f; sway -= 0.35f; break;
      case E_ELBOW: noise += 0.12f * e.power; sway += 0.05f * e.power; break;
      case E_TAP: noise += 0.07f; break;
      case E_LET_GO: noise += 0.50f; sway += 0.60f; break;
      case E_LATE: noise += 0.40f; sway -= 1.80f; break;
      case E_KO: noise += 0.80f; sway -= side * 0.70f; break;
      case E_CHOKED: noise += 0.40f; sway -= 0.60f; break;
      default: break;
    }
  }
  energy = minf(1, energy + noise * (1 - 0.45f * energy)); mood = clampf(mood + sway, -1, 1);
  // Between things they settle: louder in a later or a closer fight, leaning toward whoever is winning.
  const float lead = scored[BOONE] - scored[TRUCK], restless = 0.22f + 0.06f * float(round) + 0.10f * (1 - sat(fabsf(lead) * 2));
  if (result == R_NONE) { energy += (restless - energy) * damp(0.20f, DT); mood += (clampf(lead * 0.8f, -0.45f, 0.45f) - mood) * damp(0.075f, DT); }
}

// No judges in a parking lot. Ofelia gives it to whoever did the damage and ran the fight; if she can't tell, it goes to the bigger one.
void Fight::judge() { finish(scored[BOONE] > scored[TRUCK] + 0.02f ? R_WIN_DECISION : R_LOSE_DECISION); }

Miss Fight::whatWentWrong() const {
  if (result == R_LOSE_CHOKE) return MISS_EARLY_SHOT;
  if (result == R_LOSE_DECISION) return MISS_DECISION;
  int worst = 0; for (int i = 1; i < 5; i++) if (blame[i] > blame[worst]) worst = i;
  return Miss(worst);
}

}  // namespace fight
