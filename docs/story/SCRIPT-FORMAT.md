# Script format guide

How every chapter of the *Destiny Fighter* story script is written, so that writers, voice actors, cinematics and gameplay teams can all read the same page. Story facts (names, places, dates, records, flags) live in the [story bible](00-story-bible.md); this guide covers only the format.

The script is a **game script**: voiced cinematics (cutscenes) plus the missions, fights and choices that sit between them. Write it like a screenplay, then add the gameplay blocks below.

---

## 1. Chapter header

Every chapter file opens with a summary table:

| Field | Example |
|---|---|
| Chapter | 3 — "Show Money" |
| Where | Fictional hub name *(real-world inspiration)* |
| When | Month Year · protagonist age |
| Record | Before → after, canonical all-wins line (e.g. `Pro 0-0 → 2-0`) |
| Learns | Techniques unlocked this chapter |
| Attribute focus | e.g. Cardio, Takedown defense |
| Path | `ALL`, `PATH:HANDSHAKE` or `PATH:PEN` (see section 6) |

Then a 3–6 sentence **chapter summary**, then the scenes in order. The last scene is followed by an end line (`**END OF CHAPTER 3**`, or `**END OF PROLOGUE**` / `**END OF EPILOGUE**`), a `---` rule and `## Production notes`.

---

## 2. Cinematic scenes

