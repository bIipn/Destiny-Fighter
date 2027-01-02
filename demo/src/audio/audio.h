// Everything you hear. The mixer runs on the audio thread at 48 kHz stereo; every call here is safe from the game thread and never blocks it.
#pragma once
#include "core/math.h"

namespace aud {
bool init(const char* assetRoot, bool later = false);      // reads audio/sounds.txt and audio/voice.txt and loads the files. False only if the tables are missing. later: takes the files in while the game runs, and each one at the latest when it is asked for
void shutdown();
void mix(float* stereo, int frames, void* user);    // give this to plat::startAudio(). Tools call it directly to render to a file
void update(float dt);                              // once a frame, from the game
void moreFiles();                                   // some of the recordings have only just arrived (a web page that is still loading): take them in, a little with every update

void listener(vec3 pos, vec3 forward, vec3 up);
void place(const char* under, const char* shouts);  // where we are. under: "_stone": every sound that is also there as step_stone and so on is heard that way. shouts: the sound of single voices in this crowd ("shout_plaza"; whoever has none only whistles and claps); null: the lot's own
int  play(const char* sound, vec3 pos, float gain = 1, float pitch = 1);     // one-shot in the world; picks one of the sound's variations. Returns a handle or 0
int  play2d(const char* sound, float gain = 1, float pitch = 1);
int  loop(const char* sound, vec3 pos, float gain = 1, bool world = true);
void move(int h, vec3 pos);
void gain(int h, float g, float seconds = 0.1f);
void pitch(int h, float p);
void stop(int h, float fade = 0.1f);
bool playing(int h);

void crowd(float energy, float mood);               // the crowd bed. energy 0 murmur to 1 roar; mood -1 frac hands (Truck) to +1 rig hands (Boone)
void focus(float amount);                           // the Read. 1: everything falls away except sounds marked "focus" (breath, the crunch, a heartbeat)
void master(float volume);                          // 0 to 1, for menus and fades
void pause(bool on);                                // the pause menu: everything but the menu's own sounds stops where it is, and goes on from there. A line that waits is still playing()

// Voices. audio/voice.txt is the one list of lines: id | speaker | group | how to say it | text
struct Line { const char* id; const char* speaker; const char* group; const char* text; float seconds; };
const Line* line(const char* id);                   // null if unknown. A line with no recording yet still has text and a guessed length
const Line* pick(const char* group);                // a line from the group, not the one it gave last time
int  say(const char* id, vec3 pos, float gain = 1, bool world = true);
void mouth(int h, float* weights15);                // mouth shape right now, in the order of kVisemes. All zero when not talking
extern const char* const kVisemes[15];              // AA_VI_00_Sil .. AA_VI_14_U
}
