# Headlights: the playable demo

*Source: Prologue, scenes 0.4 to 0.6 and mission P-B, in [the Prologue script](../story/script/00-prologue-payday.md).*

## What it is
A 5 to 8 minute playable slice of Destiny Fighter: the $500 must-win fight behind the Flare, inside a ring of truck headlights. The creator plays it on their own PS5 and shows people. It has to prove three things fast: the fighting feels real, the world feels like West Texas, and the characters are funny and human.

**Not in this demo:** free roam, other chapters, online play, branching story, licensed music.

## What the player sees and does
1. **Title.** Night, a flare burning on the horizon, a phone in a plastic cup playing conjunto. *Press X.*
2. **Intro (about a minute, skippable).** Twenty pickups with their headlights on, a white circle of gravel. Strother on a tailgate cracking seeds. Lonnie hyping the crowd and introducing Boone. Truck rolls a child's hair tie on his wrist. "You the one works for Strother?" "Everybody works for Strother."
3. **The fight, taught as you play.**
   - **Circle** right, away from his right hand. Back into the crowd and hands shove you back in.
   - **Jab.** It stings him. He walks through it, laughing.
   - **He lands one.** Scripted. Blood on the gravel. The lot howls. Boone goes still.
   - **The Read.** The crowd drops out. Breathing. The crunch of his back foot digging in. One word on screen: **LISTEN.** Slip it.
   - **Double-leg** opens under the slip. Shoot too early and he wraps your neck.
   - **Mount.** He bucks; lean the other way or he throws you off. Short elbows.
   - **Let go** when he taps. Keep hitting and the whole lot turns on you.
   - Rounds two and three if it goes long. Between rounds, Lonnie offers three instructions and each one changes the next round.
4. **Lose:** MISSION FAILED, and Lonnie roasts the exact mistake. Try again. After two losses you get a tape-study hint; after three, an optional assist.
5. **Win:** Boone pulls Truck to his feet. Strother stops cracking seeds. "That ain't bar fighting, Boone. That's something real."
6. **End card.** Title, tagline, your stats, play again.

## Controls (our own layout)
| Button | On the feet | On the ground |
|---|---|---|
| Left stick | move and circle | lean against his bucks |
| Square | jab | left elbow |
| Triangle | right hand | right elbow |
| Circle, or right stick | slip | – |
| X | shoot the double-leg | stay heavy and rest |
| R2 (hold) | guard | – |
| Nothing at all | | when he taps: **let go** |

The PC version mirrors this on any gamepad or the keyboard.

## The look
Night does the work: black desert, a white ring of headlights with dust hanging in the beams, neon spill from the icehouse, one orange flare on the horizon. Fighters are lit from the sides and behind so their edges catch light. Real proportions, real weight. Damage shows on skin and gravel, not on big meters. Letterboxed scenes, clean gameplay framing.

Honest target: a good-looking indie game, not Grand Theft Auto VI.

## Sound and voices
Crowd, gravel, breath, fists on skin, a rooster alarm for the bell. The Read drops everything except breath and the crunch. One original conjunto loop through a phone speaker.

Voices start as computer-made stand-ins and are replaced by the creator's own recordings as they arrive. Every line is one audio file with a fixed name, so swapping a voice never touches code. Raw recordings never go in this public repository. The finished game still uses real actors for the main roles, as the story bible says.

## How it is built
- One C++ codebase: SDL2 for window and controller, OpenGL 3.3 for graphics, no game engine. The same game runs on a PC and on the PS5.
- PS5 version: a home-screen app folder built only with open-source homebrew tools. No Sony software, no leaked files. The PS5-only code lives in its own folder.
- The game writes a log and shows errors on screen, because nobody can run a PS5 in the build environment.
- People: Microsoft Rocketbox avatars (MIT). Motion: CMU motion capture (free for commercial use) plus hand-built grappling. Everything else is made for this game.

## Approaches considered
| Approach | Verdict |
|---|---|
| **Own C++ game, SDL2 and OpenGL** | **Chosen.** Runs on both machines and the parts it needs already run on a PS5. |
| Unreal Engine 5 | Needs Sony's developer programme for PS5. Stays the plan for the full PC game. |
| Godot community port | Its 3D ports appeared days ago with no tested firmware. |
| Web page in the PS5 browser | No 3D graphics or fast code in that browser. |

## Order of work
1. Characters, motion, arena, sound and fight rules, built side by side.
2. The full fight playable on PC with keyboard or gamepad.
3. Intro, win and lose scenes, end card.
4. PS5 build, straight to the real game.
5. Polish from the creator's feedback, and real voices.
