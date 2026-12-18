# Destiny Fighter

*Working title.* A realistic, fully voiced MMA story game for PC (Steam), built in Unreal Engine 5. The story comes first, and this repository holds it.

> **Status, December 2026:** story bible version 1 and the complete story script (15 chapter files, about 93,000 words), edited and cross-checked for continuity, cultural accuracy and IP safety, backed by six research reports.

---

## The story in one paragraph

Boone "Hardpan" Escalante is 24, a roughneck on a West Texas drilling rig, and the best fighter nobody has paid. His father signed away his legs to the oil company for $40,000. The house is headed for a tax sale. Boone's best friend books him cash fights behind a highway bar and then says the line that starts everything: *you've got real talent, and I know a guy.* The guy is Deacon Kittrell, an old heavyweight who runs a gym in a dead church. Win or lose the tryout, Deacon invests. From there the road runs through the regional circuit and out into the world: the body attack between brick kilns in Jalisco, survival on a floating gym on the Rio Negro, kicks and clinch in an Isaan rice village, chain wrestling in a Dagestani mountain village, and the empty hand on an Okinawan seawall. Halfway up, an agent offers a fortune if Boone signs page thirty-one and leaves his people behind. Every path ends in the main event at **Ironspire**, the world's top promotion. What changes is who is standing in his corner.

---

## Start here

| File | What it is |
|---|---|
| [Story bible](docs/story/00-story-bible.md) | The single source of truth: hero, cast, world, timeline, money, paths, endings, flags, naming and sensitivity rules |
| [Script format](docs/story/SCRIPT-FORMAT.md) | How every chapter is written: scenes, missions, fights, choices, branch tags |
| [Story page](docs/story/page/index.html) | A one-page visual summary of the bible |

## The script

| Chapter | Where | When | Stakes | Words |
|---|---|---|---|---|
| [Prologue · Payday](docs/story/script/00-prologue-payday.md) | Saltcedar, Texas | Oct, Year 1 | **Must-win** tutorial | 4,831 |
| [1 · Real Talent](docs/story/script/01-real-talent.md) | Saltcedar and Midland, Texas | Oct–Nov, Year 1 | Cash fights, a raid to escape, **must-win** Sale Barn | 6,325 |
| [2 · The Tin Church](docs/story/script/02-the-tin-church.md) | Saltcedar and Odessa, Texas | Dec, Year 1 – Feb, Year 2 | Tryout (win or lose), three amateur bouts | 6,252 |
| [3 · Show Money](docs/story/script/03-show-money.md) | Saltcedar and Odessa, Texas | Mar–May, Year 2 | **Must-win** pro debut | 6,274 |
| [4 · La Alcancía](docs/story/script/04-la-alcancia.md) | Tierra Quemada, Jalisco, Mexico | Jun–Jul, Year 2 | The body attack, a boxing debut on feast night | 6,284 |
| [5 · Two Offers](docs/story/script/05-two-offers.md) | Saltcedar, Texas | Aug–Sep, Year 2 | **Must-win** regional title, then the path choice | 6,295 |
| [6 · Two Rivers](docs/story/script/06-two-rivers.md) | Vila Jaraqui, Rio Negro, Brazil | Dec, Year 2 – Feb, Year 3 | Ground survival, a river-port card | 6,308 |
| [7 · The Gamblers](docs/story/script/07-the-gamblers.md) | Isaan and Bangkok, Thailand; Saltcedar | Mar–May, Year 3 | A stadium fight, then the Dive (fork) | 7,240 |
| [8 · Water Up the Mountain](docs/story/script/08-water-up-the-mountain.md) | Zalbari, Dagestan, Russia | Jul–Aug, Year 3 | **Must-win** at the Breakwater | 6,289 |
| [9H · One Bowl](docs/story/script/09h-one-bowl.md) | Kër Gaal, Dakar, Senegal | Oct–Nov, Year 3 | Handshake path only | 6,096 |
| [9P · The Lab](docs/story/script/09p-the-lab.md) | Mesa Rota Lab, New Mexico | Oct–Nov, Year 3 | Pen path only | 6,236 |
| [10 · Threshold](docs/story/script/10-threshold.md) | Neon Basin, Nevada | Jan, Year 4 | **Must-win** way into Ironspire | 6,244 |
| [11 · Empty Hand](docs/story/script/11-empty-hand.md) | Kubagusuku, Okinawa, Japan | Feb–Mar, Year 4 | Seawall kumite, then the Eye (fork) | 6,297 |
| [12 · Ironspire](docs/story/script/12-ironspire.md) | Neon Basin, Nevada | Apr, Year 4 | **Must-win** main event, four endings | 8,297 |
| [Epilogue · Home](docs/story/script/13-epilogue-home.md) | Saltcedar, Texas | Jun, Year 4 | Four ending variants | 3,876 |

Fights marked **must-win** end in MISSION FAILED and a retry if lost. Chapter 9 has two versions: [9H](docs/story/script/09h-one-bowl.md) for the Handshake path, [9P](docs/story/script/09p-the-lab.md) for the Pen path.

## Research

| Report | Covers |
|---|---|
| [01 · Training hubs: the Americas](docs/research/01-training-hubs-americas.md) | West Texas and the underground scene, New Mexico, Nevada, Mexico, Brazil, Cuba, Iowa |
| [02 · Training hubs: Europe and Eurasia](docs/research/02-training-hubs-europe-eurasia.md) | Dagestan, sambo, the Netherlands, Georgia, Ireland, Turkey, Azerbaijan |
| [03 · Training hubs: Asia, Pacific, Middle East, Africa](docs/research/03-training-hubs-asia-pacific-mideast-africa.md) | Thailand, Senegal, Japan and Okinawa, New Zealand, the Philippines, the Gulf |
| [04 · Career path and fight business](docs/research/04-mma-career-path-and-fight-business.md) | The ladder from underground to the top, Texas law, purses, contracts, fight week |
| [05 · IP and legal guardrails](docs/research/05-ip-and-legal-guardrails.md) | Title risk, trademarks, real places and people, ratings |
| [06 · Comparable games and production](docs/research/06-comparable-games-and-production.md) | What exists already, design lessons, team size, engine and hardware |

[Three alternate pitches](docs/story/alt-pitches/) explored other heroes and structures before the bible combined their best ideas.

## Before anything goes public

- **The title.** "Destiny Fighter" carries trademark risk (Bungie's DESTINY mark covers video game software, and *Fighters Destiny* came out on the N64 in 1998). Keep it as the working title. Candidates: HARDPAN, IRON PRAIRIE, UNDERCARD.
- **Names.** Real countries, states, regions and cities can be used without permission. Every town, gym, promotion, company and person in the story is invented. Have an IP attorney clear the final title and name list before release.
- **Rating.** Written for ESRB M / PEGI 18. Betting uses earned in-game cash only, and performance-enhancing drugs are a net-negative story temptation, never a stat boost.
