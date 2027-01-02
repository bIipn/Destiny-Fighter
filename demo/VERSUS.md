# Versus: how the parts fit together

Two people on one couch, two controllers, any two fighters. One person against the computer works too, and that is what a phone gets. Story stays what it is; both start from the main menu.

This page adds to `CONTRACTS.md` (units, folders, house rules, file formats: read it first). The rules' interface is `src/fight/versus.h` with `src/fight/bout.h`; if this page and those files disagree, the files win.

What it should feel like: you hand a friend the other controller and both of you are laughing within a minute. Easy to start (two hands, a kick, a takedown, a guard), more in it the longer you play (combinations, slips, counters, signature moves). Every fighter has a fair chance against every other. The people look like people you would want to be; the creatures are where it goes wild.

## Fighters
First names only, in every file of this repository. (The console build may show other names from `assets/private/names.txt`, which git ignores.)

| id | Shown as | Height, weight | Look | Style | Signature move |
|---|---|---|---|---|---|
| `everett` | EVERETT | 1.73 m, 84 kg | all muscle: thick neck, big shoulders, chest and arms; brown hair, full beard; orange shorts | Power wrestler: the best takedowns, heavy hooks, a little slow | HAY BALE: grabs you, lifts you over his hip and slams you |
| `nathan` | NATHAN | 1.80 m, 73 kg | long thin arms and legs and a round belly; black hair, goatee and moustache; green shorts | Long-range brawler: longest jab, big overhand, knees in the clinch | LAST CALL: a huge looping right hand from way back |
| `jonathan` | JONATHAN | 1.73 m, 70 kg | compact and athletic; black hair, a proud, thick moustache; oxblood shorts with a cream stripe | Pressure boxer: walks you down, hooks to the body, long combinations | LA CUENTA: left hook to the liver, then the same hand upstairs |
| `billy` | BILLY | 1.57 m, 57 kg | small, quick, wiry; straight black hair, clean-shaven, a birthmark on the nose; blue shorts | Counter-puncher: quickest feet and hands, slips and answers | NOW YOU DON'T: goes under and comes up with three |
| `raul` | RAUL | 1.73 m, 104 kg | wide as a door: heavy shoulders, a big round belly that swings; short black hair, a patchy beard; black shorts with gold | Infighter: walks in behind his belly, short hooks, work to the body | SPEED BUMP: a belly bump that takes you off your feet; with the front row right behind you, you go down where you stand |
| `boone` | BOONE | 1.83 m, 84 kg | as in the story | Wrestler with a jab | THE DOUBLE: a double-leg nobody stuffs |
| `truck` | TRUCK | 1.98 m, 127 kg | as in the story | Slugger: slow, hits hardest, takes the most | THE MAILBOX: the wide right |
| `tizon` | TIZÓN | 2.10 m, 320 kg | what climbed out of a flare pit: a longhorn steer of burnt mesquite and ash. A long steer's skull with one horn still standing and one broken off, cloven hooves, a hump with charred branches growing out of it, embers glowing deep in the cracks and brighter when it is angry; a scorched leather apron, a rig chain for a belt | Brute | PIT FIRE: both fists into the ground, and it shakes |
| `thicket` | BIG THICKET | 2.08 m, 270 kg | a piece of the East Texas woods that walks: two broken trunks with pale splintered tops, bark in slabs, roots for feet, palmetto fans on the back, curtains of grey-green moss, shelf mushrooms, a vine in flower and a bird's nest. No fur, and hardly a face: two uneven hollows and a crooked split | Grappler | TIMBER: lifts you overhead and throws you |
| `chupa` | CHUPACABRA | 1.68 m, 55 kg | the goat-sucker of ranch stories: hairless, slate-blue hide, a row of spines down the back, big amber eyes, needle teeth, long fingers | Ambusher | NIGHT POUNCE: a leap from three metres away |
| `sabine` | SABINE JACK | 1.95 m, 220 kg | an old river alligator who learned to stand: long scarred snout, pale belly, a back like a road of broken stone with duckweed on it, a heavy tail, a trotline rope round the middle with rusty hooks and lost lures in it | Swamp wrestler | TAIL SWEEP: spins and takes your legs away |
| `lechuza` | LA LECHUZA | 1.75 m, 64 kg | the witch owl of South Texas: pale heart-shaped face, black eyes, feathers like a cloak, wings for arms with hands at the bend, talons | Diver | NO MOON: a silent swoop, talons first |
| `jack` | JACKALOPE | 1.80 m, 86 kg | a jackrabbit the size of a man, with antlers, a torn ear and a boxer's nose | Kicker | BOTH BARRELS: both back feet at once |
| `pumpjack` | PUMPJACK | 2.10 m, 860 kg | built out of oilfield scrap: a pump jack's horse head for a head, work lamps for eyes, piston arms, rust and faded yellow paint | Machine | FULL STROKE: one slow punch, straight through a guard |
| `marfa` | MARFA | 1.85 m, unknown | what is behind the lights over the desert: five drifting lights, cold, warm and red, wound into a body of torn work shirts, tumbleweed and fence wire. She carries her own wind: everything loose on her streams away behind | Trickster | LIGHTS OUT: gone, and then behind you |

