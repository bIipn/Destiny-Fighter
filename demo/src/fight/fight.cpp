// The heart of the rules: the round, Boone's buttons, footwork, fists and breath.
// Wrestling is in tied.cpp, Truck's mind in truck.cpp, round one's hidden lesson in lesson.cpp, the lot's opinion in crowd.cpp.
#include <type_traits>
#include "fight/tuning.h"

namespace fight {

static_assert(std::is_trivially_copyable_v<Fight>, "copying a Fight is how a retry works");

static constexpr u32 SLIPS = PRESS_SLIP | PRESS_SLIP_LEFT | PRESS_SLIP_RIGHT;
static vec3 stick(const Input& in) { vec3 m = flat(in.move); float l = length(m); return l > 1 ? m * (1 / l) : m; }

// ---------------------------------------------------------------- the round
void Fight::begin(const Setup& s) {
  *this = Fight();
  setup = s; rng = Rng(s.seed); round = s.round < 1 ? 1 : s.round > 3 ? 3 : s.round;
  lesson = s.teach && round == 1 ? L_CIRCLE : L_OFF;
  reads = lesson == L_OFF ? 1 : 0;
  if (s.truckTired) f[TRUCK].stamina = TIRED_START;
  toTheMarks(); gauge();
}

void Fight::freshen(const Setup& s) { setup = s; rng = Rng(s.seed); }

void Fight::nextRound(Corner c) {
  if (phase != PH_BREAK) return;
  round++; advice = c; lesson = L_OFF; if (reads == 0) reads = 1;
  Fighter &b = f[BOONE], &t = f[TRUCK];
  b.stamina = minf(1, b.stamina + BREAK_BOONE); b.head = clampf(b.head - BREAK_HEAD, 0, FIT_TO_GO); b.body = maxf(0, b.body - 0.10f);
  const float fullest = FULLEST[round - 1] * (setup.truckTired ? 0.8f : 1.0f);
  t.stamina = maxf(t.stamina, minf(fullest, t.stamina + BREAK_TRUCK)); t.head = maxf(0, t.head - 0.05f);
  toTheMarks(); gauge();
}

// A man is finished standing up when his head has had enough, and Truck on his back when it hurts too much: the bar runs out for whichever comes first.
float Fight::health(Who who) const {
  const float standing = 1 - sat(f[who].head); if (who == BOONE) return standing;
  return f[TRUCK].state == P_TAP || f[TRUCK].state == P_RELEASE || f[TRUCK].state == P_LATE || f[TRUCK].state == P_KO_GROUND ? 0 : standing * (1 - sat(pain / quits()));
}

// Both men on their marks, facing each other, with a clean slate for the round.
void Fight::toTheMarks() {
  phase = PH_FIGHT; clock = ROUND_SECONDS; rung = false;
  for (int i = 0; i < 2; i++) {
    enter(Who(i), S_IDLE); f[i].vel = {}; f[i].balance = 1; f[i].guard = false; f[i].pos = {0, 0, i ? 1.6f : -1.6f}; f[i].yaw = i ? PI : 0; effort[i] = 0;
  }
  held = 0; lunge = guardFor = slipSpam = open = shrug = plant = lull = 0; freeze = 0; knock[0] = knock[1] = {}; stillFor = 0; sure = tellIsOut = false;
  plan = T_STALK; planFor = 0; wait = 45; next = MV_PAW; due = maxf(DUE_BELL, rng.range(DUE[round - 1][0], DUE[round - 1][1]) * 0.6f); anger = 0; windedWait = 0;
  base = 1; choke = 0; pain *= PAIN_KEPT; read = readGoal = 0; timeScale = 1; prompt = PR_NONE; promptAge = 0;
  if (round == 3 && rng.f() < 0.6f) { plan = T_CHARGE; planFor = 90; }                       // the last one: sometimes he comes straight out swinging
}

void Fight::step(const Input& in) {
  numEv = 0; tick++; promptAge++;
  for (Fighter& x : f) x.frame++;
  if (phase != PH_FIGHT) { close(); gauge(); return; }
  if (!rung) { rung = true; emit(E_BELL); }
  remember(in);
  if (together(f[BOONE].state)) tiedUp(in); else onTheFeet(in);
  breathe();
  teach();
  prompts();
  lot();
  runClock();
  slowTime();
  gauge();
}

// The fight is decided, but a man still has to fall down, or climb off. phase turns to PH_OVER when that is done.
void Fight::finish(Result r) {
  result = r; read = readGoal = 0; plant = 0; tellIsOut = false;
  if (r >= R_LOSE_KO) miss = whatWentWrong();
}

// After the bell: nothing more can happen, but frames keep counting so whoever is watching can let a pose run out.
void Fight::close() {
  for (Fighter& x : f) { x.vel = {}; if (x.length && x.frame > x.length - 1) x.frame = x.length - 1; }
  prompt = PR_NONE; read = readGoal = 0; timeScale = 1;
}

void Fight::runClock() {
  const State s = f[BOONE].state;
  stats.seconds += DT;
  if (result != R_NONE) {
    const int down = f[BOONE].state == S_KO ? f[BOONE].frame : f[TRUCK].state == S_KO ? f[TRUCK].frame : -1;
    const bool done = together(s) ? f[BOONE].length && f[BOONE].frame >= f[BOONE].length - 1 : down >= KO_DOWN;
    if (done) { phase = PH_OVER; prompt = PR_NONE; emit(E_OVER); }
    return;
  }
  if (s == P_TAP) return;
  const float before = clock; clock -= CLOCK_RATE * DT;
  if (before > 10 && clock <= 10) emit(E_TEN_SECONDS);
  if (clock > 0) return;
  clock = 0; emit(E_ROUND_END); prompt = PR_NONE; read = readGoal = 0; timeScale = 1;
  if (round < 3) { phase = PH_BREAK; return; }
  judge(); phase = PH_OVER; emit(E_OVER);
}

// The Read and hit-stop both work by asking the game to call step() less often.
void Fight::slowTime() {
  if (phase != PH_FIGHT) return;
  const float real = DT / timeScale;                                   // how long the last step took for the player
  if (read < readGoal) read = minf(readGoal, read + real / READ_IN);
  else if (read > readGoal) read = maxf(readGoal, read - real / readFade);
  timeScale = lerpf(1, SLOWEST, read);
  for (const Fighter& x : f) if (x.state == S_KO || x.state == P_KO_GROUND) timeScale = lerpf(0.4f, 1, smoothstepf(6, 60, float(x.frame)));     // and so does a man going down
  if (freeze > DT) timeScale = DT / freeze;                             // one step that takes this long
  freeze = 0;
}

// ---------------------------------------------------------------- small helpers
void Fight::emit(Ev type, Who who, float power, int dir, Move move, vec3 pos) { if (numEv < 32) ev[numEv++] = {type, who, move, dir, power, pos}; }

void Fight::enter(Who who, State s, int length, int dir) {
  Fighter& x = f[who]; x.state = s; x.frame = 0; x.length = length; x.hitFrame = 0; x.dir = dir; x.move = MV_NONE;
}

void Fight::shove(Who who, vec3 dir, float metres) { knock[who] += dir * (metres * KNOCK_FADES); }
void Fight::spend(Who who, float amount) { f[who].stamina = maxf(0, f[who].stamina - amount); effort[who] = minf(1, effort[who] + amount * 2.5f); }

float Fight::gap() const { return length(flat(f[TRUCK].pos - f[BOONE].pos)); }

// How far off to one side the other man is from where this one faces: positive to his own right.
float Fight::bearing(Who who) const { return -wrapPi(yawOf(f[1 - who].pos - f[who].pos) - f[who].yaw); }

// A tired man hits softer and moves slower. Truck keeps more of his weight behind it than Boone does.
float Fight::strength(Who who) const { return who == BOONE ? lerpf(0.45f, 1, smoothstepf(0.02f, 0.45f, f[who].stamina)) : lerpf(0.60f, 1, smoothstepf(0.04f, 0.38f, f[who].stamina)); }
float Fight::pace(Who who) const {
  const float fresh = smoothstepf(0.04f, 0.38f, f[who].stamina);
  return who == BOONE ? lerpf(0.76f, 1, fresh) * (advice == C_JAB_AND_MOVE ? 1.10f : 1) : lerpf(0.68f, 1, fresh);
}

// ---------------------------------------------------------------- buttons
void Fight::remember(const Input& in) {
  if (in.press) { held = in.press; heldFor = 0; }
  else if (held && ++heldFor > BUFFER && !((held & SLIPS) && incoming())) held = 0;            // a slip pressed under a coming punch is never forgotten: he goes the moment he can
}
bool Fight::pressed(u32 buttons) { if (!(held & buttons)) return false; held = 0; return true; }

// The frame of whatever Boone is doing from which this button can cut in.
int Fight::cutIn(u32 button) const {
  const Fighter& b = f[BOONE]; const bool away = button & (SLIPS | PRESS_SHOOT);
  switch (b.state) {
    case S_IDLE: return 0;
    case S_ATTACK: {
      const int weary = (b.length - b.hitFrame - BLOW[b.move].afterMiss) / (away ? 3 : 1);
      if (b.move == MV_JAB) return b.hitFrame + weary + (button & PRESS_JAB ? 9 : 1);     // jab into right, slip or shot; a second jab takes a little longer
      return b.hitFrame + weary + (away ? 7 : button & PRESS_JAB ? 13 : 20);
    }
    case S_SLIP: return button & PRESS_SHOOT ? 7 : button & PRESS_RIGHT ? 8 : button & PRESS_JAB ? 12 : b.length - 3;
    case S_HIT: return HURT_FREE[b.hurt] + (away ? 0 : 4);
    case S_GUARD_HIT: return b.length >= GUARD_BLOWN ? GUARD_BLOWN_FREE : GUARD_HIT_FREE;
    case S_SHOVED: return SHOVED_FREE + (away ? 0 : 6);
    default: return NEVER;
  }
}

// Frames until Truck's fist arrives, or 0 if none is on the way.
int Fight::incoming() const { const Fighter& t = f[TRUCK]; return t.state == S_ATTACK && t.frame < t.hitFrame ? t.hitFrame - t.frame : 0; }

// Frames until Boone could slip. Truck never starts a punch that a quick man could not answer.
int Fight::freeIn() const { const int at = cutIn(PRESS_SLIP); return at >= NEVER ? NEVER : at > f[BOONE].frame ? at - f[BOONE].frame : 0; }

void Fight::control(const Input& in) {
  Fighter& b = f[BOONE]; const bool stillUnder = b.state == S_SLIP && incoming() && b.frame + incoming() <= slipTo;
  if (stillUnder) { if (held) heldFor = 0; b.guard = false; return; }                     // keep the button for when the punch has gone by
  const int n = b.frame;
  if ((held & SLIPS) && n >= cutIn(PRESS_SLIP)) { const u32 how = held; held = 0; slip(how, in); return; }
  if (n >= cutIn(PRESS_SHOOT) && pressed(PRESS_SHOOT)) { if (gap() <= SHOT_FROM) { shoot(); return; } enter(BOONE, S_IDLE); lunge = LUNGE; }
  if (n >= cutIn(PRESS_RIGHT) && pressed(PRESS_RIGHT)) { punch(MV_RIGHT); return; }
  if (n >= cutIn(PRESS_JAB) && pressed(PRESS_JAB)) { punch(MV_JAB); return; }
  if (lunge > 0) {
    lunge--;
    if (b.state != S_IDLE) lunge = 0;
    else if (gap() <= SHOT_FROM) { shoot(); return; }
  }
  const bool can = b.state == S_IDLE || b.state == S_GUARD_HIT || ((b.state == S_ATTACK || b.state == S_HIT || b.state == S_SHOVED) && n >= cutIn(PRESS_SLIP) + 2);
  b.guard = in.guard && can && lunge == 0;                                                // nobody runs in to shoot with his hands on his forehead
  guardFor = b.guard ? guardFor + 1 : 0;
  if (b.guard && b.state != S_IDLE && b.state != S_GUARD_HIT) enter(BOONE, S_IDLE);
}

void Fight::punch(Move m) {
  Fighter& b = f[BOONE]; const Blow& w = BLOW[m]; const float weary = 1 - smoothstepf(0, ARMS_GO, b.stamina); const int slow = int(float(WEARY[0]) * weary);
  enter(BOONE, S_ATTACK, w.hit + slow + w.afterMiss + int(float(WEARY[1]) * weary)); b.move = m; b.hitFrame = w.hit + slow; b.guard = false; guardFor = lunge = 0; stepLeft[BOONE] = w.step;
  spend(BOONE, w.cost * (m == MV_JAB && advice == C_JAB_AND_MOVE ? 0.7f : 1)); stillFor = 0; slipSpam = 0;
  (m == MV_JAB ? stats.jabs : stats.rights)++;
}

void Fight::slip(u32 how, const Input& in) {
  Fighter& b = f[BOONE]; const Fighter& t = f[TRUCK];
  const vec3 to = normalize(flat(t.pos - b.pos)), m = stick(in); const float ahead = dot(m, to), side = dot(m, rightOf(yawOf(to)));
  const int coming = incoming(), from = !coming ? 0 : t.move == MV_WIDE_RIGHT ? -1 : t.move == MV_HOOK ? 1 : 0;      // which side the punch comes from
  int dir = from ? from : -1;                                                        // the plain button always goes under whatever is coming, wherever his feet were taking him
  const bool walking = how & PRESS_SLIP_LEFT ? side < -0.4f : side > 0.4f;                // Circle pressed while circling: the stick is steering his feet, not choosing a side
  if (how & PRESS_SLIP_LEFT && !(from && walking)) dir = -1;
  else if (how & PRESS_SLIP_RIGHT && !(from && walking)) dir = 1;
  else if (!from && fabsf(side) > 0.5f && fabsf(side) >= fabsf(ahead)) dir = side < 0 ? -1 : 1;
  else if (!from && ahead < -0.6f) dir = 0;
  // Press it on the crunch and he stays down until the punch has gone by.
  const bool tired = b.stamina < 0.15f; const float hold = t.move == MV_WIDE_RIGHT ? 90 : SLIP_HOLD * setup.slipWindow;
  slipFrom = int(float(SLIP_FROM) / setup.slipWindow) + (tired ? 1 : 0); slipTo = SLIP_TO; lateSlip = coming <= SLIP_LATE; under = dir == from;
  if (coming > slipTo && float(coming) <= hold && slipSpam < 3) slipTo = coming + 1;              // a man who ducks at everything gets timed
  enter(BOONE, S_SLIP, SLIP + slipTo - SLIP_TO + (tired ? 8 : 0), dir); b.guard = false; guardFor = lunge = 0; stillFor = 0;
  if (!coming) slipSpam++;
  spend(BOONE, SLIP_COST * (1 + 0.5f * minf(4, float(slipSpam))));
}

// When does going for the legs work? When he is swinging, off balance, hurt, or empty.
bool Fight::truckOpen() const {
  const Fighter& t = f[TRUCK];
  if (sure) return false;
  if (open > 0 || t.state == S_WINDED || t.state == S_SHOVED || t.balance < 0.3f || (t.stamina < GASSED && f[BOONE].stamina > GASSED)) return true;
  if (t.state == S_HIT) return t.hurt == HURT_STAGGER || (t.hurt == HURT_HEAVY && t.length > ROCKED && t.frame < 36);
  return t.state == S_ATTACK && t.move == MV_WIDE_RIGHT && incoming() > 0 && incoming() <= 16;                          // under the punch, not before it
}

void Fight::shoot() {
  Fighter &b = f[BOONE], &t = f[TRUCK];
  const bool works = truckOpen(); const vec3 to = normalize(flat(t.pos - b.pos)); const float off = gap() - SHOT_DIST;
  spend(BOONE, SHOT_COST * (advice == C_STAY_ON_TOP ? 0.6f : 1)); stats.shots++; lunge = 0; stillFor = 0;
  if (incoming()) emit(E_WHIFF, TRUCK, BLOW[t.move].power, 0, t.move, b.pos + vec3{0, 1.7f, 0});
  if (works && tellIsOut) stats.tellsHeard++;
  tellIsOut = false; plant = open = 0; readGoal = 0; readFade = 0.15f;
  anchorYaw = yawOf(to); anchor = b.pos + to * (off > 0 ? off : off * 0.5f);         // Boone makes up the distance; the big man stays put
  tie(works ? P_SHOT : P_STUFF, works ? F_SHOT : F_STUFF);
  emit(E_SHOT, BOONE, works ? 1.0f : 0.5f, 0, MV_NONE, b.pos);
  if (!works) { blame[MISS_EARLY_SHOT] += 0.10f; }
}

// ---------------------------------------------------------------- one step on the feet
void Fight::onTheFeet(const Input& in) {
  Fighter &b = f[BOONE], &t = f[TRUCK];
  for (Fighter& x : f) if (x.state != S_KO && x.length && x.frame >= x.length) enter(Who(&x - f), S_IDLE);
  if (b.state == S_KO || t.state == S_KO) {                            // somebody is going down. The other one just watches
    for (Fighter& x : f) { x.vel = x.vel * 0.9f; x.pos += (x.vel + knock[&x - f]) * DT; knock[&x - f] *= 0.86f; x.guard = false; if (x.state != S_KO && x.state != S_IDLE && x.state != S_ATTACK) enter(Who(&x - f), S_IDLE); }
    theFence(BOONE); theFence(TRUCK); return;
  }
  think();
  control(in);
  if (together(b.state)) { place(); return; }
  for (int i = 0; i < 2; i++) {                                        // the arm starts to move nine frames before it lands
    const Fighter& x = f[i]; const int starts = x.hitFrame > 9 ? x.hitFrame - 9 : 0;
    if (x.state == S_ATTACK && x.frame == starts) emit(E_SWING, Who(i), BLOW[x.move].power, 0, x.move, x.pos + vec3{0, 1.5f, 0});
  }
  const bool boones = b.state == S_ATTACK && b.frame == b.hitFrame, trucks = t.state == S_ATTACK && t.frame == t.hitFrame;
  footwork(in);
  if (boones) contact(BOONE);
  if (trucks && t.state == S_ATTACK) contact(TRUCK);                   // unless Boone's got there on the same frame and stopped him
  if (!together(b.state) && b.state != S_KO) { theFence(BOONE); theFence(TRUCK); }
}

// ---------------------------------------------------------------- footwork
void Fight::footwork(const Input& in) {
  Fighter &b = f[BOONE], &t = f[TRUCK];
  const vec3 to = normalize(flat(t.pos - b.pos)), side = rightOf(yawOf(to)), m = stick(in);
  const float ahead = dot(m, to), across = dot(m, side);
  const vec3 steer = to * (ahead * (ahead > 0 ? SPEED_IN : SPEED_BACK)) + side * (across * SPEED_SIDE);
  const vec3 was = b.pos;

  // Boone
  float ease = SPEED_EASE; vec3 want;
  switch (b.state) {
    case S_IDLE: want = lunge > 0 ? to * SPEED_LUNGE : steer * (pace(BOONE) * (b.guard ? GUARD_PACE : 1)); break;
    case S_GUARD_HIT: want = steer * (pace(BOONE) * (b.guard ? GUARD_PACE : 1)) * 0.4f; ease = 9; break;
    case S_ATTACK: if (b.frame > b.hitFrame) want = steer * (0.5f * pace(BOONE)); break;
    case S_SLIP: {
      if (b.frame <= 14) want = (b.dir ? side * (1.15f * b.dir) : to * -1.7f) * pace(BOONE);
      const float d = gap(); if (d < 1.12f) want += to * -0.9f;                     // make the room the double-leg needs
    } break;
    default: ease = b.state == S_SHOVED ? 3.5f : 6.0f; if (b.frame > HURT_FREE[HURT_LIGHT] && b.state == S_HIT) want = steer * 0.35f; break;
  }
  if (b.state == S_ATTACK && b.frame <= b.hitFrame) stepIn(BOONE); else b.vel += (want - b.vel) * damp(ease, DT);

  // Truck
  if (t.state == S_ATTACK && t.frame <= t.hitFrame) stepIn(TRUCK);
  else { const bool own = t.state == S_IDLE; t.vel += ((own ? walk : vec3{}) - t.vel) * damp(own ? 7.0f : 5.0f, DT); }

  const float close = gap(); if (close < ELBOW_ROOM && b.state != S_SLIP) b.pos -= to * ((ELBOW_ROOM - close) * 11 * DT);       // hands and forearms keep a man off before the bodies touch
  b.pos += (b.vel + knock[BOONE]) * DT; t.pos += (t.vel + knock[TRUCK]) * DT;
  for (vec3& k : knock) k *= 1 - damp(KNOCK_FADES, DT);
  keepApart();

  turn(BOONE, b.state == S_HIT ? 2.0f : TURN_BOONE, 14);
  const bool chasing = plan == T_CHARGE || lesson == L_CAUGHT || (lesson == L_READ && lessonFor > 240);
  float quick = 0.5f;
  if (sure) quick = 3.0f;
  else if (t.state == S_ATTACK) quick = t.frame < t.hitFrame - 8 ? TURN_LOADING : t.frame > t.hitFrame + 20 ? 0.8f : 0;       // once the fist is on its way he can't steer it
  else if (t.state == S_IDLE) quick = chasing ? TURN_CHASE : TURN_TRUCK * pace(TRUCK);
  turn(TRUCK, quick, 5);

  // How far round him has Boone walked, and has he been standing there like a mailbox?
  const vec3 r0 = flat(was - t.pos), r1 = flat(b.pos - t.pos);
  if (b.state == S_IDLE) circled += wrapPi(yawOf(r1) - yawOf(r0));
  if (b.state == S_IDLE && length(b.vel) < 0.35f) stillFor += DT; else if (b.state != S_HIT && b.state != S_GUARD_HIT) stillFor = 0;
}

// A punch carries its man forward, up to a limit, so that it arrives at its proper distance.
void Fight::stepIn(Who who) {
  Fighter& x = f[who]; const Blow& w = BLOW[x.move]; const int left = x.hitFrame - x.frame + 1;
  const vec3 dir = who == BOONE ? normalize(flat(f[TRUCK].pos - x.pos)) : yawDir(x.yaw);
  const float goal = who == BOONE ? STRAIGHT_AT : w.reach - 0.20f, need = gap() - goal;
  float go = 0;
  if (who == BOONE || left <= 22 || sure) go = clampf(need / float(left), who == BOONE ? -0.035f : 0, sure ? 0.05f : 0.046f);
  if (go > stepLeft[who]) go = stepLeft[who];
  stepLeft[who] -= fabsf(go);
  x.vel += (dir * (go / DT) - x.vel) * (who == BOONE ? 0.6f : 0.3f);
}

void Fight::turn(Who who, float fastest, float gain) {
  Fighter& x = f[who]; const float off = wrapPi(yawOf(f[1 - who].pos - x.pos) - x.yaw);
  x.yaw = wrapPi(x.yaw + clampf(off * gain, -fastest, fastest) * DT);
}

// Two men can't stand in the same place. The lighter one gives most of the ground.
void Fight::keepApart() {
  Fighter &b = f[BOONE], &t = f[TRUCK];
  const auto inside = [](vec3& p) { const float r = length(p); if (r > CIRCLE) p *= CIRCLE / r; };
  inside(b.pos); inside(t.pos);
  float d = gap(); if (d >= CLOSEST) return;
  vec3 out = d > 1e-4f ? flat(b.pos - t.pos) * (1 / d) : yawDir(t.yaw);
  b.pos += out * ((CLOSEST - d) * 0.75f); t.pos -= out * ((CLOSEST - d) * 0.25f); inside(b.pos);
  d = gap(); if (d < CLOSEST) { t.pos = b.pos - normalize(flat(b.pos - t.pos)) * CLOSEST; }
  const float into = dot(b.vel, out); if (into < 0) b.vel -= out * into;
}

// The crowd is the fence: hands shove whoever backs into it. But while everybody waits for that right hand they only hold him.
void Fight::theFence(Who who) {
  Fighter& x = f[who]; const float r = length(x.pos); if (r < CIRCLE - 0.03f) return;
  if (r > CIRCLE) x.pos *= CIRCLE / r;
  if (who == BOONE && (plant > 0 || tellIsOut)) { const vec3 out = x.pos * (1 / r); x.vel -= out * maxf(0, dot(x.vel, out)); return; }
  if (x.state != S_IDLE && x.state != S_GUARD_HIT) return;
  enter(who, S_SHOVED, SHOVED); x.vel = x.pos * (-2.7f / r); x.guard = false; x.balance = maxf(0, x.balance - 0.35f); spend(who, 0.06f); lunge = 0;
  emit(E_SHOVE, who, 0.8f, 0, MV_NONE, x.pos + vec3{0, 1.2f, 0});
}

// ---------------------------------------------------------------- fists
// Does it reach? 0 or less is a miss, up to 1 is flush. Truck's right swings wide: it reaches further on his own right side than on his left.
float Fight::reachOf(Who who) const {
  const Fighter& x = f[who]; const float off = bearing(who), d = gap(), reach = BLOW[x.move].reach;
  if (sure && who == TRUCK) return d < 2.0f ? 1.0f : 0.0f;
  float r = reach; bool faces = fabsf(off) < 0.45f;
  if (who == BOONE) r += 0.05f + (advice == C_JAB_AND_MOVE && x.move == MV_JAB ? 0.08f : 0);
  if (x.move == MV_WIDE_RIGHT) { r += 0.24f * sinf(clampf(off * 1.5f, -PI / 2, PI / 2)); faces = off > -0.95f && off < 1.35f; }
  if (x.move == MV_HOOK) { r -= 0.18f * sinf(clampf(off * 1.5f, -PI / 2, PI / 2)); faces = off > -1.2f && off < 0.7f; }
  if (!faces || d > r) return 0;
  return minf(1, 0.35f + (r - d) / 0.15f * 0.65f);
}

// From straight in front he can see them coming and takes some on his forearms. Come from the side, or put a jab in front of the right hand, and they get through.
float Fight::picksOff(Move m) const {
  const Fighter& t = f[TRUCK]; const bool busy = t.state != S_IDLE || plant > 0 || open > 0 || (lesson != L_OFF && lesson < L_SPAR) || (m == MV_RIGHT && lull < 26);
  return busy ? 0 : PICKS_OFF * sat(1.4f - fabsf(bearing(TRUCK)) / 0.28f) * smoothstepf(0.10f, 0.45f, t.stamina);
}

void Fight::contact(Who who) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const Move m = f[who].move; const float q = reachOf(who); const Blow& w = BLOW[m];
  if (who == BOONE) {
    if (q <= 0) { emit(E_WHIFF, BOONE, w.power, 0, m, b.pos + vec3{0, 1.6f, 0}); return; }
    const bool picked = rng.f() < picksOff(m); lull = 0;                                   // in this order: picksOff() wants to know what came just before
    if (!picked) { hurtTruck(m, q); return; }
    emit(E_BLOCK, BOONE, w.power * 0.7f, 0, m, lerp(b.pos, t.pos, 0.72f) + vec3{0, 1.62f, 0}); spend(TRUCK, w.cost * 0.2f); anger = minf(1, anger + 0.04f);
    freeze = FREEZE_BLOCK; shove(TRUCK, normalize(flat(t.pos - b.pos)), KNOCK_BLOCK);
    return;
  }

