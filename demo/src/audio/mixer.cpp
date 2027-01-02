#include "audio/mixer.h"

namespace aud {
static constexpr float kOver = 12, kMost = 20;                      // dB: how far a spoken line should stand above the crowd where words live, and the most the crowd gives way for it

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
    case Cmd::CROWD: energyTo = c.gain; moodTo = c.pitch; talkTo = c.wet; return;
    case Cmd::FOCUS: focusTo = c.gain; return;
    case Cmd::MASTER: volumeTo = c.gain; return;
    case Cmd::PAUSE: holdTo = c.gain; return;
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
  if (c.op == Cmd::STOP) {
    if (v.fresh || v.wait > 0 || (hold >= 1 && !ofTheMenu(v))) { v.on = false; finished[c.slot].store(v.id, std::memory_order_release); }      // it has not begun yet, or the game is paused: nobody hears it go
    else if (c.life > 0) { v.life = int(c.life * RATE); v.fall = c.time; }                                                        // somebody who is talking: not before the end of the word
    else v.fadeStep = -1.0f / maxf(c.time * RATE, 240);
  }
  if (c.op == Cmd::GAIN) { v.gainTo = c.gain; v.gainStep = fabsf(c.gain - v.gain) / maxf(c.time * RATE, 240); }
  if (c.op == Cmd::PITCH) v.pitch = c.pitch;
  if (c.op == Cmd::MOVE) v.pos = c.pos;
}

void Mixer::reset() {
  for (int i = 0; i < SLOTS; i++) { voices[i] = Voice(); finished[i] = 0; loudness[i] = 0; reached[i] = 0; }
  for (Voice& v : beds) v = Voice();
  head = 0; tail = 0; energy = energyTo = mood = moodTo = wander = 0; focus = focusTo = slam = 0; worldGain = 1; cutoff = 18000; memset(ic, 0, sizeof ic);
  volume = volumeTo = 1; hold = holdTo = say = bed = talking = way = hit = popL = popR = 0; for (int c = 0; c < 2; c++) sayBand[c] = softBand[c] = Middle(); ears = Ears(); echo.clear(); limiter.clear();
}

// ---- One voice. This is where the time goes, so the loops are written to let the processor do four samples at once.

typedef float Four __attribute__((vector_size(16)));
typedef i16 FourShort __attribute__((vector_size(8)));

// A smooth curve through four neighbours in the recording, read `f` of the way from the second to the third.
static inline float between(const i16* p, int apart, float f) {
  const Four a{-0.5f, 1.5f, -1.5f, 0.5f}, b{1, -2.5f, 2, -0.5f}, c{-0.5f, 0, 0.5f, 0}, d{0, 1, 0, 0};
  FourShort s; if (apart == 1) memcpy(&s, p - 1, sizeof s); else s = FourShort{p[-apart], p[0], p[apart], p[2 * apart]};
  Four y = __builtin_convertvector(s, Four) * (((a * f + b) * f + c) * f + d); return (y[0] + y[1]) + (y[2] + y[3]);
}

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
    } else {
      u64 x = u64(at * 0x1p32); const u64 dx = u64(step * 0x1p32 + 0.5);                 // where we are in the recording: whole samples above, the fraction below
      if (ch == 1) for (int j = 0; j < run; j++, x += dx) l[i + j] = between(c.pcm + size_t(x >> 32), 1, float(u32(x)) * 0x1p-32f) * k;
      else for (int j = 0; j < run; j++, x += dx) { const i16* p = c.pcm + size_t(x >> 32) * 2; float f = float(u32(x)) * 0x1p-32f; l[i + j] = between(p, 2, f) * k; r[i + j] = between(p + 1, 2, f) * k; }
    }
    at += step * run; i += run;
  }
  for (int j = i; j < n; j++) { l[j] = 0; if (ch == 2) r[j] = 0; }
  v.at = at; return more;
}