All creatures are our own designs. None may look or sound like a character from a film, a comic or another game: if somebody could name one, change it.

## When a friend has won
The five friends each have their own celebration: nine to twelve seconds in the ring, then a loop behind the menu. A press goes on to the menu. Everybody else has `win`.

| Who | What he does |
|---|---|
| Everett | floats up, glows yellow, comes down between two women who come on through the people, and gives the camera the finger |
| Nathan | catches a bottle of beer, drinks all of it and throws it at the camera, whose glass breaks |
| Jonathan | puts on his hat and dances with two shakers; every shake is heard |
| Billy | dances round a fire while the lamps go down |
| Raul | makes his belly jump to the music and lands a backflip |

The moves are `<id>/party` and `<id>/party_loop` (`tools/anim/party.py`), the things in their hands come from `tools/props/party.py`, the sounds from `tools/audio/party.py`. Cameras, light, fire and faces hang on the events in the clips: `src/game/party.cpp`. To look at one without a fight: `headlights --from result --fighters raul,billy --winner 0`, or `--party nathan` to have any winner do what Nathan does. If something for it is missing, the old win scene plays.

## Controls
| Button | On the feet | In the clinch | On top | Underneath | Held by the neck | Knocked down |
|---|---|---|---|---|---|---|
| Left stick | move | push him about | lean against his bucks | choose the side to throw him | | |
| Square | left hand: jab. Stick at him: hook. L2: to the body | short left | left | | | |
| Triangle | right hand: straight. Stick at him: overhand. L2: to the body. Out of a slip: uppercut | short right | right | | | |
| R1 | low kick. Stick at him: high. L2: to the body | knee | | | | |
| Cross | takedown; clinch when chest to chest; **sprawl** when he shoots | slam him | lie heavy | buck | peel his hands (mash) | get up (mash) |
| Circle, or the right stick | slip, where the stick points | break | get up | | | |
| R2 (hold) | guard | | | cover up | | |
| L1 | signature move, when the bar is full | | | | | |

Good to know, and worth telling a friend who keeps losing:
- Against somebody who only boxes from the outside, one straight blow at a time: hands up, and hit back the moment his blow is on your arms. Or walk in behind your hands and work at the body. A guard costs next to nothing for two seconds; after that it eats your wind.
- A slip costs wind, unless he misses because of it: then it was free, and the uppercut (Triangle) out of it hurts half as much again.
- Hands up, or a blow of your own, gets you out of any hail of blows. Pulling the stick away does not, and a slip only helps against straight ones. Low kicks go under a guard.
- After a clinch nobody can lock up again for two and a half seconds. Until then Cross is a takedown from up close too.

**OPTIONS** stops the match for both: carry on, start over, change fighters, another place, *Settings* (subtitles, vibration, light, effects, blood), the main menu, quit. Story and Versus each remember their own light.

