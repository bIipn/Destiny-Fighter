#include "game/fx.h"

namespace game {
Fx::Bit* Fx::add() { if (n_ >= int(sizeof b_ / sizeof b_[0])) { b_[0] = b_[n_ - 1]; n_--; } b_[n_] = Bit(); return &b_[n_++]; }
void Fx::dust(vec3 at, vec3 d, float k, int c) { if (wet > 0) { if (gfx::puddle(at.x, at.z, wet) > 0.35f) { splash({at.x, 0, at.z}, d, k); return; } k *= 1 - 0.35f * wet; } for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.12f, 0.12f), r_.range(0.01f, 0.08f), r_.range(-0.12f, 0.12f)}; b->v = d * r_.range(0.3f, 1.0f) + vec3{r_.range(-0.5f, 0.5f), r_.range(0.08f, 0.45f), r_.range(-0.5f, 0.5f)} * k; b->life = r_.range(1.2f, 3.4f); b->size = r_.range(0.05f, 0.14f) * (0.6f + k); b->grow = r_.range(0.10f, 0.32f) * k; b->alpha = r_.range(0.05f, 0.13f) * minf(k, 1.6f); b->col = {0.78f, 0.69f, 0.55f}; b->turn = r_.f(); b->spin = r_.range(-0.05f, 0.05f); b->kind = 0; } }
void Fx::gravel(vec3 at, vec3 d, int c) { for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.07f, 0.07f), 0.02f, r_.range(-0.07f, 0.07f)}; b->v = d * r_.range(0.5f, 1.5f) + vec3{r_.range(-0.7f, 0.7f), r_.range(0.4f, 1.7f), r_.range(-0.7f, 0.7f)}; b->life = 1.0f; b->size = r_.range(0.004f, 0.011f); b->alpha = 1; float t = r_.range(0.35f, 0.7f); b->col = {t, t * 0.92f, t * 0.8f}; b->kind = 1; } }
void Fx::drops(vec3 at, vec3 d, float k, int c, bool blood) { for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.03f, 0.03f), r_.range(-0.03f, 0.03f), r_.range(-0.03f, 0.03f)}; float s = r_.range(0.3f, 1.0f); b->v = d * (s * (1.4f + 2.6f * k)) + vec3{r_.range(-0.8f, 0.8f), r_.range(-0.3f, 1.3f), r_.range(-0.8f, 0.8f)} * (0.5f + 0.6f * k); b->life = r_.range(0.7f, 1.4f); b->size = blood ? r_.range(0.004f, 0.012f) * (0.7f + 0.6f * k) : r_.range(0.002f, 0.005f); b->alpha = blood ? 0.95f : 0.55f; b->col = blood ? vec3{0.24f, 0.012f, 0.010f} : vec3{0.8f, 0.82f, 0.85f}; b->kind = blood ? 2 : 3; } }

void Fx::flash(vec3 at, float size, float bright) { Bit* b = add(); b->p = at; b->life = 0.100f; b->size = size; b->grow = size * 7; b->alpha = 1; b->col = vec3{1.0f, 0.82f, 0.60f} * (2.8f * bright); b->turn = r_.f(); b->kind = 4; }
void Fx::mist(vec3 at, vec3 d, float k) { for (int i = 0; i < 3; i++) { Bit* b = add(); b->p = at + d * (0.03f * float(i)); b->v = d * r_.range(0.6f, 1.6f) * (0.5f + k) + vec3{r_.range(-0.25f, 0.25f), r_.range(0.0f, 0.5f), r_.range(-0.25f, 0.25f)}; b->life = r_.range(0.28f, 0.55f); b->size = r_.range(0.05f, 0.08f); b->grow = 0.5f + 0.4f * k; b->alpha = 0.22f + 0.20f * k; b->col = {0.86f, 0.87f, 0.90f}; b->turn = r_.f(); b->kind = 0; } }

void Fx::splash(vec3 at, vec3 d, float k) {
  const int c = 7 + int(k * 9); for (int i = 0; i < c; i++) { Bit* b = add(); const float a = r_.range(0, TAU), out = r_.range(0.35f, 1.25f) * (0.5f + 0.7f * k); const vec3 r{sinf(a), 0, cosf(a)}; b->p = at + r * r_.range(0.05f, 0.13f) + vec3{0, 0.015f, 0}; b->v = r * out + d * 0.35f + vec3{0, r_.range(0.7f, 2.0f) * (0.6f + 0.5f * k), 0}; b->life = 0.9f; b->size = r_.range(0.003f, 0.0075f) * (0.8f + 0.4f * k); b->alpha = 0.62f; b->col = {0.74f, 0.78f, 0.82f}; b->kind = 3; }
  Bit* b = add(); b->p = at + vec3{0, 0.05f, 0}; b->v = d * 0.2f + vec3{0, 0.35f, 0}; b->life = 0.34f; b->size = 0.07f + 0.05f * k; b->grow = 0.7f; b->alpha = 0.16f + 0.10f * k; b->col = {0.74f, 0.78f, 0.82f}; b->turn = r_.f(); b->kind = 0;
}

