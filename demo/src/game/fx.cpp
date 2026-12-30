#include "game/fx.h"

namespace game {
Fx::Bit* Fx::add() { if (n_ >= int(sizeof b_ / sizeof b_[0])) { b_[0] = b_[n_ - 1]; n_--; } b_[n_] = Bit(); return &b_[n_++]; }
void Fx::dust(vec3 at, vec3 d, float k, int c) { for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.12f, 0.12f), r_.range(0.01f, 0.08f), r_.range(-0.12f, 0.12f)}; b->v = d * r_.range(0.3f, 1.0f) + vec3{r_.range(-0.5f, 0.5f), r_.range(0.08f, 0.45f), r_.range(-0.5f, 0.5f)} * k; b->life = r_.range(1.2f, 3.4f); b->size = r_.range(0.05f, 0.14f) * (0.6f + k); b->grow = r_.range(0.10f, 0.32f) * k; b->alpha = r_.range(0.05f, 0.13f) * minf(k, 1.6f); b->col = {0.78f, 0.69f, 0.55f}; b->turn = r_.f(); b->spin = r_.range(-0.05f, 0.05f); b->kind = 0; } }
void Fx::gravel(vec3 at, vec3 d, int c) { for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.07f, 0.07f), 0.02f, r_.range(-0.07f, 0.07f)}; b->v = d * r_.range(0.5f, 1.5f) + vec3{r_.range(-0.7f, 0.7f), r_.range(0.4f, 1.7f), r_.range(-0.7f, 0.7f)}; b->life = 1.0f; b->size = r_.range(0.004f, 0.011f); b->alpha = 1; float t = r_.range(0.35f, 0.7f); b->col = {t, t * 0.92f, t * 0.8f}; b->kind = 1; } }
void Fx::drops(vec3 at, vec3 d, float k, int c, bool blood) { for (int i = 0; i < c; i++) { Bit* b = add(); b->p = at + vec3{r_.range(-0.03f, 0.03f), r_.range(-0.03f, 0.03f), r_.range(-0.03f, 0.03f)}; float s = r_.range(0.3f, 1.0f); b->v = d * (s * (1.4f + 2.6f * k)) + vec3{r_.range(-0.8f, 0.8f), r_.range(-0.3f, 1.3f), r_.range(-0.8f, 0.8f)} * (0.5f + 0.6f * k); b->life = r_.range(0.7f, 1.4f); b->size = blood ? r_.range(0.004f, 0.012f) * (0.7f + 0.6f * k) : r_.range(0.002f, 0.005f); b->alpha = blood ? 0.95f : 0.55f; b->col = blood ? vec3{0.24f, 0.012f, 0.010f} : vec3{0.8f, 0.82f, 0.85f}; b->kind = blood ? 2 : 3; } }

void Fx::flash(vec3 at, float size, float bright) { Bit* b = add(); b->p = at; b->life = 0.080f; b->size = size; b->grow = size * 7; b->alpha = 1; b->col = vec3{1.0f, 0.82f, 0.60f} * (2.8f * bright); b->turn = r_.f(); b->kind = 4; }
void Fx::mist(vec3 at, vec3 d, float k) { for (int i = 0; i < 3; i++) { Bit* b = add(); b->p = at + d * (0.03f * float(i)); b->v = d * r_.range(0.6f, 1.6f) * (0.5f + k) + vec3{r_.range(-0.25f, 0.25f), r_.range(0.0f, 0.5f), r_.range(-0.25f, 0.25f)}; b->life = r_.range(0.28f, 0.55f); b->size = r_.range(0.05f, 0.08f); b->grow = 0.5f + 0.4f * k; b->alpha = 0.22f + 0.20f * k; b->col = {0.86f, 0.87f, 0.90f}; b->turn = r_.f(); b->kind = 0; } }

void Fx::update(float dt, float real) {
  marks_ = minf(marks_ + dt * 5, 6);
  for (int i = 0; i < n_;) {
    Bit& b = b_[i]; b.age += dt; bool gone = b.age >= b.life;
    if (b.kind == 4) { b.age += real - dt; b.size += b.grow * real; }          // light does not wait
    else if (b.kind == 0) { b.v = b.v * expf(-2.2f * dt) + vec3{0.05f, 0.02f, 0.03f} * dt; b.p += b.v * dt; b.p.y = maxf(b.p.y, 0.01f); b.size += b.grow * dt; b.turn += b.spin * dt; }
    else { b.v.y -= 9.81f * dt; b.v = b.v * expf(-(b.kind == 1 ? 0.3f : 1.1f) * dt); b.p += b.v * dt; if (b.p.y <= 0.004f) { if (b.kind == 1 && b.v.y < -0.6f) { b.v = {b.v.x * 0.4f, -b.v.y * 0.3f, b.v.z * 0.4f}; b.p.y = 0.005f; } else { if (b.kind == 2 && marks_ >= 1) { marks_ -= 1; float s = r_.range(0.025f, 0.075f); gfx::groundMark(b.p.x, b.p.z, s, s * r_.range(1, 1.8f), atan2f(b.v.x, b.v.z), {0.85f, 0, 0, 0}, 1, r_.range(0, 50)); } gone = true; } } }
    if (gone) { b_[i] = b_[n_ - 1]; n_--; } else i++;
  }
}
void Fx::submit(gfx::Frame& f) const {
  for (int i = 0; i < n_; i++) { const Bit& b = b_[i]; gfx::Sprite s; s.pos = b.p; s.size = b.size; s.color = b.col; s.kind = b.kind == 4 ? 2 : b.kind ? 1 : 0; s.turn = b.turn; float k = b.age / b.life; s.alpha = b.kind == 4 ? (1 - k) * (1 - k) : b.kind ? b.alpha * minf((1 - k) * 2.5f, 1) : b.alpha * minf(k * 9, 1) * (1 - k) * (1 - k); if (b.kind && b.kind != 4) { s.stretch = b.v * 0.018f; float l = length(s.stretch); if (l < b.size * 2) s.stretch = {}; } f.sprites.push_back(s); }
}
}