## Blood and bodies
- **Blood flies only when it should**: from one really hard blow, from a knockdown, or when a face has taken a whole row of blows, and then not again for six to eleven seconds. That is three to seven times in a round of two minutes, out of forty to seventy blows that land. The rule is in `Blood::blow` in `src/game/gore.cpp`.
- **Bodies keep their shape**: whatever a clip, a blow and the ground ask for together, `src/game/joints.cpp` lets every joint bend only the way a real one does. Feet and steps are in `src/game/footwork.cpp`: no further apart than one leg is long, no sliding, hips over the foot that stands when a kick is interrupted.
- `joint_test everett,nathan` plays without a screen and takes every joint and the skin over it apart; `form_test --say` tells where fists, feet and hips are in every blow, `--trace 3.1 3.6` prints one moment picture by picture. Both use the real bodies.

## Balance
How often the fighter in the row beats the one in the column, in percent; a draw counts half. Two computers play, both at the same good level (a mix of skill 0.5, 0.75 and 1), 400 fights a pair, so luck alone moves a number by about 2.5. "mashing" is the same fighter against everybody else when two people just press whatever they like, "boxing" when both stand outside and throw one straight blow at a time. That last column has no goal: nothing is left to luck in such a fight, so every percent of power and chin counts. With Nathan or Truck, do something else.

|  | everett | nathan | jonathan | billy | raul | boone | truck | tizon | thicket | chupa | sabine | lechuza | jack | pumpjack | marfa | all | mashing | boxing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **everett** | | 53 | 49 | 50 | 47 | 56 | 46 | 51 | 45 | 54 | 51 | 52 | 50 | 49 | 47 | **50** | 49 | 56 |
| **nathan** | 47 | | 48 | 44 | 52 | 49 | 50 | 48 | 46 | 51 | 46 | 56 | 52 | 48 | 54 | **49** | 51 | 5 |
| **jonathan** | 51 | 52 | | 49 | 58 | 44 | 52 | 50 | 49 | 46 | 56 | 46 | 43 | 46 | 46 | **49** | 51 | 38 |
| **billy** | 50 | 56 | 51 | | 51 | 47 | 45 | 46 | 46 | 53 | 43 | 48 | 52 | 46 | 51 | **49** | 53 | 58 |
| **raul** | 53 | 48 | 42 | 49 | | 56 | 44 | 51 | 49 | 56 | 55 | 49 | 54 | 50 | 46 | **50** | 50 | 79 |
| **boone** | 44 | 51 | 56 | 53 | 44 | | 49 | 48 | 48 | 51 | 48 | 55 | 56 | 47 | 51 | **50** | 50 | 30 |
| **truck** | 54 | 50 | 48 | 55 | 56 | 51 | | 50 | 49 | 46 | 48 | 52 | 50 | 47 | 51 | **51** | 51 | 13 |
| **tizon** | 49 | 52 | 50 | 54 | 49 | 52 | 50 | | 47 | 51 | 50 | 48 | 50 | 48 | 44 | **50** | 51 | 68 |
| **thicket** | 55 | 54 | 51 | 54 | 51 | 52 | 51 | 53 | | 55 | 47 | 53 | 52 | 45 | 55 | **52** | 47 | 73 |
| **chupa** | 46 | 49 | 54 | 47 | 44 | 49 | 54 | 49 | 45 | | 51 | 52 | 54 | 50 | 52 | **50** | 50 | 69 |
| **sabine** | 49 | 54 | 44 | 57 | 45 | 52 | 52 | 50 | 53 | 49 | | 50 | 49 | 46 | 46 | **50** | 52 | 96 |
| **lechuza** | 48 | 44 | 54 | 52 | 51 | 45 | 48 | 52 | 47 | 48 | 50 | | 56 | 52 | 47 | **50** | 48 | 25 |
| **jack** | 50 | 48 | 57 | 48 | 46 | 44 | 50 | 50 | 48 | 46 | 51 | 44 | | 52 | 51 | **49** | 48 | 56 |
| **pumpjack** | 51 | 52 | 54 | 54 | 50 | 53 | 53 | 52 | 55 | 50 | 54 | 48 | 48 | | 44 | **51** | 49 | 68 |
| **marfa** | 53 | 46 | 54 | 49 | 54 | 49 | 49 | 56 | 45 | 48 | 54 | 53 | 49 | 56 | | **51** | 49 | 17 |

