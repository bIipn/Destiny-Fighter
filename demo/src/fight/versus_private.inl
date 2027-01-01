// The rules' own memory and helpers: the private half of struct Versus, included by versus.h.
// Plain data only, so copying a fight copies all of it. Nobody outside src/fight/ should touch this.

// ---------------------------------------------------------------- memory
struct Man {                               // what the rules remember about each man besides what everybody can see
  Keys asked; int waited = 0;              // the last button he pressed, with the stick as it was then: kept a few frames until it can be used
  int handsUp = 0, hiding = 0;             // frames his hands are up; and how long he has been behind them lately
  int slipFrom = 0, slipTo = 0, ducks = 0; // the frames of this slip in which a straight goes over him; slips at nothing, one after another
  int shy = 0, shoved = 9999;              // frames since he last tried anything: the lot notices; and since it last shoved him
  int sharp = 0, open = 0;                 // frames left in which his next blow is a counter; frames left in which he is out of position
  int dive = 0, sprawl = 0;                // frames he has been running in to shoot (0: he isn't); frames left with his hips ready to go back
  int stun = 0;                            // of this S_HIT: the frame from which he can do something again
  int reels = 0, reelSide = 0; Hurt reel = HURT_LIGHT;      // hit just before his own blow got there: he lands it, and then he feels it. The stun, the side and the kind of it; 0 if there is nothing
  bool landed = false, blocked = false;    // what became of the blow he is throwing
  Move before = MV_NONE; int blow = 0;     // the blow he threw before this one; which blow of his signature comes next
  float often[MOVE_COUNT] = {};            // how often he has thrown each of them lately: the other man has eyes
  float stepLeft = 0; vec3 leap;           // how far this blow may still carry him forward; and which way, once he has left the ground
  vec3 knock;                              // how the last blow is still moving him, metres per second
  float leg = 0, effort = 0;               // how sore his legs are, 0 to 1; recent hard work, heard in the breathing
  float owes = 0;                          // wind he has spent and never had: 0 to DEBT. He has to breathe that back before the bar moves
  Move chain[5] = {}; int links = 0, sinceLanded = 9999;      // what he has landed, one after another
  float known[4] = {};                     // how often he has finished each of his combinations lately: the other man has eyes for that too
  int taken = 0, sinceHit = 9999;          // blows he has taken with hardly a breath in between; frames since the last one
  int tugged = 0;                          // frames since he last pulled at the hands, or squeezed
  int apart = 0;                           // they have just been in the clinch: frames until he can lock up with him again
  int shortWait = 0, shortLands = 0, shortSide = 0;           // the short punches in the clinch: until the next, until this one lands, which hand
  float score = 0, total = 0;              // how much of the fight he has made his own: this round, all rounds
  float rattled = 0;                       // how hard the blow was that put him down, 0 to 1: the harder, the more it takes to get up
  bool ready = false;                      // his signature move is ready, and the lot knows
};
Man man[2];
Rng rng{1};
bool rung = false, bellDue = false;        // this round's bell has sounded; the clock has run out, but something has to finish first
int first = 0;                             // whose turn it is to go first when both do something in the same step: a fresh coin every step
float freeze = 0;                          // seconds both men hang still because a blow has just landed
float squeezed = 0;                        // they have just let go of each other: how much nearer than two standing men they still are. Eases away
int endFor = 0;                            // frames since it was decided

// tied up together
vec3 anchorVel, carry[2]; float twist[2] = {}, swing = 0;     // the pile eases away from the crowd; how far each man still is from where his clip wants him, and how much he still has to turn; how fast a man with another one on his shoulder is turning, radians per second
int holdFor = 0, groundFor = 0, idleOnTop = 0;                // frames since they locked up, since they landed, since the man on top last did anything
float deep = 1;                                               // how much his pulling is worth against the arm around his neck: the deeper it went in, the less
float fought[2] = {}; int freed = -1;                         // how hard each of them has worked to get out of the clinch; and who is the better off when they come apart
int sinceElbow = 9999, elbowSide = 0, sameSide = 0;           // what kind of elbow the next one will be
int buckWait = 0, leaned = 0; bool heavy = false;             // frames until he can buck again; frames leaned the right way; he was lying on him when it began
int latest = 0;                                               // up to this frame of a takedown or a slam it can still be stopped. 0: this one can't