  const bool big = m == MV_WIDE_RIGHT, away = !sure && b.state == S_SLIP && b.frame >= slipFrom && b.frame <= slipTo;
  if (!away && q > 0) { t.length = t.hitFrame + w.afterHit; hurtBoone(m, q); tellIsOut = sure = false; readGoal = 0; readFade = 0.05f; if (big) wait = wait > 78 ? wait : 78; return; }

  // He misses, and a big man who misses has to go and get his balance back.
  const bool clean = away && q > 0; const vec3 over = b.pos + vec3{0, 1.6f, 0};
  t.length = t.hitFrame + w.afterMiss + (big ? int(14 * (1 - strength(TRUCK)) / 0.4f) : 0);
  if (big) {
    t.balance = maxf(0, t.balance - 0.30f); spend(TRUCK, 0.022f); readGoal = 0; readFade = clean ? 0.10f : 0.35f;
    open = !clean || !under ? OPEN_WIDE : lateSlip ? OPEN_LATE : OPEN; if (advice == C_MAKE_HIM_MISS) open += A_BEAT_LONGER; if (lesson == L_READ) open = 70;
    if (tellIsOut) { stats.tellsHeard++; missedInARow = 0; }
  } else if (clean) open = m == MV_HOOK ? 20 : 10;
  tellIsOut = sure = false; slipSpam = 0;
  if (clean && big) { stats.slips++; emit(E_SLIPPED, BOONE, 1, b.dir, m, over); }
  else emit(E_WHIFF, TRUCK, w.power, 0, m, over);
}