- The table: `versus_fight_balance --table 240` (three to five minutes). `versus_fight_balance` alone takes about a minute and says which goal is missed: how even it is, how fights end, how far somebody with only one trick gets.
- What makes a fighter himself are his numbers in `src/fight/versus_styles.cpp`. After a change there, or to a rule: `versus_fight_balance --trim src/fight/versus_styles.cpp 8` plays for eight minutes on two threads and writes better numbers into that file; then build. Once is enough. With a name after the minutes (`… 6 raul`) it leaves everybody else alone: for a new fighter. It only touches `trim` (how strong he is over all) and `EDGE` (what is left between two styles: a few percent more or less damage for that one pair).
- `TAKES` in `src/fight/versus_tuning.h` is the one number for longer or shorter fights.
- `versus_fight_test` plays 1500 fights and checks every step: no jumps, nobody stuck, no button lost, every signature move can be stopped. `versus_fight_watch everett billy 5 0.5` tells one fight in words; add `--mash` for two people mashing.

## Folders
| Part | Folder |
|---|---|
| Rules, computer opponent, balance | `src/fight/versus*`, `tests/versus*` |
| The people | `assets/characters/`, `tools/characters/`, materials in `assets/materials/fighters.txt` |
| Creatures | `assets/characters/`, `tools/creatures/`, materials in `assets/materials/creatures.txt` |
| Moves | `assets/anim/vs/`, `assets/anim/<fighter id>/`, `tools/anim/` |
| Moves for two, and making any two bodies fit | `assets/anim/pair/`, `tools/grapple/`, `src/game/pairfit.*` |
| Sound | `assets/audio/`, `tools/audio/` |
| Second controller on the console | `platform/ps5/` |
| Menus, screens, camera, everything that ties it together | the lead: `src/game/`, `src/gfx/` |

## Models
Same as `CONTRACTS.md`: one skeleton of 81 bones in the usual order, `.dfm`, vertex colours, ORM maps. On top of that:

- **Bone directions stay Boone's.** Only lengths and positions change: `bind_rot` of every body bone must equal `boone.dfm`'s, so that every clip plays on everybody. Rest pose as Boone's. Stand on y = 0, face +Z.
- **Loose parts** (tail, long ears, moustache tips, chains, a loose strap): use the face bones (index 53 to 80), which no clip drives and creatures do not need. Hang them where you like (any earlier bone as parent) and describe them in `assets/characters/<id>.rig`, one line each:
  `chain <name> <bone> <bone> ... stiff=0.5 damp=0.4 heavy=1.0 reach=60`
  First bone nearest the body. The game swings them: `stiff` pulls them back to the rest pose (0 limp, 1 a rod), `heavy` is how much gravity they feel, `reach` the most degrees one joint may bend.