void Fx::glints(vec3 at, vec3 d, float k, int c, vec3 col, float fall) {
  for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.05f, 0.05f), r_.range(-0.05f, 0.05f), r_.range(-0.05f, 0.05f)}; b->v = d * (r_.range(0.4f, 1.0f) * (1.2f + 2.6f * k)) + vec3{r_.range(-1.1f, 1.1f), r_.range(-0.2f, 1.5f), r_.range(-1.1f, 1.1f)} * (0.45f + 0.6f * k); b->life = fall > 0.5f ? r_.range(0.35f, 0.75f) : r_.range(0.7f, 1.6f); b->size = r_.range(0.005f, 0.012f); b->alpha = 1; b->col = col * r_.range(2.2f, 4.5f); b->grow = fall; b->turn = r_.f(); b->kind = 5; }
}
void Fx::puff(vec3 at, vec3 d, float k) { for (int i = 0; i < 5 + int(k * 5); i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.05f, 0.05f), r_.range(-0.05f, 0.05f), r_.range(-0.05f, 0.05f)}; b->v = d * r_.range(0.3f, 1.3f) * (0.6f + k) + vec3{r_.range(-0.4f, 0.4f), r_.range(0, 0.6f), r_.range(-0.4f, 0.4f)}; b->life = r_.range(0.35f, 0.8f); b->size = r_.range(0.03f, 0.07f); b->grow = 0.4f; b->alpha = 0.20f + 0.14f * k; b->col = {0.50f, 0.42f, 0.32f}; b->turn = r_.f(); b->spin = r_.range(-1, 1); b->kind = 0; } }

static constexpr vec3 AIR{5.0f, 1.45f, 5.0f};                        // half the size of the box of air they live in
void Fx::drift(vec3 around, float dt) {
  around_ = {around.x, AIR.y, around.z}; wind_ += dt; if (!blown_) { blown_ = true; for (auto& m : mote_) { m.p = {r_.range(-AIR.x, AIR.x), r_.range(0, 2 * AIR.y), r_.range(-AIR.z, AIR.z)}; float k = r_.f(); m.size = 0.0022f + 0.0052f * k * k; m.seed = r_.range(0, 100); } }
  auto wrap = [](float v, float h) { return v - 2 * h * floorf((v + h) / (2 * h)); };
  for (auto& m : mote_) {
    const float t = wind_ * 0.35f + m.seed; const vec3 v{0.13f + 0.16f * noise1(t, 1), -0.018f + 0.07f * noise1(t, 2), 0.08f + 0.16f * noise1(t, 3)}; m.p += v * dt;
    const vec3 q = m.p - around_; m.p = around_ + vec3{wrap(q.x, AIR.x), wrap(q.y, AIR.y), wrap(q.z, AIR.z)}; }
}

void Fx::update(float dt, float real) {
  marks_ = minf(marks_ + dt * 5, 6);
  for (int i = 0; i < n_;) {
    Bit& b = b_[i]; b.age += dt; bool gone = b.age >= b.life;
    if (b.kind == 4) { b.age += real - dt; b.size += b.grow * real; }          // light does not wait
    else if (b.kind == 0) { b.v = b.v * expf(-2.2f * dt) + vec3{0.05f, 0.02f, 0.03f} * dt; b.p += b.v * dt; b.p.y = maxf(b.p.y, 0.01f); b.size += b.grow * dt; b.turn += b.spin * dt; }
    else if (b.kind == 5) { b.v.y -= 9.81f * b.grow * dt; b.v = b.v * expf(-(b.grow > 0.5f ? 0.9f : 2.4f) * dt); b.p += b.v * dt; if (b.p.y < 0.006f) { b.p.y = 0.006f; b.v = {b.v.x * 0.5f, fabsf(b.v.y) * 0.35f, b.v.z * 0.5f}; } }
    else { b.v.y -= 9.81f * dt; b.v = b.v * expf(-(b.kind == 1 ? 0.3f : 1.1f) * dt); b.p += b.v * dt; if (b.p.y <= 0.004f) { if (b.kind == 1 && b.v.y < -0.6f) { b.v = {b.v.x * 0.4f, -b.v.y * 0.3f, b.v.z * 0.4f}; b.p.y = 0.005f; } else { if (b.kind == 2 && marks_ >= 1) { marks_ -= 1; float s = r_.range(0.025f, 0.075f); gfx::groundMark(b.p.x, b.p.z, s, s * r_.range(1, 1.8f), atan2f(b.v.x, b.v.z), {0.85f, 0, 0, 0}, 1, r_.range(0, 50)); } gone = true; } } }
    if (gone) { b_[i] = b_[n_ - 1]; n_--; } else i++;
  }
}
void Fx::submit(gfx::Frame& f) const {
  if (air && blown_) for (auto& m : mote_) { const vec3 q = m.p - around_; const float edge = minf(minf(AIR.x - fabsf(q.x), AIR.z - fabsf(q.z)) * 1.2f, minf(AIR.y - fabsf(q.y), 0.3f) * 3.3f), glint = 0.55f + 0.45f * noise1(wind_ * 1.7f + m.seed, 4); gfx::Sprite s; s.pos = m.p; s.size = m.size; s.color = {1.0f, 0.93f, 0.80f}; s.alpha = 0.80f * sat(edge) * sat(glint); s.kind = 1; if (s.alpha > 0.02f) f.sprites.push_back(s); }
  for (int i = 0; i < n_; i++) { const Bit& b = b_[i]; gfx::Sprite s; s.pos = b.kind == 4 ? b.p + normalize(f.cam.eye - b.p) * 0.14f : b.p; s.size = b.size; s.color = b.col; s.kind = b.kind >= 4 ? 2 : b.kind ? 1 : 0; s.turn = b.turn; float k = b.age / b.life; s.alpha = b.kind == 5 ? minf((1 - k) * 2, 1) * (0.75f + 0.25f * sinf(b.age * 40 + b.turn * 30)) : b.kind == 4 ? 1 - k : b.kind ? b.alpha * minf((1 - k) * 2.5f, 1) : b.alpha * minf(k * 9, 1) * (1 - k) * (1 - k); if (b.kind && b.kind != 4) { s.stretch = b.v * 0.018f; float l = length(s.stretch); if (l < b.size * 2) s.stretch = {}; } f.sprites.push_back(s); }
}
}
