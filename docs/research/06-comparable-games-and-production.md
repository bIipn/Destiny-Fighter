# Destiny Fighter Research Dossier 06: Comparable Games and the Production Reality Check

## Key takeaways for the story team

- **Nobody has made this game, but every piece exists somewhere.** Fight Night Champion (2011) proved that a scripted, cinematic sports-fight drama works, but reviewers said you could finish it "in an afternoon." EA Sports MMA (2010) sent players around the world to learn moves at famous gyms, but only through menus. Shenmue, the Yakuza series and Street Fighter 6 proved that learning from masters in explorable towns is fun, but none of them is a realistic MMA sim.
- **EA has started moving into our lane [RECENT].** EA Sports UFC 6 (June 19, 2026) added "The Legacy," a 1–2 hour scripted prologue starring a collegiate wrestler, and a career mode with 10 times as many choices as UFC 5. Reviewers liked the writing but called it too short, and said the training camps still "feel like a slog." EA's official release lists only PS5 and Xbox Series X|S (some early coverage mentioned PC), so PC/Steam appears to have no modern, realistic MMA story game.
- **Our story spine copies EA's career skeleton.** UFC 5's career also opens with a backyard brawl and a coach (Coach Davis) who "rags on you" for it, then a tryout-show call-up. The ladder itself can't set us apart. Characters, places, masters and consequences have to.
- **Training is the most common complaint about MMA career modes.** Reviewers called EA's training a "tedious loop" (2014) and a "slog" (2026). Fight Night Round 4's mini-games were too hard and too repetitive. Stat decay is the most hated mechanic of all: Punch Club's sequel removed it. What works is short, in-world drills that teach a skill and then test it, each tied to a master.
- **The best models tie learning to places and people.** GTA San Andreas has one fighting style per city gym, and you learn it by beating the trainer. In Sleeping Dogs, each jade statue returned to Sifu Kwok unlocks a technique. EA MMA's trainers later talk in your corner. Street Fighter 6 unlocks a master's moves through your bond with them. For us: one hub, one master, one technique family, one test fight.
- **Rockstar branches late and cheaply.** GTA IV has two endings, GTA V three, and Red Dead Redemption 2 four for Arthur, shaped by the honor system (unverified). Keep the spine linear, track one reputation axis, and spend the branching budget on 2–3 endings and an epilogue.
- **For a small team, dense hubs beat an open world.** Ryu Ga Gotoku Studio shipped ten Yakuza-family games in the decade Rockstar shipped two, partly by reusing its Kamurocho district. Clair Obscur: Expedition 33 won The Game Awards 2025 Game of the Year with a core team of 30–40 people and a budget under $10 million, by choosing focused, linear levels over an open world.
- **The realism players notice most** is damage that changes the fight (cuts, swelling, doctor checks), stamina, grappling they can read (the series' oldest complaint) and fight-night presentation (corner, referee, announcer). UFC 5's doctor stoppages were praised as realistic but criticized for breaking the flow of the fight.
- **Rockstar's scale is out of reach.** RDR2 took about seven years across ten studios: a 2,000-page main script, 2,200 days of motion capture, 1,200 actors (700 with lines), 300,000 animations and 500,000 lines of dialogue. The achievable target is Rockstar's tone in a mid-budget ("AA") footprint.
- **Unreal Engine 5 closes much of the visual gap.** Since UE 5.6 (June 2025), MetaHuman runs inside the engine and captures facial performance from webcams, phones or audio alone. Nanite, Lumen and Fab's scanned assets cover photoreal places. Epic's own reference workstation pairs a Threadripper PRO CPU and 256 GB of RAM with an RTX 4080.
- **Voice acting is a real budget line.** SAG-AFTRA's 2025 agreement ended an 11-month strike and added raises plus consent rules for AI voice replicas. In 2023 figures, newcomers earned about $100–$250 an hour and union day rates ran about $450–$2,000. Native-language performances with subtitles are affordable if casting starts early.

*Conventions.* Prepared 2026-12-18.
- Real games, studios, gyms and fighters appear only as research inspiration. Every name proposed for the game is invented.
- The shared web-search budget ran out partway through this research. Claims resting on background knowledge are marked (unverified), and the names in "Candidate names" could not be web-checked, so each is marked (NEW NAME — check).
- [RECENT] marks facts from 2025–2026. (unverified) marks background knowledge I could not re-check this session.
- "The top promotion" means the real-world model, the UFC. Dossier 04's web-checked stand-in for it is **VERTEX**.
- Dossier 05 (IP guardrails) governs trademarks.

---

## 1. Has this game already been made?

### 1.1 MMA and boxing games with career or story modes

| Game (year) | What its story or career did | Praised | Criticized | Lesson for us |
|---|---|---|---|---|
| **EA Sports MMA** (2010) | Bas Rutten trains your created fighter. You fly to gyms run by MMA luminaries and complete challenges to unlock up to 16 special moves, and those trainers then speak in your corner ([Kotaku](https://kotaku.com/review-ea-sports-mma-5671796), [Engadget](https://www.engadget.com/2010/10/19/ea-sports-mma-review/)) | The world travel was called "perhaps the greatest part" of the career ([GamesRadar](https://www.gamesradar.com/ea-sports-mma-review)); in-depth training with "very realistic training methods" ([Destructoid](https://destructoid.com/?p=70686)) | You can't really learn the game without grinding through the career's training steps ([VideoGamer](https://www.videogamer.com/reviews/ea-sports-mma-review)) | The closest precedent to our "travel to masters" spine. Do it in walkable places instead of menus |
| **Supremacy MMA** (2011) | Arcade underground MMA. Each fighter gets a gritty story (a prison or casino start) told in comic-book panels ([GameRant](https://gamerant.com/supremacy-mma-reviews/)) | The premise was "really cool" ([GamingBolt](https://gamingbolt.com/supremacy-mma-review)) | "Painful" dialogue and voice acting ([WeGotThisCovered](https://wegotthiscovered.com/gaming/supremacy-mma-review/)); short stories; only two women, whose stories end after a few bouts | Grit without strong writing and acting comes across as cheap |
| **Fight Night Round 4** (2009) | Legacy career, with training mini-games | The boxing itself | Mini-games too hard for a new fighter and repetitive, though skippable with little penalty ([Kotaku](https://kotaku.com/fight-night-round-4-review-boxing-beautiful-5304510), [Giant Bomb](https://www.giantbomb.com/reviews/fight-night-round-4-review/1900-171/)) | Let players auto-sim drills they've already cleared |
| **Fight Night Champion** (2011) | Champion Mode: Andre Bishop is framed and fights his way out of prison toward a title. The prison fight doubles as the tutorial ([GameSpot](https://www.gamespot.com/reviews/fight-night-champion-review/1900-6301478/)), and the mode "starts your career with a big loss" ([Kotaku](https://kotaku.com/fight-night-champion-starts-your-career-with-a-big-loss-5725940)) | "An excellent blend of gameplay and writing" ([Game Informer](https://gameinformer.com/games/fight_night_champion/b/ps3/archive/2011/02/23/a-dramatic-finish-in-a-fight-to-the-top)) | Rocky clichés (GameSpot); "finish in an afternoon" ([VideoGamer](https://www.videogamer.com/reviews/fight-night-champion-review)) | Proves that a scripted fight drama works. Its main weakness was length |
| **UFC Undisputed 3** (2012) | A 15-year career, plus a PRIDE rules mode | "Best mode is its Career" ([Kotaku](https://kotaku.com/ufc-undisputed-3-the-kotaku-review-5885841)); a "better, understandable submission system" ([GameRevolution](https://www.gamerevolution.com/review/54364-ufc-undisputed-3-review)) | PRIDE was "a rule set swap" more than a real mode ([GamesRadar](https://gamesradar.com/ufc-undisputed-3-review)) | Foreign rule sets make good regional flavor |
| **EA Sports UFC** (2014) | Three training sessions between fights, using mini-games lifted from the challenge mode ([Engadget](https://www.engadget.com/2014/06/24/ea-sports-ufc-review-jon-barebones-jones/)) | Fun at first | "A tedious loop of training, stat upgrades, and fights" ([Common Sense Media](https://www.commonsensemedia.org/game-reviews/ea-sports-ufc)) | Repeated drills kill a career mode |
| **EA Sports UFC 3** (2018) | G.O.A.T. career: promo choices build fans, hype, rivalries and bigger contracts ([EA](https://www.ea.com/games/ufc/ufc-3/news/ways-to-play-ufc-3-modes)); goals include 5 million followers or 21 wins ([God is a Geek](https://www.godisageek.com/reviews/ufc-3-review)) | "A huge success" ([Game Informer](https://gameinformer.com/games/ufc_3/b/xboxone/archive/2018/01/30/ea-sports-ufc-3-game-informer-review)); captures fight-hype culture ([Uproxx](https://uproxx.com/sports/ea-ufc-3-review-ps4-xbox-one-career-mode-ultimate-team)) | Can't hold attention like online play ([Trusted Reviews](https://www.trustedreviews.com/reviews/ufc-3/)) | Fight-week promotion can be playable |
| **EA Sports UFC 4** (2020) | Training camps overhauled: invite fighters to learn their moves; moves level up as you use them ([Game Informer](https://www.gameinformer.com/index.php/review/ea-sports-ufc-4/ufc-4-review-another-worthy-title-defense)) | Growth by use; one reviewer called it "a dream" | "A flashier version of UFC 3" ([Dualshockers](https://www.dualshockers.com/ea-sports-ufc-4-review/)) | Growth by use feels natural |
| **EA Sports UFC 5** (2023) | Backyard brawl, then a coach, then a tryout show, then the top promotion. Damage now affects performance, and doctors can stop fights ([GamingBolt](https://gamingbolt.com/ea-sports-ufc-5-review-ready-to-stumble)) | Weighty striking; dangerous submissions | Career "copy-and-paste" from UFC 4 ([Wccftech](https://wccftech.com/review/ea-sports-ufc-5/)); "no real storyline" | Same skeleton as ours, with no story on top |
| **EA Sports UFC 6** (2026) [RECENT] | **The Legacy**: a 1–2 hour prologue as collegiate wrestler Chris Carter, built around a feud with a former training partner; cutscenes and two brawls lead into career mode ([Bloody Elbow](https://bloodyelbow.com/2026/06/11/ea-sports-ufc-6-review-fighter-first-focus-puts-the-spotlight-on-the-stars/), [The AU Review](https://www.theaureview.com/games/ea-sports-ufc-6-review/)). The career has "10 times as many choices as UFC 5" ([Wikipedia](https://en.wikipedia.org/wiki/EA_Sports_UFC_6)); reviewers say those choices affect popularity, rivalries, injuries and sponsors. Hall of Legends: walk-through museums for three stars. A PRIDE expansion was scheduled for December 11, 2026 ([Yahoo Finance](https://finance.yahoo.com/media-advertising/articles/ea-sports-ufc-6-unveils-160000439.html); release not re-checked) | "Writing deep, performances believable" (The AU Review); fighters feel individual thanks to more than 1,000 new animations | Too short; one review called the story "not massively compelling"; training camps "a slog"; grappling unchanged (Bloody Elbow) | Demand for MMA story is proven. We should be the full-length version, on PC |
| **Undisputed** (2024, PC and consoles) | Licensed boxing sim; career mode with no cutscenes | Competent and deep for some ([GamingBolt](https://gamingbolt.com/undisputed-review-managing-the-fight)) | Reviewers called the career "bland," "dull" without cutscenes, and missing training mini-games and weight-class changes (review roundup including [The AU Review](https://www.theaureview.com/games/undisputed-review/) and [Shacknews](https://shacknews.com/article/141699/undisputed-review-impressions); individual quotes not tied to one outlet) | Sim-first studios tend to underinvest in story |
| **Def Jam: Fight for NY** (2004) | Story mode with create-a-fighter. Five styles (street fighting, kickboxing, martial arts, wrestling, submissions); you can learn up to three by earning development points ([GameSpot](https://www.gamespot.com/reviews/def-jam-fight-for-ny-review/1900-6107923/)) | Deep creation; Metacritic 83 on PS2 | You can only create a fighter by starting a new story | Mixing styles works as a story reward |
| **Rocky Legends** (2004); **Big Rumble Boxing: Creed Champions** (2021) | Film-based careers, each boxer with tailored training mini-games ([Worth Playing](https://www.worthplaying.com/article/2004/10/15/reviews/19913-ps2-review-rocky-legends/)); arcade dialogue ladders with rhythm-based montage training ([Common Sense Media](https://www.commonsensemedia.org/game-reviews/big-rumble-boxing-creed-champions)) | "A nice mix of plot, action, and some very fun mini-games" (Worth Playing) | Shallow boxing ([GameSpot](https://www.gamespot.com/reviews/rocky-legends-review/1900-6109592/)); thin modes ([Screen Rant](https://screenrant.com/big-rumble-boxing-creed-champions-game-review/)) | Montage-style training sets the right tone |

Creed: Rise to Glory (2018, VR) also has a short film-based career (unverified). Sports story modes outside combat are useful too: Madden's "Longshot," FIFA's "The Journey" and NBA 2K's MyCareer stories (unverified details in 2.4).

### 1.2 Hub and open-world games built on learning to fight

| Game | How you learn | The place | Praised | Criticized | Lesson for us |
|---|---|---|---|---|---|
| **Shenmue** (1999) | Move scrolls and masters, sometimes behind a physical test such as catching falling leaves or punching a cherry tree ([Hardcore Gaming 101](https://www.hardcoregaming101.net/shenmue/)) | Dobuita in Yokosuka, recreated with 1,200+ rooms and "Magic Weather" reportedly modeled on real mid-to-late-1980s weather ([Wikipedia](https://en.wikipedia.org/wiki/Shenmue_(video_game))) | Immersion | Slow; Edge called it "a game of middle management" (Wikipedia) | Give masters physical tests, but never cash gates |
| **Yakuza / Like a Dragon, Judgment** (2005–) | Training side stories. Lost Judgment's boxing gym has its own levels and skill tree ([RPGFan](https://www.rpgfan.com/feature/lost-judgments-school-stories-taught-me/)) | Kamurocho, a fictional Kabukicho, reused in almost every game ([GamesRadar](https://www.gamesradar.com/like-a-dragon-lead-explains-how-10-yakuza-games-were-made-in-the-time-between-gtas-i-dont-think-many-companies-are-doing-this/)); compact and vertical ([PC Gamer](https://pcgamer.com/games/action/a-unique-aspect-of-japanese-architecture-turned-out-to-be-a-key-reason-the-like-a-dragon-games-can-reuse-assets-so-effectively-and-deliver-more-compact-memorable-open-worlds-than-western-cities)) | Dense side stories; the boxing gym is "almost a game unto itself" | Not surveyed here | Hubs that return and change |
| **Sleeping Dogs** (2012) | Return stolen jade statues to Sifu Kwok; each one unlocks a melee technique ([GamesRadar](https://www.gamesradar.com/sleeping-dogs-jade-statue-locations-guide)) | Open-world Hong Kong | Combat that rewards timing ([GamingTrend](https://gamingtrend.com/game_reviews/sleeping-dogs)); "rhythmic," Arkham-like fighting ([God is a Geek](https://godisageek.com/2012/08/sleeping-dogs-review/)) | n/a | Exploration feeds technique learning |
| **GTA San Andreas** (2004) | Three gyms: boxing at Ganton Gym (Los Santos), kung fu at Cobra Martial Arts (San Fierro), kickboxing at Below the Belt (Las Venturas; some guides say Muay Thai). You need 35% muscle and must beat the trainer to learn; one style at a time ([GTA Wiki](https://gta.wiki/w/Gyms_in_GTA_San_Andreas), [SegmentNext](https://segmentnext.com/gta-san-andreas-fighting-styles)) | Three cities | Players loved the body stats (unverified) | A 12-hour lockout after big daily gains (GTA guide roundup, e.g. [gtabase](https://www.gtabase.com/gta-san-andreas/side-missions/gyms)); eating upkeep (unverified) | Each city teaches a style, and you earn it by beating the teacher |
| **Street Fighter 6, World Tour** (2023) | Your avatar learns the styles of 18 masters at launch (26 later); the deepest moves need high bond levels ([Red Bull](https://www.redbull.com/us-en/world-tour-mode-street-fighter-6), [Kotaku](https://kotaku.com/street-fighter-6-review-world-tour-story-mode-roster-1850481281)) | A semi-open city plus trips abroad ([Windows Central](https://www.windowscentral.com/gaming/street-fighter-6-review)) | A "discreet tutorial" for its fighting systems ([GamesRadar](https://gamesradar.com/street-fighter-6-review)) | Grinding to max out masters; a shallow story | Treat masters as relationships, without the grind |
| **Punch Club** (2016); **Punch Club 2** (2023) | Management sim: train, eat, work, sleep | 2D | "Oddly satisfying" ([Bonus Stage](https://www.bonusstage.co.uk/archives/92447)) | Stat decay felt like padding; an Easy mode removes it and the sequel dropped it ([Nintendo World Report](https://www.nintendoworldreport.com/review/47293), [Nintendo Life](https://www.nintendolife.com/reviews/3ds-eshop/punch_club)); the sequel felt like "a rehash" ([NoobFeed](https://www.noobfeed.com/reviews/2126/punch-club-2-fast-forward-pc-review)) | Never make stats decay |

### 1.3 Indie and announced projects [RECENT]

- **MMA Life Simulator** (Steam, January 29, 2026): a story-driven life sim about a young fighter rising through underground MMA, with dialogue and multiple endings. It is not a fighting sim, and it carries adult-content tags ([Steam](https://store.steampowered.com/app/2655080/MMA_Life_Simulator/)).
- **MMA Empire** (February 10, 2026): free-to-play promotion management, no story ([Steam](https://store.steampowered.com/app/4201270/MMA_Empire/)).
- **MMA Tactics – Martial Arts**: turn-based tactical MMA with permanent death; the store listing shows October 1, 2026 ([Steam](https://store.steampowered.com/app/5211900/MMA_Tactics__Martial_Arts_Demo/)).
- My searches found no announced realistic MMA story game. They were limited, so treat this as (unverified).

### 1.4 Verdict: what exists and what gap remains

**What exists:** realistic MMA sims with thin careers (EA UFC 1–6, UFC Undisputed 3); short cinematic fight dramas (Fight Night Champion, UFC 6's prologue); learn-from-masters towns in stylized or crime genres (Shenmue, Yakuza, Sleeping Dogs, GTA San Andreas, Street Fighter 6); and indie management sims.

**The gap** is a full-length (12–15 hour), fully voiced, mature, original story in which realistic MMA is the action: striking, clinch, wrestling, ground game and submissions. It should be set in dense, authentic hubs in real MMA regions, with each technique taught by a master. It should also be on PC, which EA's official UFC 6 release does not list ([EA press release](https://news.ea.com/press-releases/press-releases-details/2026/EA-SPORTS-UFC-6-Launches-Worldwide-Today-Inviting-Players-Everywhere-to-Fight-Their-Fight/default.aspx)).

Having no license is a strength here. EA must build its story around real fighters. We can build an original cast, which is exactly how Rockstar works: it prefers actors "whose voices you don't recognize" because that serves immersion ([Vulture](https://www.vulture.com/2018/10/the-making-of-rockstar-games-red-dead-redemption-2.html)).

**Two risks to watch.** EA's narrative push may grow in its next entry. And GTA VI appears to have launched by November 2026, judging by walkthrough guides published that month (e.g., [GamingBolt](https://gamingbolt.com/gta-6-where-to-buy-arthur-morgans-hat)), which resets players' expectations for open worlds. Its launch date and reception are unverified. We should not compete on world size.

---

## 2. Design lessons for our story mode

### 2.1 Making training fun, not grindy

**What the evidence says**
- Repetition is what kills it. EA UFC 2014's career was "a tedious loop." UFC 5's career "can get monotonous with its lack of additional activities" ([GamingBolt](https://gamingbolt.com/ea-sports-ufc-5-review-ready-to-stumble)). In UFC 6, camps "still feel like a slog... without much sense of accomplishment" (Bloody Elbow).
- Difficulty spikes hurt too. Fight Night Round 4's drills were brutal for a new fighter, and players leaned on auto-training.
- Budgets work better than chores. UFC 4 gave players a weekly point budget: reportedly 100 points a week, with sparring at 40, a training partner at 50, tape study at 30 and hype at 10 (per one review in a search summary; outlet not pinned down).
- Growth by use feels earned. In UFC 4 and 5, moves "evolve based on how much you use them," and sparring risks injury, which sets up real trade-offs (GamingBolt).
- Stat decay is resented, and grind for its own sake is a known trap (Punch Club, and Street Fighter 6's master bonds).
- Montage tone works. Rocky Legends' tailored drills and Creed Champions' rhythm-based montage were among the best-liked parts of those games.

**Rules for Destiny Fighter**
1. **Teach, then test.** Every drill teaches something the next fight demands. The test is a sparring session or a real fight against someone who punishes the old habit.
2. **Use montage grammar.** Play one drill for 2–5 minutes, then let a cut carry the weeks. Fight Night Champion and the Rocky films move time this way.
3. **No stat decay and no cash gates.** Masters ask for trust or a favor (a side story), never a fee.
4. **Auto-sim after the first clear**, with a small penalty, as Fight Night Round 4 allowed.
5. **Make growth visible in the world.** Show it in breathing, posture, footwork and the master's comments, not only in numbers.
6. **Cap each camp week at about three choices** (spar, study tape, recover, do press, help a local) and let the trade-offs drive the story: an injury, a missed family scene, an angry sponsor.

### 2.2 Weaving growth and technique learning into the story

- **One hub, one master, one technique family, one test.** This pattern shows up in GTA San Andreas's city gyms, EA MMA's world tour, Sleeping Dogs's statues and Street Fighter 6's masters.
- **Put the master in your corner.** EA MMA's trainers speak in your corner during fights (Kotaku). Our master's catchphrase-free coaching becomes the voice of the technique in later fights, including fights long after you leave that hub.
- **Let exploration unlock technique.** Sleeping Dogs's statues and Shenmue's scrolls show this. Unlocks come from side stories in the hub: helping a master's family, rebuilding a gym, earning a sparring invite.
- **Combine styles at the end.** Def Jam: Fight for NY capped fighters at three styles. Our finale should test the combination of what the hero learned, not any one style.
- **Keep the numbers quiet.** The UFC 4/5 approach (moves improve with use, plus a few points to spend) suits a story game better than heavy menus.

### 2.3 "Mission failed" and retry

- **Precedents.** Fight Night Champion opens with a big loss (Kotaku). In EA careers, losses go on your record rather than ending the game (unverified). UFC 5's opening brawl ends with no story payoff at all: "victory is obtained and then…nothing?" ([GamingBolt](https://gamingbolt.com/ea-sports-ufc-5-review-ready-to-stumble)). Films do this too: in *Rocky* (1976) the hero loses on the cards and wins the story.
- **Recommended model:**
  - **Key fights** (about 8–10) are must-win. A loss lets you retry from the start of the round you lost, through a quick corner screen where you change the game plan. Cutscenes become skippable on retry.
  - After 2 losses, the coach offers a tape-study hint, such as an opponent's tell. After 3, offer an optional story-assist difficulty.
  - **Branch fights** (about 6–8) can be lost. A loss changes the story instead of ending it: a new rival, a rebuild chapter, a detour to another master. Real careers absorb losses, as dossier 04's ladder shows.
  - **Scripted losses** happen only before player control or inside cutscenes. Never take away a fight the player just won.
  - Replace the "mission failed" banner with an in-world beat: the corner's post-fight debrief.

### 2.4 Branching paths and multiple endings

- **Rockstar (unverified).** GTA IV branches into two endings ("Deal" or "Revenge") near the end. GTA V's final choice gives three endings: kill Trevor, kill Michael, or save both. RDR2 combines Arthur's honor level with a final choice to produce four Arthur endings, then adds an epilogue. Rockstar's main path stays linear. Branches are late and few, and an honor system colors scenes rather than forking the story.
- **Choice-driven RPGs (unverified).** Mass Effect 3's 2012 backlash showed that endings must reflect the player's accumulated choices. The Witcher 3 decides Ciri's fate through a handful of small personal moments, which feel earned rather than like a menu.
- **Sports games (unverified details).** Madden's Longshot (2017) and FIFA's The Journey (2016–2018) used dialogue choices that changed draft position, manager trust and fan following. NBA 2K's scripted MyCareer stories drew complaints when they took control away from the player. UFC 6 [RECENT] ties dialogue choices to popularity, rivalries, injuries and sponsors.
- **For us:**
  - Keep the spine linear.
  - Track one reputation axis, roughly "clean vs. crooked": fight-fixing offers, PED pressure, dangerous weight-cut shortcuts, loyalty to the original coach versus a slicker manager.
  - Feed that axis into 3 endings plus epilogue variations, decided in the final chapter.
  - Branch the scenes and dialogue, not the fight list.

### 2.5 Open world or dense hubs?

- **The RGG model.** Kamurocho's reuse helped RGG ship "the tenth new game in the series... in the last ten years," while Rockstar shipped GTA V and RDR2. Director Masayoshi Yokoyama says building on the previous version "comes more from a drama or movie type of development, linear media content" ([GamesRadar](https://www.gamesradar.com/like-a-dragon-lead-explains-how-10-yakuza-games-were-made-in-the-time-between-gtas-i-dont-think-many-companies-are-doing-this/)). Players forgive the reuse because they grow attached to places that come back ([Automaton](https://automaton-media.com/en/news/like-a-dragon-cleverly-avoids-complaints-about-reused-assets-by-getting-players-emotionally-attached-to-its-recurring-locations/)), and compact, vertical districts stay memorable ([80.lv](https://80.lv/articles/like-a-dragon-devs-on-the-effective-reuse-of-kamuroch-map-assets)).
- **Clair Obscur.** It stayed under $10 million by "sticking to a focused, linear and stylized structure rather than chasing expensive open-world trends." It used corridor levels plus a miniature overworld for a sense of scale ([Wikipedia](https://en.wikipedia.org/wiki/Clair_Obscur:_Expedition_33)).
- **For us:**
  - Build 6 dense hubs, each about one main street with 2–3 side lanes, or a village center: roughly 8–15 enterable interiors and 3–6 side stories each.
  - Travel between hubs through cinematic transitions or a map, never long drives.
  - Reuse the hometown hub three times (start, a mid-game return, finale), changed by season and story events.

---

## 3. What makes MMA feel real

**What players praise in EA UFC**
- **UFC 5** ([GamingBolt](https://gamingbolt.com/ea-sports-ufc-5-review-ready-to-stumble)): weighty, responsive striking. You must manage stamina and target body parts. AI opponents adapt to your game plan. Submissions "feel dangerous." Cuts are realistic and affect performance, and a doctor can stop a fight when you target a swollen eye. Cinematic knockout replays.
- **UFC 6** [RECENT] (Bloody Elbow): more than 1,000 unique animations make fighters move like their real counterparts, and style perks reward fighting the way that fighter does.
- **UFC Undisputed 3**: a "better, understandable submission system" (GameRevolution) and new cage-based grappling (God is a Geek, per review roundup).

**What feels fake or frustrating**
- Grappling. In UFC 6 it is unchanged and "feels more like a mini-game to avoid than ever before" (Bloody Elbow).
- From UFC 5 (GamingBolt):
  - Ground-and-pound is "utterly lacking," and fighters escape locked-in submissions too easily.
  - Some strikes register when they shouldn't, and combinations lack snap.
  - Inputs are convoluted.
  - The doctor walks in and out repeatedly, which breaks the flow.
  - The announcer skips full introductions.
- UFC 6's slow-motion "flow state" has "moments of feeling overpowered" (Bloody Elbow). A gamey power like that breaks our "no superpowers" rule.

**Realism features, ranked for our game**

| Rank | Feature | What to do | Precedent | Story use |
|---|---|---|---|---|
| 1 | **Damage that changes the fight** | Cuts, swelling, closing eyes, knockdowns, doctor checks that resolve in seconds | UFC 5's damage system and doctor stoppages | Injuries carry over into the next scene and the next camp |
| 2 | **Stamina and cardio** | Fatigue drags on speed, defense and takedowns; skipping camp lowers maximum stamina | UFC 5 | The late starter's real weakness, and a training arc |
| 3 | **Grappling players can read** | Clear positions, transitions and cage work; no mini-game overlays | Praised in UFC Undisputed 3; EA's weakest area | The wrestling and grappling masters' hubs |
| 4 | **The corner between rounds** | A 60-second interactive corner: pick 1 of 3 instructions; the cutman works on the eye | EA MMA's trainers in your corner | The main story voice inside fights |
| 5 | **Referees** | Warnings, stand-ups, point deductions, early or late stoppages (design suggestion; unverified as a player priority) | n/a | A bad regional stoppage versus a top-tier referee |
| 6 | **Commentary and fight-night ritual** | Short broadcast calls for big fights; a local PA voice for small shows; full walkout and introductions | UFC 5 was criticized for skipping announcer introductions | Callbacks to the hero's town and masters. Commentary needs a huge line count, so budget it carefully |

---

## 4. Production reality check

### 4.1 Scale: Rockstar versus what is achievable

| | **Red Dead Redemption 2** | **Clair Obscur: Expedition 33** | **Destiny Fighter target** (recommendation) |
|---|---|---|---|
| Time | About 7 years ([Vulture](https://www.vulture.com/2018/10/the-making-of-rockstar-games-red-dead-redemption-2.html)) | Started 2019; studio founded 2020; shipped April 24, 2025 | 3–4 years (estimate) |
| Team | Ten studios worldwide; about 250 people on two floors of the New York office alone | 30–40 core developers, 8 part-time freelance combat animators, plus contractors for motion capture, voice, testing and localization ([Wikipedia](https://en.wikipedia.org/wiki/Clair_Obscur:_Expedition_33)) | 20–40 core staff plus contractors (estimate) |
| Budget | Not disclosed. GTA V's reported budget was $265 million (Vulture) | "Less than $10 million" (director Guillaume Broche) | AA scale, still to be set |
| Script and capture | A 2,000-page main script; 2,200 motion-capture days; 1,200 actors, all SAG-AFTRA, 700 with lines | Five motion-capture actors; English and French voice studios | 250–400-page main script; 30–60 capture days; 40–80 speaking roles (estimates) |
| Content | 300,000 animations; 500,000 lines of dialogue; a 65-hour story with 5 hours cut before launch | Linear levels and a small overworld | 6 hubs; 18–24 story fights; a 12–15 hour main story |
| Human cost | "100-hour weeks" several times in 2018 (Vulture) | n/a | Plan the scope so the team doesn't crunch |

Clair Obscur also shows how to get celebrity value cheaply. Its famous actors worked "less than a day" but generated headlines. A vertical slice pitched to publishers at GDC in March 2022 "helped secure production funding" (Wikipedia).

### 4.2 The Unreal Engine 5 toolkit for realism on a small team

| Tool | What it gives us | Source or caveat |
|---|---|---|
| **Nanite** (virtualized geometry), **Lumen** (dynamic global illumination) | Film-quality meshes and lighting. Epic lists an RTX 2000-series, RX 6000-series or Arc A-series GPU or newer, with SM6 enabled, for Lumen and MegaLights | [Epic specs](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine) |
| **UE 5.6** [RECENT] (June 3, 2025) | Faster hardware ray tracing for Lumen, and 60 FPS device profiles | [Epic](https://www.unrealengine.com/en-US/news/unreal-engine-5-6-is-now-available) |
| **MetaHuman Creator** | Now inside the engine; a wide range of body shapes; outfits that resize to fit; a bigger database of real scans; may be used in any engine | Epic (UE 5.6) |
| **MetaHuman Animator** | Facial performance captured in real time from most webcams, many phones, or audio alone. Capture Manager also ingests stereo head-mounted camera footage | Epic (UE 5.6) |
| **Mocap Manager** and Live Link (Experimental) | Record and manage body capture inside the editor | Epic (UE 5.6) |
| **Sequencer**, Cinematic Assembly Toolset, Movie Render Queue | The cutscene pipeline. Sequencer can rescale scene timing to localized audio, which helps multilingual lip-sync | Epic (UE 5.6) |
| **Control Rig Physics** and built-in ragdoll (Experimental) | Procedural hit reactions and stumbles | Epic (UE 5.6) |
| **Motion Matching** | Responsive, realistic locomotion built from motion-capture libraries (production-ready since UE 5.4, unverified) | (unverified) |
| **Fab / Quixel Megascans** | Epic's unified asset store (launched October 2024), including photogrammetry scans for authentic surfaces; pricing changed after 2024 (unverified) | (unverified) |
| **Motion capture hardware** | Three routes: inertial suits (Xsens/Movella, Rokoko, Noitom), rented optical stages (Vicon, OptiTrack), or markerless video (Move.ai and similar). Grappling and clinch work hide markers and pile bodies together, so shoot it with two performers on a rented optical stage, and hire real MMA athletes and a fight coordinator | (unverified pricing; general industry practice) |

**Licensing:** the engine is free. A 5% royalty applies to a product's lifetime gross revenue above $1 million, and sales on the Epic Games Store are royalty-free ([Epic license](https://www.unrealengine.com/en-US/license)).

### 4.3 Recommended PC hardware

| Tier | Specification | Source |
|---|---|---|
| Epic recommended | Windows 11; quad-core 2.5 GHz or faster; 32 GB RAM; DirectX 12 GPU with 8 GB or more VRAM | [Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine) (page labeled UE 5.9 docs as of this check) |
| Epic's reference workstation | Lenovo P620; Threadripper PRO 7985WX; 256 GB DDR5 ECC; RTX 4080 16 GB; 2 TB plus 4 TB NVMe; 1400 W power supply. Epic calls 12–16 cores a practical baseline for compiling locally and recommends its Unreal Build Accelerator for distributed builds | Epic |
| Typical studio picks | Intel Core Ultra or AMD Ryzen 9000 for most users. Threadripper 9970X compiles about twice as fast as Core Ultra. GPU: RTX 5080 16 GB, RTX 5090 32 GB, or RTX PRO 6000 Blackwell 96 GB. RAM: 32 GB, or 64 GB+ for multi-hour light builds. Separate NVMe drives for the OS and projects, plus HDD or NAS for backup | [Puget Systems](https://www.pugetsystems.com/solutions/game-dev-workstations/unreal-engine/hardware-recommendations/) |
| Suggested by role | Writers: any laptop plus one shared test PC. Artists and animators: Ryzen 9 or Core Ultra 9, 64–128 GB RAM, RTX 5080/5090. Lighting, cinematics and builds: Threadripper, 128–256 GB RAM, RTX 5090 | Recommendation |

### 4.4 Voice acting realities

- **Union vs. non-union.** SAG-AFTRA's video game strike ran from July 26, 2024 to July 9, 2025. The new agreement guarantees annual raises for three years and higher pay on union games. It also requires consent and disclosure for AI digital replicas, and performers can suspend that consent during a strike. A separate localization agreement (November 2024) lets studios outside the US hire union actors to localize their games ([Wikipedia](https://en.wikipedia.org/wiki/2024%E2%80%932025_SAG-AFTRA_video_game_strike)). The exact 2025 scale rates are unverified; check SAG-AFTRA's rate sheets.
- **Typical rates** (2023 figures, before the new agreement): newcomers earn about $100–$250 an hour. Union day-player minimums run about $450–$2,000 a day. Per-game fees range from about $300 for small roles to $10,000+ for leads in bigger games ([Backstage](https://www.backstage.com/magazine/article/video-game-voice-actor-pay-76612/)).
- **Multilingual realism.** Characters should speak their own languages with subtitles, for example Russian and Avar in Dagestan, Thai in Thailand and Portuguese in Brazil. Cast native speakers rather than accented English, and hire cultural consultants. Clair Obscur used separate English and French voice studios plus a localization firm, and UE 5.6 Sequencer can rescale scenes to localized audio. Design subtitles to be readable during fights and corner scenes.
- **AI voices.** Treat AI voices as off-limits for principal characters. The 2025 union terms require consent for digital replicas. California's 2024 digital-replica laws (AB 2602 and AB 1836) point the same way, and Steam asks developers to disclose AI-generated content (both unverified this session).

---

## 5. Recommendations that should shape the story

1. **Length and structure.** Plan 5 acts and 18–22 chapters of 35–50 minutes each, for a 12–15 hour main story plus 5–10 hours of side content. Fight Night Champion's afternoon-long story and UFC 6's 1–2 hour prologue were both judged too short; RDR2's 65 hours is out of scope.
2. **Six dense hubs.** Hometown Texas (visited three times); a Texas city for the amateur and regional pro fights; three international master hubs (for example Dagestan, plus two picked from dossiers 01–03); and the top-promotion fight city. Each hub should be walkable end to end in 3–5 minutes.
3. **The fight budget.** Write 18–24 story fights: 8–10 must-win key fights with retry from the lost round, 6–8 branch fights where a loss changes the path, and the rest sparring or a master's test.
4. **Training per hub.** Each master hub gets 20–40 minutes of training in total, split into 3–5 drills of 2–8 minutes. Use teach-then-test, montage cuts, no stat decay, auto-sim after the first clear, and about three choices per camp week.
5. **Cutscene balance.** Aim for 2.5–3.5 hours of cinematics, about 20–25% of the main story. Keep scenes at 1–3 minutes and rarely run one past 5 minutes unskippable. Cut straight into the fight with no loading screen, as RDR2 does.
6. **Story lives inside fights.** The corner between rounds, the master's voice, the cutman, the referee and crowd reactions are where character beats happen during play. Give every key fight a dramatic question and a turn at a round break.
7. **Branch late and cheaply.** One linear spine, one reputation axis (clean vs. crooked), 3 endings plus epilogue variations, and branches that change scenes rather than fights.
8. **Masters are relationships.** Each master gets a personal side story whose completion unlocks the hub's signature technique. That technique then shows up as corner advice in later fights.
9. **Win on realism where players feel it.** Prioritize damage with consequences, stamina, readable grappling and fight-night ritual. Avoid slow-motion powers and drawn-out doctor checks.
10. **Cast for authenticity, not fame.** Plan 40–80 speaking roles with around 12 principals in full performance capture, native-language performances with subtitles, and an early union/non-union decision. Use one well-known voice at most, and only if it truly serves the story.
11. **Build a vertical slice first.** One hub, one master, two fights and one 3-minute cinematic, finished to final quality, before scaling up. Clair Obscur's slice helped secure its funding.
12. **Write modularly.** Keep a line budget per chapter, reuse corner and commentary lines across fights, and make sure every scene can be cut without breaking the spine, as Rockstar cut 5 hours of RDR2.

---

## Candidate names (NEW NAME — check)

These names were proposed for game systems. None could be web-checked, because the shared search budget was exhausted. Check each against trademarks, games and films before use.

| Name | For what | Inspired by |
|---|---|---|
| **Between Bells** | The interactive 60-second corner between rounds | EA MMA's trainers in your corner; the real one-minute rest period |
| **Camp Board** | An in-world whiteboard in each gym where the player plans a camp week (about three picks) | UFC 4's weekly point budget |
| **Mat Trust** | The relationship meter with each master that unlocks their technique | Street Fighter 6's master bonds; Sleeping Dogs's Sifu Kwok |

## Cautions and sensitivities

- **Don't reuse EA or real-world brand language.** That includes The Legacy, G.O.A.T., Hall of Legends, Fight Night, Champion Mode and tryout-show names. Defer to dossier 05.
- **Plan scope so the team doesn't crunch.** RDR2's 100-hour weeks are a warning, not a model.
- **Respect cultures in multilingual scenes.** Cast native speakers, don't generalize regions (for example, Dagestan's many languages, and Dagestan is not Chechnya), and handle religious practice with care.
- **Avoid the "mystical foreign master" trope.** Shenmue-style physical tests are good flavor, but masters in Dagestan, Thailand, Brazil or Japan should be working coaches with careers, families, money worries and their own goals. They should not be exotic sages who exist only to train the American hero. Let them disagree with him, and let him owe them something.
- **Handle Russia and the North Caucasus with current context [RECENT].** The war in Ukraine, sanctions and the region's conflict history are live issues. Keep politics personal and grounded, keep real officials and armed groups out, and check dossier 02 before writing those hubs.
- **Write small-town Texas without condescension.** Give the hometown specific work, faith, family and high-school sports, not jokes about rural poverty.
- **Underground fights are crimes, not a sport.** Cash bar fights are illegal in Texas, and Toughman-style contests have been banned there since September 1, 2005 (dossier 04). Play the opening as an outlaw world with real legal risk. Keep gambling and fight-fixing as story beats rather than a playable betting mini-game, which can complicate age ratings (unverified).
- **Depict weight cutting and head trauma responsibly.** See dossier 04.
- **Keep motion capture of strikes and grappling safe.** Use a fight coordinator, mats and controlled contact.
- **Grit needs craft.** Supremacy MMA shows that an underground setting with weak writing reads as exploitative.
