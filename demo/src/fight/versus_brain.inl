// The computer's own memory: the private half of struct Brain, included by versus.h. Plain data.

struct Glance { State state = S_IDLE; Move move = MV_NONE; int frame = 0, hitFrame = 0, dir = 0; bool guard = false; };      // what he saw of the other man in one step
Glance seen[64]; int now = 0;              // the last second of it: he lives a little behind the present
int me = 0; float skill = 0.5f; Rng rng{1};
int late = 18, slack = 0;                  // frames from something happening to his doing something about it, and how distracted he is just now
int answered = -1, nowStep = 0;            // the attack (by the step it began in) he has already made up his mind about; steps so far
Keys will; int willIn = 0;                 // what he has decided to press, and in how many frames
int next = 40, hold = 0, retreat = 0, circle = 1;             // frames until he wants to start something; frames he keeps his hands up; frames he moves off; which way he circles
int string = -1, stringAt = 0; Move want = MV_NONE;           // the combination he is throwing; the blow he is walking in with
int mash = 0, lean = 0, grab = 0;          // frames to the next press when he mashes; which way he has decided to lean; what he has in mind in the clinch
float wary = 0;                            // how much he expects the other man to go for his legs

const Glance& past() const { return seen[(now - late - slack + 128) & 63]; }
void look(const Versus& v); void press(u32 keys, int in = 0, vec3 stick = {}, bool low = false); void throwIt(const Versus& v, Move m, int in = 0);
void answer(const Versus& v); void lead(const Versus& v); void walk(const Versus& v, Keys& k); void tied(const Versus& v, Keys& k); void hammer(Keys& k, u32 key);
