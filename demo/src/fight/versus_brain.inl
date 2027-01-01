// The computer's own memory: the private half of struct Brain, included by versus.h. Plain data.

// What can be on its way, and what a man can do about it. What each answer is worth against each kind is a table in versus_brain.cpp.
enum Kind : u8 { STRAIGHT, BIG_ONE, ROUND, TO_BODY, TO_LEGS, GRABS, HUGS, KINDS };
enum Answer : u8 { COVER, DUCK, BACK_OFF, HIT_HIM, WATCH, ANSWERS };

struct Glance { State state = S_IDLE; Move move = MV_NONE; int frame = 0, hitFrame = 0; bool guard = false; float coming = 0; };      // what he saw of the other man in one step
Glance seen[64]; int now = 0;              // the last second of it: he lives a little behind the present
int me = 0; float skill = 0.5f; Rng rng{1};
int late = 18, slack = 0;                  // frames from something happening to his doing something about it, and how distracted he is just now
float green = 0, misjudged = 0, mercy = 0; // how much of a beginner he is, 0 to 1; by how much he gets the distance wrong this time; and an easy opponent who is winning doesn't rub it in: 0 to 1
int steps = 0, answered = -1;              // steps so far; the attack (by the step it began in) he has already made up his mind about
Keys will; int willIn = 0;                 // what he has decided to press, and in how many frames

// What he is up to
int bold = 0;                              // above 0: frames in which he presses; below 0: in which he lets the other man come. That is what makes a fight go back and forth
int next = 40;                             // frames until he wants to start something
bool wary = false;                         // hands up while he stands within reach
int quiet = 0, patience = 150;             // frames since either of them last did anything; and how many of those he can stand
int mind = 0, hold = 0, retreat = 0;       // frames until he changes his mind; frames he keeps his hands up; frames he moves off
bool riposte = false, rash = false;        // he means to hit back the moment something lands on his arms; he is in the mood to go forward whatever comes
int ouch = 0, calm = 0;                    // frames until he does something about the blow he has just taken; frames since the last one
int circle = 1; float sway = 0;            // which way he circles; how he shifts in and out
Move want = MV_NONE; int plan = -1;        // the blow he is walking in with, and the combination it begins
int string = -1, stringAt = 0;             // the combination he is throwing, and what comes next
int mash = 0, lean = 0, grab = 0, nerve = 12;      // in a hold: frames to the next press; which way he has decided to lean; what he means to do about being grabbed (1: get out, 2: stay). And lying on his back: how fast he can still hammer that button

// What he has learned about the other man
float habit[KINDS] = {};                   // what he throws, lately
float trust[ANSWERS] = {1, 1, 1, 1, 1};    // which answers have been working against him, and which have got him hit
float fond[MOVE_COUNT] = {};               // above 0: what has been landing on him lately; below 0: what he gets out of the way of, or stuffs, or makes me pay for
Move threw = MV_NONE; int threwAt = -99;   // what I threw last, and in which step
int tried = -1, triedFor = 0;              // the answer he gave last, and for how long what happens is still its doing
float hides = 0, ducks = 0;                // how much he stays behind his hands, how often he slips: 0 to 1
float storm = 0; int rush = 0;             // how much he has been throwing in the last second; for how long he has been walking in

const Glance& past(int age) const { return seen[(now - age + 128) & 63]; }
float poker() const { return smoothstepf(6.0f, 8.5f, habit[STRAIGHT]) * (1 - green); }       // how sure he is by now that the other man only ever stands out there and pokes: 0 to 1. A beginner doesn't notice
void look(const Versus& v); void learn(const Versus& v); void forget(); void press(u32 keys, int in = 0, vec3 stick = {}, bool low = false); void throwIt(const Versus& v, Move m, int in = 0);
void expected(const Versus& v, float* odds) const; int pick(const Versus& v, const float* odds, bool blind); void act(const Versus& v, int answer, int in); void guess(const Versus& v); void notice(const Versus& v); void against(const Versus& v, const Signature& s, int in);
float from(const Versus& v, Move m) const; void wait(const Versus& v); Move fancy(const Versus& v, bool open); int planFor(const Versus& v, Move m); void lead(const Versus& v); void follow(const Versus& v); void stepOut(const Versus& v); void walk(const Versus& v, Keys& k);
void tied(const Versus& v, Keys& k); void clinched(const Versus& v, Keys& k); void onTop(const Versus& v, Keys& k); void underneath(const Versus& v, Keys& k); void hammer(Keys& k, u32 key);
