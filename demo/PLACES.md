# Places to fight

One folder per place. The game looks up everything by the place's short name, so a new place is a new folder and one line in `src/game/places.cpp`.

| Short name | Written on the screen | Where Boone goes there in the story |
|---|---|---|
| `lot` | THE FLARE STACK ICEHOUSE · Sorrel County, Texas | Prologue |
| `plaza` | THE PLAZA · Tierra Quemada, Jalisco, Mexico | Chapter 4 |
| `zalbari` | THE HIGH YARD · Zalbari, Dagestan, Russia | Chapter 8 |
| `twelve` | THE TWELVE · Silver Mesa Arena, Neon Basin, Nevada (only at night) | Chapter 12 |

The lot keeps its old folder (`assets/env/`, built by `tools/env/`). Every other place has its own:

    tools/env/places/<name>/        the Python files that make it; build.sh <name> builds it
    assets/env/<name>/scene.txt     where everything stands, how it is lit, who may watch
    assets/env/<name>/*.dfm *.jpg   its models and pictures, file names relative to this folder
    assets/env/<name>/materials.txt its materials; every name begins with the place's two letters (pl_, zb_, tw_), so places never mix
    assets/lite/<name>/…            the phone's small copies, made by tools/phone/build.sh
    assets/audio/places/…           its sounds; their names stand in assets/audio/sounds.txt
    assets/ui/places/<name>_<hour>.jpg      its postcards (0 night, 1 sunset, 2 day), taken by tools/postcards.sh

A place whose folder is missing is simply not offered. On the web page every place but the lot is one pack of its own (`platform/web/pack.py`): it comes while the game already runs, and at once when somebody chooses it.

## After a change
    tools/phone/build.sh                     the phone's small copies
    ninja -C build places_test && build/places_test [name …]      everything below, checked in a second; says in words what is wrong and where
    tools/postcards.sh [name …]              the pictures on the screen where a place is chosen (it refuses a place that is not whole)
    build/headlights --from match --place <name> --hour 0|1|2 [--lite] [--eye x,y,z,x,y,z,fov]      look at it; --lite is the phone

## The circle is the same everywhere
Metres; +Y up; the fight is at (0, 0, 0). One man starts at +Z, the other at -Z.
- The ground is flat (y = 0, give or take 6 cm) out to 6.5 m and has no holes. The rules end at 4.6 m, the camera walks round at up to 5.7 m, 0.5 to 2.6 m high.
- Nothing solid between 0.25 and 3 m high inside 6.05 m. Nothing may ever stand between the camera and the two men.
- The front row stands at 5.6 to 5.95 m (the camera looks past them), more people behind and higher (steps, walls, balconies, boxes), 40 to 60 places to stand or sit, never fewer than 26, 0.45 m apart. Leave two or three gaps to see through to the best things behind.
- What you see behind two men in a fight is a band from 0 to 4 m high at 7 to 25 m distance: that is where the work goes. Above it: sky, strings of bulbs, roofs. Far things can be flat.
- At least three very different sides, so that the picture changes when the men turn.

## Limits for one place
Console: 900,000 triangles, 120 draws, 28 MB of files, pictures of 2048 at most (few), 1024 or 512 for the rest. Phone: its copies under 5.5 MB. Lights: at most 20 at one hour that light the fighters (each counts), 15 glows.

## The lines of scene.txt
Names in quotes may hold spaces. `hours=` takes the first letters of the hours at which the thing is there (`hours=ns` is night and sunset); without it, it always is. A line the game does not understand is skipped and named in the log and by `places_test`.

Things, as on the lot (`CONTRACTS.md`, "The place"):

    mesh   <name> <file.dfm> [phone=triangles]                   phone: how many triangles the small copy may have
    put    <mesh> x y z yaw [scale=] [tint=r,g,b] [hours=]       one of them stands there; many of the same mesh cost one draw
    seat   stand|hood|bed|roof|tailgate x y z yaw [calm=1] [who=crowd07] [tint=r,g,b]
                                              somebody may stand or sit here and looks along yaw. calm: he is at work there and does not cheer, jump or wave; these places are filled first;
                                              who: which of the people stands there; tint: the colour of his clothes (a team, a uniform)
    glow   x y z r g b radius [hours=]                           light without a shadow, for the surroundings only
    truck, lamp, mark, flare                                     the pickups of the lot, their lamps, the spots of the story, the flare stack

The place:

    title  "THE PLAZA" "Tierra Quemada, Jalisco, Mexico"
    hour   night|sunset|day  key=value …      a place has the hours that are written here
                                              top, horizon, ground: colours of the sky and of the light from below · sun (x,y,z toward it), suncolor, sunpower
                                              night: glowcolor and glowdir (the town over the horizon), moondir, moon, stars
                                              fill, lamps, glows, clouds, haze, beams, exposure: how strong, 1 is as on the lot
    light  x y z  tx ty tz  r g b power width [spread=] [gap=] [flicker=] [shadow=0] [hours=]
                                              a lamp that shines from one point toward another and lights the men. width: how wide it opens; below 0 a round beam, that many metres to each side for every metre it goes;
                                              spread: how soft its edge is; gap: between two headlights of one pair; flicker: 0 steady, 0.018 a lamp, 0.15 a fire
    move   <mesh> spin ax ay az turns_per_second | sway degrees seconds | blink seconds | ride x y z seconds   [phase=0..1] [every=s lasts=s [burn=1]]
                                              everything put with this mesh moves. every and lasts: only now and then, like a firework wheel; burn: and it is only there while it burns
    smoke  x y z size rate rise r g b [hours=]                   a chimney, a kiln, a kettle
    sparks x y z wheel|fountain|burst rate r g b [size=] [axis=x,y,z] [every= lasts= phase=] [sound=] [hours=]
                                              fireworks. size: how wide the wheel, how high the fountain, how wide the burst. With the same every, lasts and phase as a move line both go together
    people crowd01 crowd15 …                                     who may watch here. 01 to 14 are the lot's, 15 to 24 belong to the other places
    scatter <mesh> count radius                                  small loose things on the ground
    under  stone|dirt|wood|carpet [dust=0..1] [gravel=0..1] [wet=0..1]      what is under the feet: its sounds, and what flies up
    sounds [bed=<name>] [far=<name,name,…> every=s] [at=x,y,z] [gain=] [hours=]      what goes on all the time, and what one hears now and then
    source <sound> x y z [every=s] [gain=] [hours=]              something one can walk toward: a spring, a generator
    view   ex ey ez  ax ay az [fov]                              the best look at the place, for its postcard
    ring   metres                                                only if the camera must stay closer than everywhere else

Sounds: a step or a fall first asks for its name with the ground behind it (`step_stone`), then for the plain one. What the people shout is `shout_<short name>`.

## The flags in materials.txt
`ground` and `floor` are what one stands on (they take blood, sweat and tracks); `laid` lies on the ground, like a line or a mat. `alpha` is a cut-out, `twoside` is seen from behind, `thin` lets light through (paper, cloth, leaves), `glass` mirrors, `painted` carries its own light and needs no lamp (mountains, far houses), `noshadow` throws none, `large` keeps its full 1024 dots on the phone, `sheer` (together with `alpha`) is seen through evenly instead of being cut out: wire, light in the haze. The PS5 leaves out a share of its dots that changes with every picture, and the smoothing over time turns that into a veil; the phone blends it in a pass of its own, from back to front. So a fence neither flickers nor hides who stands behind it.
Paper, leaves and cloth move in the wind where the model leaves a corner loose: the fourth part of the corner's colour below 1, up to 12 cm at 0.
