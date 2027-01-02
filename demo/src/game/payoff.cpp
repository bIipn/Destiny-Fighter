// The pay-off, scene 0.6 of the Prologue: Lonnie counts a night's bets on the hood of his water truck, Boone gets his five hundred, and nothing is left for Lonnie.
#include "game/game.h"
#include "game/staging.h"

namespace game {
namespace {
// Everything stands in the truck's own space: +X its left side, +Z its nose. tools/anim/payoff.py has the same places, for the hands.
struct Hood {
  quat q; vec3 o;
  vec3 at(float x, float y, float z) const { return o + rotate(q, vec3{x, y, z}); }
  xform lying(vec3 p, float up = 0.0008f) const {      // p: x, z and how it is turned
    const float k = p.y - 1; return {q * fromTo({0, 1, 0}, normalize(vec3{0.064f * p.x, 1, 0.0215f + 0.0346f * k})) * yawQuat(p.z), at(p.x, 1.1019f - 0.0215f * k - 0.0173f * k * k - 0.032f * p.x * p.x + up, p.y)};
  }
  Shot shot(vec3 eye, vec3 to, float fov, vec3 eyeMove = {}, vec3 toMove = {}, float aperture = 0.004f) const { return fixed(at(eye.x, eye.y, eye.z), at(to.x, to.y, to.z), fov, rotate(q, eyeMove), rotate(q, toMove), aperture); }
};
const vec3 kFat{-0.29f, 1.60f, 1.85f}, kHeap{-0.38f, 1.64f, 1.85f}, kHouse{-0.60f, 1.56f, 1.45f}, kOther{-0.585f, 1.38f, 1.75f}, kCounted{-0.51f, 1.88f, 0.96f};
const vec3 kWyatt[] = {{-0.485f, 1.80f, 0.5f}, {-0.44f, 1.75f, 2.2f}, {-0.43f, 1.83f, 1.1f}, {-0.49f, 1.73f, 2.9f}}, kDarnell[] = {{-0.53f, 1.80f, 0.4f}, {-0.56f, 1.74f, 1.3f}, {-0.50f, 1.86f, 2.2f}, {-0.545f, 1.84f, 1.0f}, {-0.47f, 1.79f, 2.7f}, {-0.51f, 1.72f, 0.1f}}, kTithe[] = {{-0.56f, 1.91f, 0.95f}, {-0.545f, 1.895f, 1.15f}};
const vec3 kLoose[] = {{-0.06f, 1.32f, 0.9f}, {0.03f, 1.71f, -0.6f}, {-0.13f, 1.94f, 2.2f}, {0.18f, 1.50f, 1.5f}};      // what slid off the heap
const char* note(int i) { return i & 1 ? "cash_note_2" : "cash_note_1"; }
}

void Game::payoff() {   // later: the lot is nearly empty
  Actor &B = duel_.a[0], &T = duel_.a[1], &L = cast_.lonnie; const bool late = fight.late; world_.set(true); stage(); crowd_.hidden = true; for (Actor* a : {&cast_.strother, &cast_.wyatt, &cast_.ofelia, &cast_.kid, &cast_.driver}) a->fade = 0; energy_ = 0; mood_ = 0;
  put(B, "payoff_boone", {0.2f, 0, -6.6f}, 0.3f); put(L, "payoff_lonnie", {1.2f, 0, -7.0f}, -0.6f); put(T, "payoff_truck", {-7.5f, 0.75f, 5.0f}, 2.2f);
  Hood h; h.q = yawQuat(B.yaw); h.o = B.pos - rotate(h.q, vec3{-0.18f, 0, 2.14f}); L.pos = h.at(-0.985f, 0, 1.96f); L.yaw = B.yaw + 0.5f * PI; L.snap();
  L.play(C("scene/lonnie_count", "crowd/idle_2"), 0, 4.97f); B.play(C("scene/boone_sit_ice")); T.play(C("scene/truck_sit_phone", "crowd/sit_1")); L.face = FACE_JOY; B.face = FACE_CALM; hold(B, 0, "ice_bag"); hold(T, 0, "phone");
  auto lamp = [this, h](vec3 from) { world_.work(h.at(from.x, from.y, from.z), h.at(-0.58f, 0.9f, 2.05f), 9.0f); }; const vec3 side{2.0f, 2.55f, 3.45f}, front{-1.5f, 2.35f, 4.3f}; lamp(side);      // the work lamp of the ring. It moves over when somebody would stand in his own shadow

  // ---- where the money is at every stage of it. Each begins on a cut
  auto his = [&, this] { cash_.clear(); cash_.hand("cash_500", B, across(1)); };      // Boone keeps his, whatever happens to the rest
  auto heap = [this, h] { cash_.clear(); cash_.lay("cash_heap_big", h.lying(kFat)); cash_.lay("cash_stack", h.lying(kHouse)); cash_.lay("cash_stack", h.lying(kOther)); for (int i = 0; i < 4; i++) cash_.lay(note(i), h.lying(kLoose[i]), 0.22f); };
  auto count = [&, this, h, heap] {
    heap(); cash_.hand("cash_wad", L, across(0));
    for (int i = 0; i < 24; i++) {      // bill after bill, until the picture changes
      const int b = cash_.hand(note(i), L, bill(1, 0.072f)); cash_.gone(b); const xform down = h.lying(kCounted + vec3{0.004f * noise1(i * 1.7f, 31), 0.004f * noise1(i * 1.9f, 32), 0.07f * noise1(i * 1.3f, 33)}, 0.0008f + 0.0006f * i);
      cash_.when(L, "peel", [&, this, b] { cash_.give(b, L, bill(1, 0.072f), 0); aud::play("cash_peel", L.bone(B_R_HAND)); }); cash_.when(L, "lay", [this, b, down] { cash_.put(b, down, 0.05f); });
    }
  };
  auto pay = [&, this, heap] {
    heap(); const int five = cash_.hand("cash_500", L, along(1)); for (int i = 0; i < 2; i++) cash_.when(L, "tap", [&] { aud::play("cash_tap", L.bone(B_R_HAND)); }); cash_.when(L, "slap", [&, this, five] { cash_.give(five, B, across(1), 0.05f); aud::play("cash_slap", B.bone(B_R_HAND)); }); cash_.when(L, "pat", [&] { aud::play("cash_tap", L.bone(B_R_HAND), 0.7f); });
  };
  auto minus = [&, this, h, his] {
    his(); cash_.lay("cash_heap", h.lying(kHeap)); cash_.lay("cash_stack", h.lying(kOther)); const int house = cash_.lay("cash_stack", h.lying(kHouse)); cash_.when(L, "house", [&, this, house] { cash_.give(house, L, across(0, 0, 0)); aud::play("cash_tap", L.bone(B_L_HAND), 0.7f); });
    for (int i = 0; i < 4; i++) { const int b = cash_.lay(note(i), h.lying(kWyatt[i], 0.004f)); cash_.when(L, "pick", [&, this, b] { cash_.give(b, L, bill(1), 0.03f); aud::play("cash_peel", L.bone(B_R_HAND)); }); cash_.when(L, "add", [&, this, b, i] { cash_.give(b, L, across(0, 0.0135f + 0.0008f * i, 0.05f * (i - 1.5f)), 0.05f); }); }
  };
  auto last = [&, this, h, his] {
    his(); int rest[6], two[2]; for (int i = 0; i < 6; i++) rest[i] = cash_.lay(note(i), h.lying(kDarnell[i], 0.0008f + 0.0015f * i)); for (int i = 0; i < 2; i++) two[i] = cash_.lay(note(i), h.lying(kTithe[i], 0.0008f + 0.001f * i));
    cash_.when(L, "rake", [&, this, h, rest] { for (int i = 0; i < 6; i++) cash_.put(rest[i], h.lying({kDarnell[i].x - 0.20f, 1.81f, 0.3f * i}, 0.0008f + 0.0015f * i), 0.34f); aud::play("cash_rake", L.bone(B_R_HAND)); });
    cash_.when(L, "sweep", [&, this, rest] { for (int i = 0; i < 6; i++) cash_.give(rest[i], L, across(0, 0.001f + 0.0013f * i, 0.20f * (i - 2.5f)), 0.07f); });
    cash_.when(L, "two", [&, this, two] { for (int i = 0; i < 2; i++) cash_.give(two[i], L, bill(1, 0.066f, 0.12f * (i - 0.5f)), 0.03f); aud::play("cash_peel", L.bone(B_R_HAND)); }); cash_.when(L, "hip", [&, this, rest] { for (int i : rest) cash_.gone(i); aud::play("cloth", L.bone(B_L_HAND)); });
  };
  auto pocket = [&, this, his] { his(); const int two = cash_.hand("cash_folded", L, folded(1)); cash_.when(L, "pocket", [this, two] { cash_.gone(two); }); cash_.when(L, "snap", [&] { aud::play("press_stud", L.chest()); }); };

  // ---- the scene
  director.start(&rig, &voice_); director.setFade(0);
  director.act(count).act([] { aud::play("engine_leave", {12, 1, 8}, 0.8f); aud::play("tire_gravel", {9, 0, 7}, 0.7f); }).cut(h.shot({1.95f, 1.94f, 1.50f}, {-0.55f, 1.19f, 1.98f}, 29, {-0.12f, -0.03f, 0.02f})).fade(1, 1.6f).wait(1.3f)
    .cut(h.shot({0.22f, 1.46f, 1.44f}, {-0.63f, 1.11f, 1.82f}, 30, {-0.02f, 0, 0.01f}, {}, 0.006f), 0.6f).wait(2.2f)
    .cut(h.shot({0.34f, 1.30f, 1.46f}, {-0.84f, 1.33f, 1.92f}, 38, {-0.03f, 0, 0.01f}, {}, 0.006f), 0.6f).wait(1.9f)
    // five hundred for him
    .act([&] { L.again(C("scene/lonnie_pay"), 0); L.snap(); B.again(C("scene/boone_take"), 0.3f); }).act(pay).cut(h.shot({0.16f, 1.42f, 1.52f}, {-0.80f, 1.34f, 1.97f}, 38, {}, {}, 0.006f), 0.6f).wait(0.45f).over("ou_01").wait(0.80f)
    .cut(h.shot({-1.030f, 1.270f, 2.876f}, {-0.765f, 1.143f, 2.452f}, 24.2f, {}, {}, 0.0025f), 0.3f).wait(3.0f)
    // the rest of it goes the other way
    .over("ou_02").act([=] { lamp(front); }).cut(h.shot({-0.94f, 1.34f, 3.24f}, {-0.25f, 1.10f, 2.41f}, 44, {0.02f, 0, -0.02f}, {}, 0.006f), 0.7f).wait(1.15f)
    .act([=] { lamp(side); }).cut(h.shot({0.42f, 1.55f, 1.36f}, {-0.76f, 1.24f, 1.84f}, 38, {-0.02f, 0, 0.01f})).wait(0.68f).act(minus).act([&] { L.again(C("scene/lonnie_minus"), 0.2f); B.play(C("scene/boone_cash"), 0.3f); }).wait(2.92f)
    .act([&] { watch(B, L, 0.9f); }).cut(h.shot({0.30f, 1.28f, 3.80f}, {-0.26f, 1.10f, 2.38f}, 34, {-0.02f, 0, -0.04f}), 0.7f).wait(0.87f)
    .act(last).act([&] { L.again(C("scene/lonnie_rest"), 0); L.snap(); }).cut(h.shot({0.32f, 1.57f, 1.34f}, {-0.74f, 1.25f, 1.84f}, 37), 0.7f).wait(1.8f)
    .act(pocket).act([&] { L.again(C("scene/lonnie_tithe"), 0, 0, 0.7f); L.snap(); }).cut(h.shot({-0.05f, 1.45f, 1.72f}, {-0.86f, 1.41f, 1.91f}, 32, {}, {}, 0.006f), 0.5f).wait(1.35f)
    .act([=] { lamp(front); }).cut(h.shot({-0.45f, 1.32f, 3.75f}, {-0.22f, 1.15f, 2.36f}, 41), 0.7f).say("ou_03", 0.25f)
    .act([=] { lamp(side); }).act(his).act([&] { L.again(C("scene/lonnie_tithe"), 0, 0.9f); L.snap(); L.face = FACE_WORRY; }).cut(h.shot({0.62f, 1.52f, 1.42f}, {-0.82f, 1.27f, 1.87f}, 37, {-0.02f, 0, 0})).say("ou_04", 0.55f).say("ou_05", 0.5f)
    .cut(closeUp(T, 0.5f, 2.3f, 0.1f, 32, 0.05f)).wait(3.4f)
    // for once he isn't selling anything
    .act([&] { L.again(C("scene/lonnie_lean"), 0); L.snap(); L.face = FACE_CALM; }).cut(h.shot({-0.28f, 1.52f, 3.02f}, {-0.92f, 1.50f, 1.94f}, 30, {-0.027f, 0, -0.045f})).say("ou_06", 0.2f).act([&] { L.again(C("scene/lonnie_snap"), 0.12f); }).wait(0.35f).act([] { aud::play2d("finger_snap", 1); }).wait(0.7f).say("ou_07", 0.7f)
    .act([=] { lamp(front); }).act([&] { B.look = 0; B.again(C("scene/boone_look"), 0); B.snap(); L.play(C("scene/lonnie_lean"), 0.3f); }).cut(h.shot({-0.57f, 1.07f, 2.88f}, {-0.315f, 0.86f, 2.53f}, 25, {}, {}, 0.004f), 0.5f).wait(1.25f)
    .cut(h.shot({-0.98f, 1.39f, 3.00f}, {-0.17f, 1.32f, 2.34f}, 24.5f, {}, {}, 0.006f), 0.7f).act([&] { watch(B, L, 0.7f); }).say("ou_08", 0.55f).act([=] { lamp(side); }).act([&] { B.play(C("scene/boone_cash"), 0.4f); }).cut(h.shot({0.12f, 1.30f, 3.85f}, {-0.50f, 1.14f, 2.20f}, 34, {-0.02f, 0, -0.03f})).say("ou_09", 0.9f);
  if (late) director.act([&] { L.look = 0; }).say("ou_late", 0.5f);

  // Strother never got out. The tinted window comes down an inch and goes back up, and the pickup leaves without hurrying.
  hTruck2_ = aud::loop("engine_idle", world_.truckPoint({0, 0.8f, 2.0f}), 0.0f); vec3 door = world_.truckPoint({-0.98f, 1.40f, 0.42f}), eye = world_.truckPoint({-2.60f, 1.30f, 1.95f}), tail = world_.truckPoint({0, 0.95f, -3.4f}), pile = flat(M("strother")) + vec3{0, 0.03f, 0}, away = normalize(flat(world_.truckPoint({0, 0, 1}) - world_.truckPoint({0, 0, 0}))), left = cross({0, 1, 0}, away);
  director.act([this, door] { if (hTruck2_) aud::gain(hTruck2_, 0.8f, 0.6f); world_.work(world_.truckPoint({-3.4f, 2.7f, 4.2f}), door, 38.0f); }).cut(fixed(eye, door, 30, normalize(door - eye) * 0.05f, {}, 0.007f)).wait(late ? 0.5f : 1.0f);
  if (!late) director.act([this] { aud::play2d("window_down", 0.9f); winTo_ = 1; }).wait(2.3f).act([this] { aud::play2d("window_up", 0.9f); winTo_ = 0; }).wait(1.1f);
  vec3 low = pile - away * 2.05f + left * 0.42f + vec3{0, 0.24f, 0};
  director.cut([=](gfx::Camera& c, float t) { float k = smooth01(sat((t - 0.7f) / 1.3f)); c.eye = low; c.at = lerp(pile + vec3{0, 0.10f, 0}, tail + away * 2.0f + vec3{0, -0.18f, 0}, 0.8f * k); c.fov = 33 * DEG; c.focus = lerpf(length(pile - low), length(tail - low) + 1.0f, k); c.aperture = 0.010f; }).wait(0.9f)
    .act([this] { rollT_ = 0; aud::play("engine_leave", world_.truckPoint({0, 0.8f, 0}), 1); aud::play("tire_gravel", world_.truckPoint({0, 0, -2}), 0.8f); }).wait(4.2f).fade(0, 1.6f).act([this] { go(Mode::Card); });
}
}  // namespace game