void Fight::hurtBoone(Move m, float q) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const Blow& w = BLOW[m]; const bool big = m == MV_WIDE_RIGHT;
  const int side = big ? -1 : m == MV_HOOK ? 1 : 0;
  const vec3 away = normalize(flat(b.pos - t.pos)), push = normalize(away + rightOf(b.yaw) * (-0.5f * side)), at = b.pos + vec3{0, 1.62f, 0} - away * 0.12f;
  float hurt = w.damage * q * lerpf(1, strength(TRUCK), 0.6f) * rng.range(0.92f, 1.08f) * MEANER[round - 1];
  float power = w.power * lerpf(0.5f, 1, q);
  const bool low = m == MV_HOOK && b.guard && !sure && rng.f() < 0.35f;                  // a guard held high leaves the ribs
  const bool blocked = b.guard && guardFor >= 3 && !low && !sure && b.stamina > 0.03f;         // empty, and his hands get knocked aside

  if (blocked) {
    hurt *= big ? 0.42f : 0.25f; b.balance = maxf(0, b.balance - w.shake * 0.7f); spend(BOONE, big ? 0.15f : 0.03f);
    emit(E_BLOCK, TRUCK, power, side, m, at);
  } else {
    b.balance = maxf(0, b.balance - w.shake); spend(BOONE, low ? 0.12f : big ? 0.08f : 0.02f);
    emit(E_HIT, TRUCK, power, side, m, low ? b.pos + vec3{0, 1.15f, 0} : at); stats.taken++;
  }
  if (sure) hurt = minf(0.18f, maxf(0, 0.72f - b.head));                                  // the one in the lesson hurts, but it never ends it
  freeze = big ? (blocked ? FREEZE_BLOCK_BIG : FREEZE_HEAVY) : blocked ? FREEZE_BLOCK : m == MV_HOOK ? FREEZE_RIGHT : FREEZE_JAB;

  // Who is to blame, for Lonnie
  if (!sure) {
    const bool jabs = stats.jabs >= 3 + int(stats.seconds / 12);                          // the small ones find a man who never sticks the jab out, or one who stays in front of him
    const Miss why = stillFor > 0.6f ? MISS_MAILBOX : big ? MISS_SLIP : jabs ? MISS_MAILBOX : MISS_NO_JAB;
    blame[why] += hurt; if (big && !jabs) blame[MISS_NO_JAB] += hurt * 0.8f;
    if (big && tellIsOut) { stats.tellsMissed++; missedInARow++; }
  }
  if (!sure) hurt *= lerpf(1, HANGING_ON, sat(b.head * 1.6f - 0.6f));
  if (low) b.body = minf(1, b.body + hurt); else b.head += hurt;
  scored[TRUCK] += hurt; shrug = shrug > 10 ? shrug : 10; lunge = 0; b.guard = b.guard && blocked;

  if (b.head >= 1) {
    if (blocked || (!big && m != MV_HOOK)) b.head = 0.985f;                               // a tap doesn't finish a man, and neither does a blocked one
    else { b.head = 1; enter(BOONE, S_KO, 0, side); b.hurt = HURT_HEAVY; b.vel = push * 1.6f; freeze = FREEZE_KO; emit(E_KO, BOONE, 1, side, m, at); finish(R_LOSE_KO); return; }
  }
  if (blocked && (!big || b.balance > 0.25f)) { enter(BOONE, S_GUARD_HIT, big ? GUARD_BLOWN : GUARD_HIT, side); b.vel = push * (big ? 2.4f : 0.6f); return; }
  Hurt h = low ? HURT_BODY : big || (m == MV_HOOK && q > 0.6f) ? HURT_HEAVY : HURT_LIGHT;
  if (big && q < 0.6f) h = HURT_LIGHT;
  if (h == HURT_HEAVY && big && (sure || b.balance <= 0.05f || b.head > 0.8f || blocked)) h = HURT_STAGGER;
  enter(BOONE, S_HIT, HURT_LENGTH[h], side); b.hurt = h; b.vel = push * HURT_PUSH[h]; if (h == HURT_STAGGER) b.balance = 0.5f;
}