// ---------------------------------------------------------------- versus.cpp: the round, the buttons and the feet
void toTheMarks(); void close(); void theEnd(); void finish(Ending e, int who); void runClock(); void slowTime(); void breathe(); void prompts();
void emit(Ev type, int who = 0, float power = 1, int dir = 0, Move move = MV_NONE, vec3 pos = {});
void enter(int who, State s, int length = 0, int dir = 0);
void spend(int who, float amount); void work(int who, float amount); void breatheIn(int who, float amount); void warm(int who, float amount); void score(int who, float amount);
float gap() const; float bearing(int who) const; float strength(int who) const; float legs(int who) const;
float girth(int who) const; float thick(int who) const;      // half the width of him; and how much more that is than an ordinary man's
float heft(int who) const; float shoves(int who) const;       // his weight, as far as it counts in a fight; and how hard his blows move the other man, 1 between equals
float hurts(int who) const;                // how much of what he does to the other man arrives in his bar
void remember(int who, const Keys& k); bool pressed(int who, u32 keys);
void onTheFeet(const Keys* k); void control(int who, const Keys& k); int cutIn(int who, u32 keys) const;
void throwBlow(int who, Move m); void slip(int who, u32 how); void shoot(int who); void arrive(int who); void signature(int who);
bool diving(int who) const;                // he is coming for the legs: running in, or dropping his hips
void footwork(const Keys* k); void drive(int who, const Keys& k); void stepIn(int who); void behindHim(int who); void turn(int who); void keepApart(); void theFence(int who);

// ---------------------------------------------------------------- versus_blows.cpp: what happens when a fist gets there
enum Fate : u8 { MISSES, SLIPPED, OVER_HIM, STUFFED, BLOCKED, LANDS };
struct Blow { int who = 0; Move move = MV_NONE; Fate fate = MISSES; float flush = 0, hurt = 0, wind = 0, leg = 0, power = 0; bool counter = false, under = false, whole = false; };
int incoming(int who) const;               // frames until the other man's blow arrives, 0 if none is on the way
bool lands(int who) const;                 // he is throwing something, and this is the frame it gets there
Blow judge(int who) const; void strike(const Blow& b); void block(const Blow& b); void land(const Blow& b);
bool walksThrough(int who, const Blow& b) const; float stale(int who, Move m) const; void reel(int who, Hurt how, int stun, int side);
bool chained(int who, Move m); void hurtHim(int who, float amount);
void knockDown(int who, int dir, float power, bool lying = false); void sweep(int who, int dir); void lyingThere(int who, const Keys& k);

// ---------------------------------------------------------------- versus_tied.cpp: holding on to each other
void tie(State s, int frames, int dir = 0, int from = 0); void untie(); void place(); void drift(float back, float ahead, float fastest); void swapParts();
void tiedUp(const Keys* k); void inTheChoke(const Keys* k); float tug(int who); void lockUp(int who); void inTheClinch(const Keys* k); void wantsOut(int who, const Keys& k); bool shortPunches(); void slam(); void hayBale(); void turnIn(float ahead);
void climbOn(float ahead); void onTheGround(const Keys* k); void landElbow(); void bucking(const Keys* k); void breakUp(); void gone(int who);
float grip(float mine, float his) const { return clampf(mine / his, 0.6f, 1.6f); }                // how one man's skill at something compares with the other's

// ---------------------------------------------------------------- versus_lot.cpp: who is ahead, and how loud it gets
void lot(); void judgeRound(); void decide();