// The sound reaches this ear `from` samples late at the start of the block and `to` samples late at the end.
static void arrive(const float* now, float* out, int n, float from, float to) {
  const int a = int(from), b = int(to); const float fa = from - float(a), fb = to - float(b), per = 1.0f / float(n); const float* p = now - a; const float* q = now - b;
  if (from == to) for (int i = 0; i < n; i++) out[i] = p[i] * (1 - fa) + p[i - 1] * fa;
  else for (int i = 0; i < n; i++) { float t = float(i + 1) * per; out[i] = (p[i] * (1 - fa) + p[i - 1] * fa) * (1 - t) + (q[i] * (1 - fb) + q[i - 1] * fb) * t; }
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
  float* outL = v.focus ? close[0] : bus[v.bus][0]; float* outR = v.focus ? close[1] : bus[v.bus][1]; float* toEcho = v.bus <= BUS_BODY || v.bus == BUS_VOICE ? echoIn : softEcho;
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
    const float de = (to.echo - h.echo) * per; float x[PAST + BLOCK], yl[BLOCK], yr[BLOCK];
    memcpy(x, v.past, sizeof v.past); memcpy(x + PAST, l, size_t(n) * sizeof(float)); memcpy(v.past, x + n, sizeof v.past);
    arrive(x + PAST, yl, n, h.lateL, to.lateL); arrive(x + PAST, yr, n, h.lateR, to.lateR);
    float a = v.dullL, b = v.dullR; const float ka = to.dullL, kb = to.dullR, qa = 1 - ka, qb = 1 - kb, qa2 = qa * qa, qb2 = qb * qb, qka = qa * ka, qkb = qb * kb; int i = 0;      // the far ear hears it duller
    for (; i + 1 < n; i += 2) {                                                          // two steps at once: the second doesn't have to wait for the first
      float a1 = qa * a + ka * yl[i], b1 = qb * b + kb * yr[i]; a = qa2 * a + (qka * yl[i] + ka * yl[i + 1]); b = qb2 * b + (qkb * yr[i] + kb * yr[i + 1]);
      yl[i] = a1; yr[i] = b1; yl[i + 1] = a; yr[i + 1] = b;
    }
    if (i < n) { yl[i] = a = qa * a + ka * yl[i]; yr[i] = b = qb * b + kb * yr[i]; }
    v.dullL = fabsf(a) < 1e-15f ? 0 : a; v.dullR = fabsf(b) < 1e-15f ? 0 : b; v.lastL = a * to.left; v.lastR = b * to.right;
    for (int j = 0; j < n; j++) outL[j] += yl[j] * (h.left + dl * float(j + 1));
    for (int j = 0; j < n; j++) outR[j] += yr[j] * (h.right + dr * float(j + 1));
    for (int j = 0; j < n; j++) toEcho[j] += l[j] * (h.echo + de * float(j + 1));
  }
  v.ears = to; v.peak = peak * maxf(to.left, to.right);
  if (!more) v.on = false;
}

// ---- The crowd: three beds (murmur, excited, roar), each heard from four sides of the ring at different moments of the recording