- **Faces:** shapes with the names people have (`AK_25_JawOpen`, `AK_09_EyeBlinkLeft`, `AK_10_EyeBlinkRight`, `AK_01_BrowDownLeft`, …; the full list is in any named person's `.dfm`). The more of them, the more alive. For a creature at least: jaw open, both blinks, brows down, a snarl (`AK_50_NoseSneerLeft`, `AK_51_NoseSneerRight`), mouth smile. The game drives them by the same names.
- **Glow:** `emissive=<file.jpg> glowk=6` on a character's material makes the bright parts of that picture shine by themselves (embers, lamps, lights under the skin). Black everywhere else. The game can pulse it. Whoever glows also throws light: `Game::shine` in `src/game/versus_mode.cpp` has a line for each (which bone, which two colours it wanders between, how far it reaches).
- **Budget:** 25 to 45 thousand triangles each; 2048 px for skin that fills the screen, 1024 px for the rest; at most 5 materials; about 5 MB a fighter on disk.
- The phone version is made from these files by `tools/phone/build.sh`.

## Clips
A fighter looks for a clip in this order: `<id>/` , `vs/`, then `boone/` (people and light creatures) or `truck/` (truck, tizon, thicket, sabine, pumpjack). So one common set serves everybody, and anything special goes into the fighter's own folder. 60 fps, events in seconds.

**Common, `vs/`** (made on Boone's body; start and end in `boone/stance`): `hook`, `overhand`, `upper`, `body_l`, `body_r`, `low_kick`, `body_kick`, `high_kick` (each with a `hit` event; the game stretches them so that it falls on the right frame), `hit_leg` (36 frames), `fall_back`, `fall_front` (72 frames, from the stance to lying still), `lie_back`, `lie_front` (loops, 3 s: groggy, trying to lift his head), `rise_back`, `rise_front` (66 frames, up to the stance), `win_1` to `win_4` (3 to 5 s, the end can be held). The jab and the straight right are Boone's.
**Every fighter, `<id>/`**: `stance` (loop, 3 to 6 s: this is his character), `walk` (loop, coming forward), `taunt` (2 to 3 s, for the fighter screen), `win` (3 to 5 s), `sig` (the signature; events `hit`, `hit2`, `hit3` as many as it has).
**More of their own**: the five friends, Boone and Truck have the common moves in their own version (made by `tools/anim/styles/striker.py`), and as many of these as they need: `guard`, `guard_hit`, `slip_l`, `slip_r`, `slip_b`, `step_f`, `step_b`, `step_l`, `step_r` (one step, pushed off with the far foot; the game goes through it as fast as he moves), `stance_tired`, `hit_l`, `hit_r`, `hit_f`, `hit_heavy_l`, `hit_heavy_r`, `hit_body`, `shoved`, `stagger`. In a kick the front foot lands at 0.4 of the way to the `hit`, and the kicking foot is down again after 0.6 of the way back.
**After the fight**: `<id>/party` (nine to twelve seconds, from standing in the ring to his last pose; its events start the sounds, things, light and cuts) and `<id>/party_loop` (what he goes on doing behind the menu) for the five friends; `vs/ruby`, `vs/della` and their `_loop` are Everett's company, in step with his.
**For two, `pair/`**: as for Headlights (`_b` is the man who attacks or is on top, `_t` the other), plus `knee_l`, `knee_r` (34 frames, `hit` on frame 14, start and end in `clinch_loop`), `slam` (96 frames, `land` on frame 58, from `clinch_loop` to `mount_loop` with the anchor moved 0.60 m on). The three signatures that need two bodies: `everett/sig_b`, `everett/sig_t`, `thicket/sig_b`, `thicket/sig_t`, `raul/sig_b`, `raul/sig_t` (numbers in `versus_styles.cpp`).

## Sounds
| Kind | Names |
|---|---|
| Blows | `kick_leg`, `kick_body`, `kick_head`, `knee`, `slam` |
| Each fighter `<id>` | `grunt_<id>`, `effort_<id>`, `hurt_<id>`, `breath_<id>` (loop), `taunt_<id>` (for the fighter screen: a laugh, a roar, a hoot), `win_<id>`, `sig_<id>` (what his signature move sounds like as it comes) |
| The lot | `crowd_down` (somebody hits the ground), `crowd_count` (counting along) |
| Interface | `heat_ready`, `combo`, `versus_theme` (loop, for the fighter screen), `versus_sting` (the two of them face to face), `versus_win` |

Lonnie calls the fights (lines in `voice.txt`, speaker `lonnie`): `vs_name_<id>`, `vs_versus`, `vs_round_1` to `vs_round_3`, `vs_fight` (group, a few versions), `vs_count_1` to `vs_count_10`, `vs_up` (group: he beat the count), `vs_ko` (group), `vs_tap` (group), `vs_decision`, `vs_draw`, `vs_wins` (group, after the name), `vs_break` (group: back on your feet), `vs_combo` (group), `vs_sig` (group).