// Nothing lands on him without showing. He is stopped, rocked or staggered when it is a good one, and when he walks straight through it he is still moved, and the game snaps his head back on top of whatever he is doing.
void Fight::hurtTruck(Move m, float q) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const Blow& w = BLOW[m];
  const bool missedBig = t.state == S_ATTACK && t.move == MV_WIDE_RIGHT && t.frame > t.hitFrame && t.length > t.hitFrame + BLOW[MV_WIDE_RIGHT].afterHit;
  const bool counter = m == MV_RIGHT && (open > 0 || t.state == S_WINDED || missedBig), clean = m == MV_RIGHT && q > 0.5f;
  const int side = m == MV_RIGHT ? -1 : 0;
  const vec3 away = normalize(flat(t.pos - b.pos)), at = t.pos + vec3{0, 1.74f, 0} - away * 0.14f;
  float hurt = w.damage * lerpf(0.6f, 1, q) * strength(BOONE) * (counter ? COUNTER : 1) * (m == MV_JAB && advice == C_JAB_AND_MOVE ? 1.35f : 1) * (t.stamina < 0.3f ? 1.2f : 1);
  scored[BOONE] += hurt; if (!counter) hurt *= 1 - IRON_CHIN * t.head;                      // he can be marked up all night with straight punches and still be there
  (m == MV_JAB ? stats.jabsLanded : stats.rightsLanded)++;
  t.balance = maxf(0, t.balance - w.shake * (counter ? 2.4f : 1)); spend(TRUCK, m == MV_JAB ? 0.004f : 0.012f);
  t.head += hurt; anger = minf(1, anger + (m == MV_JAB ? 0.10f : 0.18f));
  const bool staggered = t.balance <= 0.02f && m == MV_RIGHT;
  freeze = m == MV_JAB ? FREEZE_JAB : counter || staggered ? FREEZE_HEAVY : FREEZE_RIGHT;
  shove(TRUCK, away, m == MV_JAB ? KNOCK_JAB : staggered ? KNOCK_STAGGER : counter ? KNOCK_COUNTER : KNOCK_RIGHT * q);
  if (t.head >= 1) {                                                                      // a chin that has survived a hundred parking lots: only a right hand puts it out, never a jab
    if (m == MV_RIGHT) {
      emit(E_HIT, BOONE, 1, side, m, at);
      t.head = 1; enter(TRUCK, S_KO, 0, side); t.hurt = HURT_HEAVY; t.vel = away * 0.5f; freeze = FREEZE_KO; plant = 0; emit(E_KO, TRUCK, 1, side, m, at); finish(R_WIN_KO); return;
    }
    t.head = 0.98f;
  }
  const Hurt h = staggered ? HURT_STAGGER : counter || clean ? HURT_HEAVY : HURT_LIGHT; const bool plain = h == HURT_LIGHT || (h == HURT_HEAVY && !counter);
  const bool stopsHisPaw = t.state == S_ATTACK && t.move == MV_PAW && t.frame < t.hitFrame, free = t.state == S_IDLE || t.state == S_TAUNT;
  const bool walksThrough = plain && (shrug > 0 || plant > 0 || !(free || stopsHisPaw));                 // he has his chin down, or he is in the middle of something
  if (!walksThrough) {
    if (tellIsOut) { tellIsOut = false; readGoal = 0; }
    const int out = plain && h == HURT_HEAVY ? ROCKED : TRUCK_HURT[h];
    plant = 0; plan = T_STALK; enter(TRUCK, S_HIT, out, side); t.hurt = h; t.vel *= 0.3f;
    shrug = out + (h == HURT_LIGHT ? 50 : ROCKED_AGAIN); if (h == HURT_STAGGER) t.balance = 0.45f;
  }
  emit(E_HIT, BOONE, counter ? 0.9f : w.power, side, m, at);
}

