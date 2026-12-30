#include "audio/mixer.h"

namespace aud {
// ---- The queue between the threads. One writer, one reader, no locks.

bool Mixer::send(const Cmd& c) {
  u32 t = tail.load(std::memory_order_relaxed);
  if (t - head.load(std::memory_order_acquire) >= QUEUE) return false;
  queue[t % QUEUE] = c; tail.store(t + 1, std::memory_order_release); return true;
}
void Mixer::take() {
  u32 h = head.load(std::memory_order_relaxed), t = tail.load(std::memory_order_acquire);
  for (; h != t; h++) apply(queue[h % QUEUE]);
  head.store(h, std::memory_order_release);
}

void Mixer::apply(const Cmd& c) {
  switch (c.op) {
    case Cmd::LISTENER: ears.pos = c.pos; ears.fwd = c.fwd; ears.right = c.right; return;
    case Cmd::CROWD: energyTo = c.gain; moodTo = c.pitch; return;
    case Cmd::FOCUS: focusTo = c.gain; return;
    case Cmd::MASTER: volumeTo = c.gain; return;
    default: break;
  }
  Voice& v = voices[c.slot];
  if (c.op == Cmd::START) {
    if (v.on) { popL += v.lastL; popR += v.lastR; }              // it was still sounding: let that last sample die away instead of cutting it
    v = Voice(); v.on = true; v.id = c.id; v.clip = c.clip; v.loop = c.loop; v.world = c.world; v.focus = c.focus; v.bus = c.bus; v.wait = int(c.time * RATE);
    v.pos = c.pos; v.nearD = c.nearD; v.farD = c.farD; v.wet = c.wet; v.pitch = c.pitch; v.gain = v.gainTo = c.gain;
    if (c.clip) v.at = double(minf(c.from * c.clip->rate, float(c.clip->frames) * 0.99f)); if (c.rise > 0) { v.fade = 0; v.fadeStep = 1 / (c.rise * RATE); } v.life = int(c.life * RATE); v.fall = c.fall; return;
  }
  if (!v.on || v.id != c.id) return;
  if (c.op == Cmd::STOP) v.fadeStep = -1.0f / maxf(c.time * RATE, 240);
  if (c.op == Cmd::GAIN) { v.gainTo = c.gain; v.gainStep = fabsf(c.gain - v.gain) / maxf(c.time * RATE, 240); }
  if (c.op == Cmd::PITCH) v.pitch = c.pitch;
  if (c.op == Cmd::MOVE) v.pos = c.pos;
}

void Mixer::reset() {
  for (int i = 0; i < SLOTS; i++) { voices[i] = Voice(); finished[i] = 0; loudness[i] = 0; reached[i] = 0; }
  for (Voice& v : beds) v = Voice();
  head = 0; tail = 0; energy = energyTo = mood = moodTo = wander = 0; focus = focusTo = slam = 0; worldGain = 1; cutoff = 18000; memset(ic, 0, sizeof ic);
  volume = volumeTo = 1; talk = hit = popL = popR = 0; ears = Ears(); echo.clear(); limiter.clear();
}

// ---- One voice

float Mixer::rateOf(const Voice& v) const {
  float sag = v.focus || v.bus == BUS_UI ? 1 : 1 - 0.14f * focus;        // in the Read the whole lot winds down a little, like a record under a thumb
  return v.clip->rate * (1.0f / RATE) * v.pitch * sag;
}

// Fills l (and r for a stereo recording) from the clip. Returns false when a one-shot has ended.
bool Mixer::read(Voice& v, float* l, float* r, int n) {
  const Clip& c = *v.clip; const float k = 1.0f / 32768.0f; const double step = rateOf(v); double at = v.at; int i = 0; bool more = true;
  const int ch = c.channels;
  while (i < n) {
    if (at >= c.frames) { if (!v.loop) { more = false; break; } at -= c.frames; }
    int run = int(ceil((c.frames - at) / step)); if (run > n - i) run = n - i;          // how many samples are left before the end, at this speed
    if (step == 1.0 && at == double(u32(at))) {
      const i16* p = c.pcm + size_t(at) * size_t(ch);
      if (ch == 1) for (int j = 0; j < run; j++) l[i + j] = p[j] * k;
      else for (int j = 0; j < run; j++) { l[i + j] = p[j * 2] * k; r[i + j] = p[j * 2 + 1] * k; }
    } else for (int j = 0; j < run; j++) {
      double x = at + step * j; i64 a = i64(x); float f = float(x - double(a)); if (a >= i64(c.frames)) a = c.frames - 1;
      for (int s = 0; s < ch; s++) {                                                     // four-point curve through the neighbours
        const i16* p = c.pcm + a * ch + s; float y0 = p[-ch], y1 = p[0], y2 = p[ch], y3 = p[2 * ch];
        float c1 = 0.5f * (y2 - y0), c2 = y0 - 2.5f * y1 + 2 * y2 - 0.5f * y3, c3 = 0.5f * (y3 - y0) + 1.5f * (y1 - y2);
        (s ? r : l)[i + j] = (((c3 * f + c2) * f + c1) * f + y1) * k;
      }
    }
    at += step * run; i += run;
  }
  for (int j = i; j < n; j++) { l[j] = 0; if (ch == 2) r[j] = 0; }
  v.at = at; return more;
}

void Mixer::render(Voice& v, int n) {
  if (v.wait > 0) { if (!v.clip) v.at += n; v.wait -= n; if (v.wait > 0) return; v.wait = 0; }
  if (!v.clip) { v.on = false; return; }
  float l[BLOCK], r[BLOCK]; bool more = read(v, l, r, n);
  float gain = v.gain; if (gain != v.gainTo) gain = gain < v.gainTo ? minf(gain + v.gainStep * n, v.gainTo) : maxf(gain - v.gainStep * n, v.gainTo);
  if (v.life > 0 && (v.life -= n) <= 0) v.fadeStep = -1 / maxf(v.fall * RATE, 240);
  float fade = v.fade + v.fadeStep * n; if (fade >= 1) { fade = 1; v.fadeStep = 0; } if (fade <= 0) { fade = 0; more = false; }
  v.gain = gain; v.fade = fade; gain *= fade;
  float inside = v.focus ? focus : 0; if (v.focus) gain *= v.loop ? 1 - 0.25f * focus : 1 + 0.6f * focus;   // in the Read, breath and heart stay hushed so that a boot in the gravel lands huge
  float* outL = v.focus ? close[0] : bus[v.bus][0]; float* outR = v.focus ? close[1] : bus[v.bus][1];
  const float per = 1.0f / n; float peak = 0; for (int i = 0; i < n; i++) peak = maxf(peak, fabsf(l[i]));

  Heard to;
  if (v.world) { to = hear(ears, v.pos, v.nearD, v.farD, v.wet, inside); to.left *= gain; to.right *= gain; to.echo *= gain; }
  else { float g = v.clip->channels == 2 ? gain : gain * 0.7071f; to.left = to.right = g; }
  if (v.fresh) { v.ears = to; v.fresh = false; }
  Heard h = v.ears; const float dl = (to.left - h.left) * per, dr = (to.right - h.right) * per;

  if (!v.world) {
    const float* right = v.clip->channels == 2 ? r : l;
    for (int i = 0; i < n; i++) { h.left += dl; h.right += dr; outL[i] += v.lastL = l[i] * h.left; outR[i] += v.lastR = right[i] * h.right; }
  } else if (maxf(maxf(h.left, h.right), maxf(to.left, to.right)) > 1e-5f || to.echo > 1e-5f) {
    if (v.clip->channels == 2) for (int i = 0; i < n; i++) l[i] = 0.5f * (l[i] + r[i]);
    const float de = (to.echo - h.echo) * per, dll = (to.lateL - h.lateL) * per, dlr = (to.lateR - h.lateR) * per;
    float a = v.dullL, b = v.dullR; u32 w = v.ringAt;
    for (int i = 0; i < n; i++, w++) {
      h.left += dl; h.right += dr; h.echo += de; h.lateL += dll; h.lateR += dlr;
      v.ring[w & 63] = l[i]; echoIn[i] += l[i] * h.echo;
      u32 il = u32(h.lateL), ir = u32(h.lateR); float fl = h.lateL - float(il), fr = h.lateR - float(ir);
      float xl = v.ring[(w - il) & 63] * (1 - fl) + v.ring[(w - il - 1) & 63] * fl, xr = v.ring[(w - ir) & 63] * (1 - fr) + v.ring[(w - ir - 1) & 63] * fr;
      a += to.dullL * (xl - a); b += to.dullR * (xr - b);
      outL[i] += v.lastL = a * h.left; outR[i] += v.lastR = b * h.right;
    }
    v.dullL = fabsf(a) < 1e-15f ? 0 : a; v.dullR = fabsf(b) < 1e-15f ? 0 : b; v.ringAt = w;
  }
  v.ears = to; v.peak = peak * maxf(to.left, to.right);
  if (!more) v.on = false;
}

// ---- The crowd: three beds (murmur, excited, roar), each heard from four sides of the ring at different moments of the recording

void Mixer::setBeds(const Clip* const* clips, const float* gains) {
  for (int b = 0; b < BEDS; b++) for (int s = 0; s < SPOTS; s++) {
    Voice& v = beds[b * SPOTS + s]; v = Voice(); if (!clips[b]) continue;
    float a = (s + 0.5f) * TAU / SPOTS; v.on = v.loop = true; v.bus = BUS_CROWD; v.clip = clips[b]; v.at = double(clips[b]->frames) * ((s * 5 + b * 2) % 12) / 12.0;
    v.pos = {sinf(a) * 6.4f, 1.6f, cosf(a) * 6.4f}; v.nearD = 5; v.farD = 90; v.wet = 0.6f; v.gain = v.gainTo = 0; bedGain[b] = gains[b];
  }
}
void Mixer::crowdBed(int n) {
  float dt = float(n) / RATE; energy += (energyTo - energy) * damp(energyTo > energy ? 5.0f : 0.9f, dt); mood += (moodTo - mood) * damp(1.5f, dt); wander += dt;
  float e = energy, level = decibels(-15 + 12.5f * powf(sat(e), 0.75f)); if (e < 0.02f) level *= e * 50;
  float w[BEDS] = {1 - 0.8f * smoothstepf(0.3f, 0.85f, e), smoothstepf(0.12f, 0.5f, e) * (1 - 0.5f * smoothstepf(0.7f, 1.0f, e)), smoothstepf(0.55f, 1.0f, e)};
  for (int b = 0; b < BEDS; b++) for (int s = 0; s < SPOTS; s++) {
    Voice& v = beds[b * SPOTS + s]; if (!v.on) continue;
    float side = -cosf((s + 0.5f) * TAU / SPOTS);                                        // +1 behind Boone (the rig hands), -1 behind Truck (the frac hands)
    float g = w[b] * level * bedGain[b] * decibels(4 * mood * side + 2.2f * noise1(wander * 0.35f, b * 10 + s));
    v.gainTo = g; v.gainStep = fabsf(g - v.gain) / float(n);
    if (g < 1e-4f && v.gain < 1e-4f) { v.gain = g; v.fresh = true; v.at += double(rateOf(v)) * n; if (v.at >= v.clip->frames) v.at -= v.clip->frames; continue; }
    render(v, n);
  }
}

// ---- The Read. The lot sinks away and loses its edges; coming back, it hits you.

void Mixer::sink(int n) {
  float before = focus, dt = float(n) / RATE;
  focus = focusTo > focus ? minf(focusTo, focus + dt / 0.33f) : maxf(focusTo, focus - dt / 0.07f);
  if (focus < before && before > 0.4f && slam <= 0) slam = 1;                             // the lot slams back in, a touch louder than it left
  if (focus > before) slam = 0;
  slam = maxf(0, slam - dt / 0.5f);
  float a = smooth01(focus), gainTo = decibels(-21 * a) * (1 + 0.32f * slam * slam * (1 - a)), hz = 18000 * powf(330.0f / 18000.0f, a);
  const float dg = (gainTo - worldGain) / n; const bool open = a < 1e-4f && cutoff > 17900;
  if (open) { for (int i = 0; i < n; i++) { worldGain += dg; world[0][i] *= worldGain; world[1][i] *= worldGain; } ic[0][0] = ic[0][1] = ic[1][0] = ic[1][1] = 0; }
  else for (int i = 0; i < n;) {                                                          // a smooth two-pole low-pass that can be swept without clicks
    int run = n - i < 32 ? n - i : 32; cutoff += (hz - cutoff) * minf(1, float(run) / float(n - i));
    float g = tanf(PI * minf(cutoff, 18000) / RATE), k = 1.25f, a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2, dry = sat((cutoff - 9000) / 9000);
    for (int j = 0; j < run; j++, i++) { worldGain += dg; for (int c = 0; c < 2; c++) {
      float x = world[c][i] + 1e-20f, v3 = x - ic[c][1], v1 = a1 * ic[c][0] + a2 * v3, v2 = ic[c][1] + a2 * ic[c][0] + a3 * v3;
      ic[c][0] = 2 * v1 - ic[c][0]; ic[c][1] = 2 * v2 - ic[c][1]; world[c][i] = (v2 + (x - v2) * dry) * worldGain; } }
  }
  cutoff = hz; worldGain = gainTo;
}

// ---- Putting it together

void Mixer::block(float* out, int n) {
  for (auto& b : bus) for (auto& c : b) memset(c, 0, size_t(n) * sizeof(float));
  for (auto& c : close) memset(c, 0, size_t(n) * sizeof(float));
  memset(echoIn, 0, size_t(n) * sizeof(float));
  for (int i = 0; i < SLOTS; i++) {
    Voice& v = voices[i]; if (!v.on) continue;
    render(v, n); loudness[i].store(v.peak, std::memory_order_relaxed); reached[i].store(v.clip ? float(v.at / v.clip->rate) : float(v.at / RATE), std::memory_order_relaxed);
    if (!v.on) finished[i].store(v.id, std::memory_order_release);
  }
  crowdBed(n);

  // Talking pushes the crowd down a few dB. A big shot does too, for a blink, which makes it land harder.
  float say = 0, hurt = 0, dt = float(n) / RATE;
  for (int i = 0; i < n; i++) { say += bus[BUS_VOICE][0][i] * bus[BUS_VOICE][0][i] + bus[BUS_VOICE][1][i] * bus[BUS_VOICE][1][i]; hurt = maxf(hurt, fabsf(bus[BUS_FIGHT][0][i]) + fabsf(bus[BUS_FIGHT][1][i])); }
  float sayTo = sat((10 * log10f(say / n + 1e-9f) + 38) / 14), hitTo = sat((hurt - 0.45f) / 0.8f);
  float talk0 = talk, hit0 = hit; talk += (sayTo - talk) * damp(sayTo > talk ? 14.0f : 2.2f, dt); hit += (hitTo - hit) * damp(hitTo > hit ? 90.0f : 5.0f, dt);
  auto duck = [&](float forTalk, float forHit, float& a, float& d) { a = decibels(-forTalk * talk0 - forHit * hit0); d = (decibels(-forTalk * talk - forHit * hit) - a) / n; };
  float crowd, crowdD, music, musicD, place, placeD; duck(6, 5, crowd, crowdD); duck(5, 3, music, musicD); duck(3, 3, place, placeD);

  for (int c = 0; c < 2; c++) {
    float a = crowd, m = music, p = place; float* w = world[c];
    for (int i = 0; i < n; i++) { a += crowdD; m += musicD; p += placeD; w[i] = bus[BUS_FIGHT][c][i] + bus[BUS_BODY][c][i] + bus[BUS_VOICE][c][i] + bus[BUS_CROWD][c][i] * a + bus[BUS_MUSIC][c][i] * m + bus[BUS_WORLD][c][i] * p; }
  }
  echo.add(echoIn, world[0], world[1], n);
  sink(n);

  const float dv = (volumeTo - volume) * damp(12, dt) / n, die = 0.985f;
  for (int i = 0; i < n; i++) {
    volume += dv; popL *= die; popR *= die;
    out[i * 2] = (world[0][i] + close[0][i] + bus[BUS_UI][0][i] + popL) * volume; out[i * 2 + 1] = (world[1][i] + close[1][i] + bus[BUS_UI][1][i] + popR) * volume;
  }
  if (fabsf(popL) + fabsf(popR) < 1e-7f) popL = popR = 0;
  limiter.run(out, n);
}

void Mixer::mix(float* stereo, int frames) {
  take();
  while (frames > 0) { int n = frames < BLOCK ? frames : BLOCK; block(stereo, n); stereo += n * 2; frames -= n; }
}

void Mixer::pass(int frames) {
  take();
  for (int i = 0; i < SLOTS; i++) {
    Voice& v = voices[i]; if (!v.on) continue;
    int left = frames; if (v.wait > 0) { int w = v.wait < left ? v.wait : left; v.wait -= w; left -= w; if (!v.clip) v.at += w; }
    if (v.fadeStep < 0 && (v.fade += v.fadeStep * float(left)) <= 0) v.on = false;
    if (v.life > 0 && (v.life -= left) <= 0) v.on = false;
    if (!v.clip) { if (v.wait <= 0) v.on = false; }
    else if (left > 0) { v.at += double(rateOf(v)) * left; if (v.at >= v.clip->frames) { if (v.loop) v.at = fmod(v.at, double(v.clip->frames)); else v.on = false; } }
    reached[i].store(v.clip ? float(v.at / v.clip->rate) : float(v.at / RATE), std::memory_order_relaxed);
    if (!v.on) finished[i].store(v.id, std::memory_order_release);
  }
}
}
