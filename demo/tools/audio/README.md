# Sound for Headlights

Everything you hear in the game is made here, then saved as small `.ogg` files in `assets/audio/`. The game itself never needs this folder.

**Want to put in real voices?** Go straight to [Recording the lines](#recording-the-lines).

## Recording the lines

The voices in the game now are stand-ins. Any phone is good enough to replace them.

**The place.** A quiet room with soft things in it: a bedroom, or a walk-in closet with the clothes still hanging. A parked car with the windows up is even better. Turn off fans, air conditioning and anything that hums. Put the phone in airplane mode.

**The phone.** Use the voice recorder that came with it, with every effect turned off. Hold it a hand's width from your mouth, a little to the side, so your breath goes past it. For the hollering lines, take two steps back and really holler. The game adds the parking lot by itself.

**The lines.** They are in `assets/audio/voice.txt`, with who says each one and how. The words show up on screen, so say those words. How you say them is up to you: swallow the ends, laugh, take your time. Do each line two or three times.

**Saving them**, whichever is easier:

* One file for each line, named after the line: `in_13.m4a`, `co_base_1.m4a` and so on.
* One long recording of a character's lines in order. Leave two seconds of quiet between lines. If you trip up, wait a moment and say the line again. The last one counts.

**Putting them in the game:**

```
python fit_voices.py ~/recordings --try              a folder of named files. --try only tells you what it found
python fit_voices.py ~/recordings
python fit_voices.py ~/lonnie.m4a lonnie             one long recording. It works out which line is which by the words
```

It trims, cleans and levels each line, clears up a voice that sounds muffled, puts the far ones out in the lot, saves them in the right place and makes the mouth movements. It also warns you when a recording is too noisy or too loud, and tells you which lines still have the old voice.

Two rules:

* **Keep the raw recordings out of this repository.** Keep them, and a copy, somewhere of your own.
* **Get a yes in writing** from everybody you record, saying their voice may be used in the game.

## Changing how loud something is

Open `assets/audio/sounds.txt`. Each line is one sound, with the files it picks from:

```
crunch  sfx/crunch_1.ogg sfx/crunch_2.ogg  gain=1.45 near=4 far=60 vary=0.03 focus wet=0.3 bus=fight
```

| Word | What it does |
|---|---|
| `gain` | Loudness. 2 is a lot louder, 0.5 a lot quieter |
| `near`, `far` | In metres: closer than `near` it gets no louder, past `far` you can't hear it |
| `vary` | How much the pitch wanders from one time to the next |
| `wet` | How much of the parking lot answers. 0 is none |
| `focus` | Stays with you when the world goes quiet |
| `loop` | Goes round and round |
| `ring` | Comes from a few places in the crowd at once |
| `late` | Seconds before it starts. People need a moment to see what happened |
| `bus` | Which fader it belongs to: fight, body, crowd, voice, world, music or ui |

The loudness of the whole game is one number, `kOut` in `src/audio/mixer.cpp`. It is 1 on a phone and on a computer, and a half on the console: games for a television are mixed to an average of about -24 LUFS, and with a half the story and Versus both come to about -21. Nothing ever goes over -1 dB.

## Making the sounds again

Only needed if you want to change how something is made.

```
sudo apt-get install ffmpeg fluid-soundfont-gm
python3 -m venv ~/df-audio && source ~/df-audio/bin/activate
pip install numpy scipy soundfile numba pocketsphinx pyworld kokoro-onnx sherpa-onnx
export DF_AUDIO_WORK=~/df-audio-work                 downloads and half-finished pieces live here, not in the repository

python fetch.py                                      the open recordings (25 MB)
python fetch.py speech                               the speech engines (1.3 GB, only for voices.py and crowd.py)

python fight.py                                      fists, boots, cloth, dirt, puddles
python body.py                                       breath, heart
python cries.py                                      grunts and groans
python place.py                                      the night, the trucks, small props, the menus
python music.py                                      all the music
python voices.py                                     every spoken line and its mouth movements (an hour or two)
python crowd.py                                      the lot full of people. Run it after voices.py
```

Versus brought its own fighters, so it has its own files. They use the ones above and change nothing the story plays:

```
python versus_clips.py                               the recordings only Versus needs (60 MB)
python versus_blows.py                               shins, knees, and somebody put into the gravel
python versus_men.py                                 the four men, and what Boone and Truck add
python versus_beasts.py                              the creatures with a throat
python versus_things.py                              fire, iron and lights
python versus_crowd.py                               the lot when somebody goes down
python versus_music.py                               the fighter screen, the face-off, the winner, two short signals
python versus_lines.py                               Lonnie calls the fights, the lot hollers names (an hour or two)
python versus_only.py                                last: writes down which files the page may fetch while the game already runs
```

The places Versus can be fought in have theirs as well, in `assets/audio/places/`. A page loads only the sounds of the place that was chosen:

```
python places.py fetch                               the recordings only the places need
python places.py                                     people, bells, rockets, wind, sheep, and stone and carpet underfoot. Then versus_only.py once more
```

`step_stone` is what `step` sounds like where `scene.txt` says `under stone`; the same goes for `scuff`, `crunch`, `slam` and the rest, and for `_carpet`. They are as loud as the ones on the lot, so a fight is as loud everywhere. What a place itself makes stays well under a jab: a bed arrives at about -35 LUFS, a single far sound at no more than -28.

Add names to make only some of them: `python fight.py crunch punch_heavy`, `python voices.py lonnie`, `python voices.py in_16`.

Some story lines keep an early performance that no newer one has beaten. For those only the tone was mended: `python finish.py <folder with the earlier files> 1 in_02 co_jab_1`. The number says how far to go, from 0 to 1. Their mouth movements stay as they are.

`python listen.py file.ogg` tells you what a trained listener takes a sound for, which is handy when your own ears are tired.

| File | What it is |
|---|---|
| `kit.py` | The workbench: filters, echoes, levels, loading and saving |
| `fetch.py` | Where every outside recording comes from, who made it, and its licence |
| `pieces.py` | Single stones, slaps, steps and breaths cut out of those recordings |
| `fight.py` `body.py` `cries.py` `crowd.py` `place.py` `music.py` | The sounds themselves |
| `band.py` | The instruments |
| `voices.py` `throat.py` `accent.py` | The stand-in voices and their West Texas |
| `finish.py` `mouths.py` | The last steps for any voice, made or recorded |
| `fit_voices.py` | Turns your recordings into finished lines |
| `versus_clips.py` `versus_voices.py` | For Versus: its recordings with their licences, and the tools that turn an animal or a machine into somebody |
| `versus_blows.py` `versus_men.py` `versus_beasts.py` `versus_things.py` `versus_crowd.py` `versus_music.py` `versus_lines.py` | The sounds of Versus themselves |
| `places.py` | The sounds of the plaza and the high yard, and the ground under the feet there |
| `versus_only.py` | Writes `assets/audio/versus_only.txt`, the files a phone can fetch after the first picture: all of Versus, and what the story plays once the fight is over |
| `listen.py` | Two trained listeners that judge the results |

To hear it all mixed the way the game does it, build and run the sound test. It plays a made-up 40 seconds of fight into a file and checks for clicks, clipping and slowness:

```
cd demo
cmake -G Ninja -S . -B build && cmake --build build --target audio_test
DF_ASSETS=assets build/audio_test night.wav
```

## Who made what

`python places.py credits` prints the full list (`python versus_clips.py credits` without the places, `python fetch.py credits` only what the story uses). Everything outside is free to use in a game you sell. The recordings marked CC BY, and Pocket TTS, also ask to be named in the credits. `demo/THIRD_PARTY.md` does that.
