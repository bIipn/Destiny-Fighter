// The computer's own memory: the private half of struct Brain, included by versus.h. Plain data.

struct Glance { State state = S_IDLE; Move move = MV_NONE; int frame = 0, hitFrame = 0; vec3 pos; bool guard = false, diving = false; float heat = 0; int tick = 0; };      // what he saw of the other man in one step
Glance seen[64]; int now = 0;              // the last second of it: he lives a little behind the present
int me = 0; float skill = 0.5f; Rng rng{1};
int late = 18;                             // frames from something happening to his doing something about it
int answered = -1;                         // the attack (by the step it began) he has already made up his mind about
u32 will = 0; int willIn = 0; Keys willKeys;                  // what he has decided to press, and in how many frames
int next = 30, plan = 0, planFor = 0, circle = 1, string = -1, stringAt = 0;          // frames until he wants to do something himself; what he is up to; which way he circles; the combination he is throwing
int guardFor = 0, mash = 0, lean = 0; float range = 1.5f, nerve = 0.5f;               // frames he keeps his hands up; frames to the next press when he mashes; where he likes to stand; how bold he feels

const Glance& past(const Versus& v) const;
void look(const Versus& v); void press(u32 keys, int in, vec3 move = {}, bool low = false);
void answer(const Versus& v, const Glance& g); void lead(const Versus& v, const Glance& g); void walk(const Versus& v, Keys& k); void tied(const Versus& v, Keys& k); void throwIt(const Versus& v, Move m, int in = 0);
