# Idea shortlist

Written Sat 28 Nov 2026, about 10:40am, from a 13-agent brainstorm: 12 concepts from four angles, merged into 4 finalists, each checked by a feasibility skeptic and a simulated judging panel. Full detail for every concept, including the dropped ones, is in `Materials/Idea brainstorm raw results (28 Nov).json`.

**Status: Ethan has not chosen yet.** The brainstorm assumed props from home and one certain board. In fact there are 4 boards and nothing can come from home until Sunday morning, so the ranking below is adjusted for that.

## Update, about 11am: Ethan's extra ideas

Ethan worried Jacket Index would be a boring presentation and brought nine more ideas, all "buildings that physically move". Checked against what's actually in the four hackpacks (4 boards, about 4 small servos, 4 light sensors, no fans, pump, motors, mirrors or weight sensor):

| Idea | Verdict | Why |
|---|---|---|
| **Chameleon** (window fins that react to the sun) | **Best of the new ones** | Servos and light sensors are in the kit. A judge moving a phone torch and watching fins move is a strong, instant demo. Limits: 4 fins, not 9–16; a torch gives light but no heat, so measure light let in, not temperature; alone it's a light-follower with no real AI. |
| **Homeostasis** (Jacket Index + Chameleon + CoolFlow) | **Right vision, too big** | Cut to two systems: Chameleon's fins plus Jacket Index's camera. |
| CoolFlow (air-con follows people) | Not today | No fans in the kit, so there's no airflow to steer. |
| ShadeSwarm (moving canopies) | Weaker Chameleon | Same parts, harder tracking, weaker real-world case. |
| SunWeaver (mirrors routing daylight) | No | Needs 2 servos per mirror, precise aiming and mirrors we don't have. |
| FloodMind (self-routing drains) | No | Needs a pump and watertight channels; flood ideas scored lowest on originality. |
| ReSort (recycling conveyor) | No | No conveyor motor, and it's the most overdone idea in the research. |
| FoodPrint (food-waste scanner) | No | No weight sensor, nothing moves, and a similar idea already won here in 2023. |