void Mixer::setBeds(const Clip* const* clips, const float* gains) {
  static const float pace[SPOTS] = {1, 0.95f, 1.045f, 0.975f};           // each side at its own speed: nobody hears the same whistle again from the next side, and the four never fall into step
  for (int b = 0; b < BEDS; b++) for (int s = 0; s < SPOTS; s++) {
    Voice& v = beds[b * SPOTS + s]; v = Voice(); if (!clips[b]) continue;
    float a = (s + 0.5f) * TAU / SPOTS; v.on = v.loop = true; v.bus = BUS_CROWD; v.clip = clips[b]; v.at = double(clips[b]->frames) * ((s * 5 + b * 2) % 12) / 12.0; v.pitch = pace[(s + b) % SPOTS];
    v.pos = {sinf(a) * 6.4f, 1.6f, cosf(a) * 6.4f}; v.nearD = 5; v.farD = 90; v.wet = 0.6f; v.gain = v.gainTo = 0; bedGain[b] = gains[b];
  }
}
void Mixer::crowdBed(int n) {
  float dt = float(n) / RATE; energy += (energyTo - energy) * damp(energyTo > energy ? 5.0f : 0.9f, dt); mood += (moodTo - mood) * damp(1.5f, dt); talk += (talkTo - talk) * damp(3.0f, dt); wander += dt;
  float e = energy, level = decibels(-15 + 12.5f * powf(sat(e), 0.75f)); if (e < 0.02f) level *= e * 50;
  float w[BEDS] = {(1 - 0.8f * smoothstepf(0.3f, 0.85f, e)) * talk, smoothstepf(0.12f, 0.5f, e) * (1 - 0.5f * smoothstepf(0.7f, 1.0f, e)) * sqrtf(talk), smoothstepf(0.55f, 1.0f, e)};      // a roar has no language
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

// ---- Putting the lot together. The crowd, the music and the place are soft: they make room for the fight and for words.

void Mixer::lot(int n) {
  crowdBed(n); const float dt = float(n) / RATE, per = 1.0f / n;

  // A big shot pushes them down for a blink, which makes it land harder.
  float hurt = 0; for (int i = 0; i < n; i++) hurt = maxf(hurt, fabsf(bus[BUS_FIGHT][0][i]) + fabsf(bus[BUS_FIGHT][1][i]));
  float hitTo = sat((hurt - 0.45f) / 0.8f), hit0 = hit; hit += (hitTo - hit) * damp(hitTo > hit ? 90.0f : 5.0f, dt);
  float soft[2][BLOCK], middle[2][BLOCK], sayNow = 0, bedNow = 0; const float crowd0 = decibels(-5 * hit0), rest0 = decibels(-3 * hit0), dCrowd = (decibels(-5 * hit) - crowd0) * per, dRest = (decibels(-3 * hit) - rest0) * per;
  for (int c = 0; c < 2; c++) {
    float a = crowd0, b = rest0; const float* people = bus[BUS_CROWD][c]; const float* music = bus[BUS_MUSIC][c]; const float* place = bus[BUS_WORLD][c]; const float* voice = bus[BUS_VOICE][c];
    for (int i = 0; i < n; i++) {
      a += dCrowd; b += dRest; float x = soft[c][i] = people[i] * a + (music[i] + place[i]) * b, m = middle[c][i] = softBand[c](x), v = sayBand[c](voice[i]);
      bedNow += m * m; sayNow += v * v;
    }
  }

  // A line is lost once the crowd comes within a few dB of it. So they give way by just what this line needs, half of it everywhere and half where words live, and the speaker raises his voice a little.
  sayNow *= per; bedNow *= per; bed += (bedNow - bed) * damp(bedNow > bed ? 30.0f : 4.0f, dt);
  if (sayNow > maxf(1e-5f, say * 0.04f)) { say += (sayNow - say) * damp(sayNow > say ? 10.0f : 4.0f, dt); talking = 0.35f; } else if ((talking -= dt) <= 0) say = talking = 0;      // short gaps between words don't count
  float need = talking > 0 ? clampf(kOver + 10 * log10f((bed + 1e-9f) / (say + 1e-9f)), 0, kMost) : 0, way0 = way; way += (need - way) * damp(need > way ? 28.0f : 2.4f, dt);
  struct Room { float voice, body, all, words, echo; };
  auto room = [](float db) { float louder = minf(0.2f * db, 2.5f), rest = db - louder; return Room{decibels(louder), decibels(-0.3f * rest), decibels(-0.5f * rest), decibels(-0.6f * rest) - 1, decibels(-rest)}; };
  Room r = room(way0), to = room(way); const Room d{(to.voice - r.voice) * per, (to.body - r.body) * per, (to.all - r.all) * per, (to.words - r.words) * per, (to.echo - r.echo) * per};
  for (int i = 0; i < n; i++) {
    r.voice += d.voice; r.body += d.body; r.all += d.all; r.words += d.words; r.echo += d.echo; echoIn[i] += softEcho[i] * r.echo;
    for (int c = 0; c < 2; c++) world[c][i] = bus[BUS_FIGHT][c][i] + bus[BUS_BODY][c][i] * r.body + bus[BUS_VOICE][c][i] * r.voice + (soft[c][i] + middle[c][i] * r.words) * r.all;
  }
  echo.add(echoIn, world[0], world[1], n);
  sink(n);
}

// ---- Everything

// How loud the whole game goes out. Console games aim for an average of about -24 LUFS, so nobody reaches for the remote between two of them; with a half this one
// comes to -21, in the story and in Versus. The room that gives lets a big right hand stand 1.5 dB further out of everything around it. A phone's speaker needs all it can get.
#ifdef DF_PS5
constexpr float kOut = 0.5f;
#else
constexpr float kOut = 1;
#endif

void Mixer::block(float* out, int n) {
  const float dt = float(n) / RATE, hold0 = hold; hold = holdTo > hold ? minf(holdTo, hold + dt / 0.06f) : maxf(holdTo, hold - dt / 0.06f);
  const bool still = hold0 >= 1 && hold >= 1;                                            // paused: only the menu moves, all the rest keeps its place
  for (auto& b : bus) for (auto& c : b) memset(c, 0, size_t(n) * sizeof(float));
  for (auto& c : close) memset(c, 0, size_t(n) * sizeof(float));
  memset(echoIn, 0, size_t(n) * sizeof(float)); memset(softEcho, 0, size_t(n) * sizeof(float));
  for (int i = 0; i < SLOTS; i++) {
    Voice& v = voices[i]; if (!v.on || (still && !ofTheMenu(v))) continue;
    render(v, n); loudness[i].store(v.peak, std::memory_order_relaxed); reached[i].store(v.clip ? float(v.at / v.clip->rate) : float(v.at / RATE), std::memory_order_relaxed);
    if (!v.on) finished[i].store(v.id, std::memory_order_release);
  }
  if (still) for (auto& c : world) memset(c, 0, size_t(n) * sizeof(float)); else lot(n);

  float open = 1 - smooth01(hold0); const float dOpen = (1 - smooth01(hold) - open) / n, dv = (volumeTo - volume) * damp(12, dt) / n, die = 0.985f;
  for (int i = 0; i < n; i++) {
    open += dOpen; volume += dv; popL *= die; popR *= die;
    const float all = volume * kOut; out[i * 2] = ((world[0][i] + close[0][i]) * open + bus[BUS_UI][0][i] + popL) * all; out[i * 2 + 1] = ((world[1][i] + close[1][i]) * open + bus[BUS_UI][1][i] + popR) * all;
  }
  if (fabsf(popL) + fabsf(popR) < 1e-7f) popL = popR = 0;
  limiter.run(out, n);
}

void Mixer::mix(float* stereo, int frames) {
  take();
  while (frames > 0) { int n = frames < BLOCK ? frames : BLOCK; block(stereo, n); stereo += n * 2; frames -= n; }
}

void Mixer::pass(int frames) {
  take(); hold = holdTo;
  for (int i = 0; i < SLOTS; i++) {
    Voice& v = voices[i]; if (!v.on || (hold >= 1 && !ofTheMenu(v))) continue;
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