// ---------------------------------------------------------------- breath
// Stamina runs everything. Standing still and breathing is how you get it back.
void Fight::breathe() {
  Fighter &b = f[BOONE], &t = f[TRUCK];
  if (b.state == S_IDLE && b.frame > 45) slipSpam = 0;
  if (b.state == S_IDLE) b.stamina = minf(1, b.stamina + DT * (b.guard ? BREATHE_GUARDED : lerpf(BREATHE_STILL, BREATHE_MOVING, sat(length(b.vel) / 1.2f))));
  const float drain = setup.truckTired ? TIRED_DRAIN : 1;
  if (t.state == S_WINDED) t.stamina = minf(1, t.stamina + DT * 0.10f);
  else if (t.state == S_IDLE) t.stamina = clampf(t.stamina + DT * (length(t.vel) > 0.25f ? -STALK_COST * drain : 0.004f), 0, 1);
  for (int i = 0; i < 2; i++) {
    Fighter& x = f[i]; x.balance = minf(1, x.balance + DT * (i ? 0.16f : 0.30f));
    effort[i] *= 1 - 0.35f * DT;
    const float want = sat(1.05f - x.stamina + effort[i]);
    x.breath += (want - x.breath) * damp(want > x.breath ? 1.2f : 0.35f, DT);
  }
}

}  // namespace fight