**Front-runner now: "Chameleon with eyes".** A model building whose window fins move by themselves. Each window has a light sensor behind it and a fin on a servo that holds the light inside at a comfortable level. The laptop webcam (Jacket Index's part) tells it which rooms have people and whether they're in jackets: empty rooms shut fully to block heat, occupied rooms get daylight without glare, and jackets nudge the air-con set-point up. Build order: fins reacting to a torch first (a complete demo by early afternoon), then the camera. **Not yet confirmed by Ethan.**

## Ranking (from the morning brainstorm)

| # | Idea | Panel score | Chance of a working demo | Props available today? |
|---|---|---|---|---|
| 1 | **Jacket Index** | 11/15 (Innovation 4, Scalability 3, Presentation 4) | about 85% for the fallback version, about 50% for the camera version | Yes: a jacket and the laptop webcam |
| 2 | **Knock First** | 11/15 (Innovation 3, Scalability 4, Presentation 4) | about 65% after cuts | Mostly: needs cardboard; replace the magnet with a button or the light-gate module |
| 3 | **Doorstep** | 10/15 (3, 3, 4) | about 75% after cuts, if liquids are allowed | Needs a clear container, water and a towel |
| 4 | **Kipas First** | 10/15 (3, 3, 4) | about 50% | **No:** needs a remote, a USB fan and a cable to cut |

The panel predicted 2nd to 4th of 12 for both Jacket Index and Knock First, with Jacket Index having "a real chance of 1st" because nobody else will build it.

## 1. Jacket Index (recommended)

**One line:** it turns the air-con up when it sees people putting on jackets.

- **Problem:** Singapore buildings are cooled until people dress for winter. The thermostat measures the air, not the people. The government's "Go 25" rule of thumb is that each degree warmer saves about 10% of cooling energy.
- **User:** the facilities manager of a lecture theatre or office, starting with SUTD's own halls.
- **Demo:** the judge puts on a hoodie. Within about 15 seconds the screen shows "1 of 1 people in a jacket", the needle on a cardboard thermostat swings up one degree, and a voice says why. Then the judge pinches a small probe to check whether their hands are cold.
- **What the AI does:** a vision model looks at the webcam and counts people and jackets, which no sensor in the kit can do. A short rule table decides (two signals must agree). AI writes the explanation. A person approves each step.
- **Why it could win:** the organisers said "think about what to measure", and every other team will measure the room. The headline number is counted in the judges' own hall: "At 2pm, N of the M people here were wearing a jacket."
- **Board side (light):** DHT11 for the room, DS18B20 as the pinch probe, a servo needle, a reset button. Both sensor libraries already compile.
- **Laptop side (the hard part):** a page showing the webcam, the vision call, the rule table, pre-recorded voice lines.

**Go or no-go checks, before committing**
1. Count jackets and hoodies against people in the hacking room. If fewer than about 1 in 4 are layered up, the headline number is weak: pick Knock First instead.
2. Get an AI that accepts a photo, and test it on six phone photos (hoodie, T-shirt, long sleeves, someone walking behind). Options: claim the Claude Max API credit, pay a few dollars for an API key, or try a free model that runs in the browser with no key (untested).
3. Open the webcam where a judge would stand and look at what's behind them.

**Cuts the skeptic insists on**
- The pinch probe, needle, screen and one voice line must work end to end **by 1pm**, before any camera work starts. Camera work stops at **3:30pm**.
- Only count the one or two people standing on a taped mark, with the picture cropped to the middle. No whole-room counting.
- A rule table of about six cases decides. No live "AI agent" for the decision.
- Never announce a fingertip temperature. The probe is still warming at 15 seconds, so compare the judge's reading with the team's own warm-hand and cold-hand readings.
- No running tally of energy saved. One fixed line: "plus 1 degree is about 10% of cooling energy (rule of thumb, not measured)".
- Don't quote "about 22 °C". The room sensor is only good to about 2 °C.

**Hardest questions to prepare for**
- "Why not a QR code that says 'too cold'?" Most cold people don't complain; they put on a jacket. The jacket is the vote they already cast.
- "How often is the camera wrong?" Show the test on about 30 photos, including the wrong ones.
- "Is this surveillance?" Only two numbers are kept (people, jackets). No images are stored. Say plainly that the prototype sends frames to a cloud model.
- "Did you measure any energy saved?" No. The 10% is the government's rule of thumb.
- "What does the board do?" It reads the room and the fingertip and moves the needle. It's deliberately simple.

## 2. Knock First (the safer story)

**One line:** it tells a block volunteer which door to knock on first, which isn't always the hottest flat, and it says "I can't tell" when its own sensor is being fooled.

- **Problem:** SUTD's own study found 48.8% of 416 HDB flats were hotter inside than outside. Only 14.3% of 1–2 room rental flats have a wall air-conditioner. A S$5 million government package funds exactly this kind of community heat monitoring.
- **Demo:** a cardboard corridor with five flat doors and a servo arrow. The judge shuts the little window on a flat where the card says "84, lives alone". The arrow swings to her door, the light turns red and a voice gives a check-in. Then the judge pinches the probe to fake a heat spike, and the device says it can't tell and sends nobody.
- **Strongest on:** who uses it, who pays, and fit with the judges from government.
- **Weakest on:** "what does the AI do?" A formula ranks the doors. Give the AI one visible job, such as reading a handwritten note on a resident's card.
- **Other weak points:**
  - The hall is about 22–24 °C, so no flat is really hot.
  - The laptop side is overloaded unless cut.
  - The torch trick won't work; only pinching the probe does.
- **Today's props:** no magnet, so use a push button or the light-gate module for the window. The hackpack boxes can be the flats.
- **With 4 boards:** a second live flat, so the judge can shut either window.

## 3. Doorstep and 4. Kipas First (not recommended today)

- **Doorstep:** a doorstep flood alarm with wire probes and a servo gate that ignores a splash and closes for a real flood. Very watchable, but the judges' research rates flood sensors lowest for originality, and it depends on liquids being allowed at the booth.
- **Kipas First:** an air-con remote that offers "fan plus a higher setting" instead of colder. Its props aren't in the building today.

## Ideas worth adding to whichever is chosen

- A physical button that logs the human's decision with a time, to show a person stays in charge.
- Say where the AI runs and what one call costs.
- On Saturday evening, walk the working device round the hall and log 20–30 real people trying it. That count is real data.
- Open the pitch with the one question the prototype answers.
