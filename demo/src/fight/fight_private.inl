// The rules' own memory and helpers: the private half of struct Fight, included by fight.h.
// Plain data only, so copying a Fight copies all of it. Nobody outside src/fight/ should touch this.

enum Lesson : u8 { L_OFF, L_CIRCLE, L_JAB, L_SPAR, L_CAUGHT, L_GUARD, L_READ, L_OPENING, L_GROUND };
enum Plan : u8 { T_STALK, T_BREATHE, T_CHARGE, T_LEAN };
enum Leash : u8 { OFF_LEASH, PAWS_ONLY, HANDS_OFF };

// ---------------------------------------------------------------- memory
Setup setup; Rng rng{1};
bool rung = false;                       // this round's bell has sounded
float freeze = 0;                        // seconds both men hang still because a blow has just landed
vec3 knock[2];                           // how the last blow is still moving each man, metres per second
int reads = 0;                           // tells so far that dropped the crowd away: each is quieter than the last
float readGoal = 0, readFade = 0.3f;     // where the Read is heading, and the seconds it takes to let go

// Boone
u32 held = 0; int heldFor = 0;           // the last button pressed, kept a few frames until it can be used
int slipFrom = 0, slipTo = 0;            // the frames of this slip in which a punch goes over him
bool lateSlip = false, under = false;    // he left it to the last moment; he went under the arm, not away from it
int lunge = 0;                           // frames left of running in to shoot
int guardFor = 0;                        // frames his hands have been up
int slipSpam = 0;                        // slips thrown one after another at nothing
float stepLeft[2] = {};                  // how far each man's punch may still carry him forward
float stillFor = 0;                      // seconds Boone has stood in one place doing nothing
float circled = 0;                       // radians walked around Truck, toward Boone's own right
float effort[2] = {};                    // recent hard work, heard in the breathing

// Truck on his feet
Plan plan = T_STALK; int planFor = 0;    // what he is up to and for how many more frames
Move next = MV_PAW;                      // what he means to throw when he is close enough
int wait = 0;                            // frames before he feels like throwing it
int plant = 0;                           // frames until the back foot digs in
float tellPower = 1;                     // and how loud that will be
int open = 0;                            // frames he is still off balance after missing
int shrug = 0;                           // frames in which he walks through jabs without a flinch
int lull = 0; bool dared = false;        // frames since either of them did anything; he has already laughed about it
float due = 9;                           // seconds until he wants to throw the big one
float anger = 0;                         // jabs in the beard, and a man who just stands there, both bring the big one sooner
int windedWait = 0;                      // frames before he may be winded again
bool sure = false;                       // this punch lands whatever Boone does: once, in the lesson
bool tellIsOut = false;                  // a tell has sounded and the punch behind it hasn't arrived yet
vec3 walk;                               // where he wants to go, metres per second

// Tied up
vec3 anchorVel; vec3 carry[2];           // the anchor's drift; how far each man still is from where the clip has him
int stickSide = 0;                       // which way the stick went last, for wriggling out
int chokes = 0;                          // how many times he has had the neck
int buckWait = 0, bucks = 0, leaned = 0, failedBucks = 0;
int elbowSide = 0, sameSide = 0, sinceElbow = 0, sinceSave = 0, idleOnTop = 0;
float pain = 0;                          // elbows add up until he taps
bool climbed = false, heavy = false;     // he pressed X on the way down; he was lying on him when the buck came

// The lesson
Lesson lesson = L_OFF; int lessonFor = 0, lessonTries = 0;
Leash leash = OFF_LEASH;
int missedInARow = 0;                    // tells missed one after another

// The lot
float scored[2] = {};                    // damage done and control held, for Ofelia
float blame[5] = {};                     // what has been beating Boone, in the order of Miss

// ---------------------------------------------------------------- helpers
static vec3 rightOf(float yaw) { return {-cosf(yaw), 0, sinf(yaw)}; }          // the right-hand side of somebody facing that way
// fight.cpp
void emit(Ev type, Who who = BOONE, float power = 0, int dir = 0, Move move = MV_NONE, vec3 pos = {});
void enter(Who who, State s, int length = 0, int dir = 0);
void spend(Who who, float amount); void shove(Who who, vec3 dir, float metres);
void gauge() { hp[BOONE] = health(BOONE); hp[TRUCK] = health(TRUCK); }
void toTheMarks(); void finish(Result r); void close(); void runClock(); void slowTime(); void breathe();
float gap() const; float bearing(Who who) const; float strength(Who who) const; float pace(Who who) const;
void remember(const Input& in); bool pressed(u32 buttons);
int cutIn(u32 button) const; int incoming() const; int freeIn() const; bool truckOpen() const;
void onTheFeet(const Input& in); void control(const Input& in); void punch(Move m); void slip(u32 how, const Input& in); void shoot();
void footwork(const Input& in); void stepIn(Who who); void turn(Who who, float fastest, float gain); void keepApart(); void theFence(Who who);
float reachOf(Who who) const; float picksOff(Move m) const; void contact(Who who); void hurtBoone(Move m, float q); void hurtTruck(Move m, float q);
// tied.cpp
void tie(State s, int frames, int dir = 0); void untie();
void tiedUp(const Input& in); void place(); void drift(float from, float to, float fastest); void climbOn(); void takeTheNeck();
void tug(const Input& in, float worth); void inTheChoke(const Input& in); void inTheClinch(const Input& in); void onTop(const Input& in); void elbow(int side); void landElbow();
void bucking(const Input& in); void tapping(const Input& in);
// truck.cpp
void think(); void pickNext(); void swing(Move m, int windup); void loadUp(); void dig(); void walkTo(float distance, float speed);
float fresh() const; float quits() const; int nextBuck(); int leanWindow() const;
// lesson.cpp
void teach(); void learned(Lesson next); void schoolsOut(); void laugh(); void catchHim(); void prompts(); Prompt askOnTheFeet();
// crowd.cpp
void lot(); void judge(); Miss whatWentWrong() const;
// Call this on a copy of a Fight that is in PH_BREAK, before nextRound(), so a retry isn't the same fight again and can carry the assists.
void freshen(const Setup& s);