Number scenes `chapter.scene` and give each a heading (Chapter 9's two versions use `9H.scene` and `9P.scene`, so their IDs never collide):

```
### 3.2 · INT. DUSTY GYM — NIGHT · cinematic
```

- Action lines: present tense, short, visual. Write what the camera sees and hears, not what characters think.
- Dialogue: character name in bold caps, an optional parenthetical in italics, then the line.

```
**COACH**
*(not looking up from the hand wraps)*
You're late. Late's a habit. Habits lose fights.
```

- Keep cinematics tight: most run 1–3 minutes (roughly 150–450 words). A few big scenes per act can run longer.
- Voice-over and off-screen speech go in an italic parenthetical after the bold name: `**MARI** *(V.O.)*`, `**RUBEN** *(O.S.)*`.
- Mark the player taking control with `→ GAMEPLAY` and the return to a cutscene with `→ CINEMATIC`.

---

## 3. Mission blocks

```
#### MISSION 3-B · "Title"
- **Type:** Story mission / Training lesson / Side activity
- **Objective:** what the player must do
- **Play:** 2–4 lines on how it plays
- **Fail:** what triggers MISSION FAILED (or "none")
- **Bonus goals:** optional goals for a gold medal
- **Ambient lines:** a few lines characters say during play
- **Reward:** technique / attribute points / money / unlocks
```

**Ambient lines** go one to a bullet under the field, with the speaker in bold caps, as in a scene: `  - **LONNIE** *(at the slots)*: "I'm not playing. I'm looking."`. Put a path or condition in the parenthetical (`*(Pen)*`, `*(if home)*`). A quick exchange stays on one bullet, joined with ` / `. A mission with no ambient lines says `none.` and names the sound instead.

**Training lessons are never a grind.** One lesson teaches one precise technique in 1–3 minutes of play: the master shows it (cinematic), the player drills it (short, forgiving interactive drill), then the technique is *mastered by landing it in real fights or sparring*. Attribute growth comes from camp choices, sparring and fights, not from repeating mini-games.

---

## 4. Fight blocks

```
#### FIGHT · Hero vs. Opponent "Nickname"
- **Event:** fictional event name · venue · amateur/pro · 3×5 min (or 5×5 title)
- **Stakes:** MUST-WIN (MISSION FAILED on loss) / LOSE-ABLE (consequences listed)
- **Opponent:** style, record, strengths, tells, one human detail
- **Story beats by round:** what the fight should feel like round to round
- **Corner (between rounds):** lines for winning, even, and losing states
- **Commentary:** 2–4 sample lines from the fictional broadcast team
- **Outcomes:** KO/TKO · Submission · Decision → which scene variant follows
```

Rules for fights:

- **Must-win** fights end in `MISSION FAILED` with a quick retry from the start of the fight or the last round break. The story never continues on a loss in a must-win fight.
- **Lose-able** fights (underground side fights, optional bouts) let the story continue, but cost something: money, reputation, an injury, or a relationship beat.
- **The tryout fight is special:** both a win and a loss are valid. Write both scene variants.
- Corner advice should be specific and useful ("he drops his right after the jab — come over the top") and match each coach's voice.
- Everything is realistic: cuts, swelling, fatigue, knockdowns, doctor checks, referee stoppages, judges' scorecards. No superhuman feats.

---

## 5. Choice blocks

```
#### CHOICE 5 · "Title"
- **[A] Option text** → consequence · sets `PATH:HANDSHAKE`
- **[B] Option text** → consequence · sets `PATH:PEN`
```

Small choices (dialogue tone, who to help, side deals) can change later lines, relationships and rewards. Big choices change paths (section 6). Every path still reaches the top promotion.

---

## 6. Branch tags

Mark content that only happens on one path with a tag at the start of the block:

- `ALL` — everyone sees it (default; may be omitted)
- `PATH:HANDSHAKE` / `PATH:PEN` — the two main paths after the choice at the end of Chapter 5 (stay with Deacon, or sign with Covenant)
- `IF:<flag>` — a smaller condition, e.g. `IF:TRYOUT_WON`, `IF:TRYOUT_LOST`, `IF:DIVE_TAKEN`. Use only flags from the bible's flag list (§8.5).

**How far a tag reaches.** A tag covers everything after it (the rest of its paragraph and every line below) until the next tag or the next heading (`##`, `###` or `####`). A `→ GAMEPLAY` or `→ CINEMATIC` hand-off does not end it. When a tagged beat ends and the scene goes on for everyone, close it with `ALL`, on its own line or in bold at the start of the next paragraph. An inline variant in parentheses, *(`IF:X`: ...)*, covers only what is inside the parentheses.

When a scene has variants, write each variant under the same scene number with its tag. A variant that swaps out only the text just above it says so after its tag: `IF:PORT_LOST` · replaces the line above (or *the version above*, *the call above*).

A line that changes only with the result of a fight earlier in the same chapter needs no flag: mark it in italics, *After a win:* / *After a loss:* (or *After a KO/TKO:* and so on). Use a flag only when a later chapter reads the result.

Records change when the player loses a lose-able fight, so dialogue and commentary use the tokens `{PRO_RECORD}` and `{AM_RECORD}` instead of hard-coded records. Only chapter headers show the canonical numbers. Boxing, Muay Thai and traditional-wrestling records have no token: they appear only in chapter headers, and announcers introduce those bouts without a record (a debut is simply a debut).

---

## 7. Languages and subtitles

Characters speak the language they would really speak. Write the line in English and tag the language; voice actors record it in that language and the game subtitles it.

```
**OLD COACH** *[Avar, subtitled]*
Again. Your legs are asleep.
```

- Use English where it is natural (international gyms, fighters who learned English, the hero speaking).
- A few untranslated words are fine when meaning is clear from context.
- Never mock accents or write dialect phonetically. Show character through word choice and rhythm.

---

## 8. Naming and real-world rules

- **No real promotions, brands, logos, gyms, fighters, coaches, commentators or venues.** Use only names from the story bible's name list. If you need a new name, invent one and flag it with `(NEW NAME — check)`.
- Never use trademarked fight terms of real promotions (see `docs/research/05-ip-and-legal-guardrails.md` and the bible's banned list, §11.3). Say "the cage"; Ironspire's twelve-sided cage is "the Twelve". Never describe an eight-sided cage.
- Real countries, states, regions and cities may be named (place names need no permission). The hero's hub towns, and every gym, venue, promotion and business, use the bible's invented names. Las Vegas is always Neon Basin, and no real casino, arena, hotel or bar is ever named.
- Portray every culture with respect and specificity. No stereotypes, no mockery of faith or customs.

---

## 9. Tone and rating

- Rated **M / PEGI 18**: strong language, blood, alcohol, gambling and violence are allowed when they serve the story. No slurs.
- Grounded and emotional: a sports epic with a Southern crime-drama edge, not a superhero story.
- Humor comes from character, never from mocking places or people.
- Every chapter needs at least one quiet human scene between the fights.
