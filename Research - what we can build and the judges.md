# Research: what we can build, and the judges

Written 27 Nov 2026 (night before the build) from a 16-agent research run: six researchers, three skeptics who checked their claims, and fact-checkers on the judges. Nothing was wired or run on the board. The full raw results are in `Materials/Research raw results (27 Nov).json`.

## Bottom line

- **The board should be a simple sensor and actuator.** It prints one line of readings over the USB cable and obeys short commands. All the AI runs on the laptop. Every hardware winner we looked at worked this way, and it means venue Wi-Fi can't kill the demo.
- **We have about 10 hours of board time, not 17.** Saturday is 8:30am to about 10pm minus meals and planning. Sunday morning goes to the video, Devpost and rehearsal. That buys: getting the board working, 2–3 simple sensors, 1–2 things that move, **one** risky showpiece capped at 2–3 hours, integration and rehearsal.
- **What wins is one physical cause and effect a judge can trigger in 10 seconds,** a named user, one honest number, and AI that decides something a simple threshold can't.
- **The strongest problem area is heat that official sensors can't see** (inside flats, at small worksites, at block level). 2026 gives it unusually strong hooks; see "Singapore hooks" below.

## The biggest technical risk: our Arduino software is 8 days old

The ESP32 board package installed on the laptop (core 4.0.0) came out on 19 Nov 2026. Most tutorials, several popular libraries and the coding agents' own knowledge are older than that.

- **Servo:** the usual ESP32Servo library can't compile on this setup. Use the board package's own PWM calls instead: `ledcAttach(pin, 50, 14)` then `ledcWrite(pin, duty)`, with duty 819 (1.0 ms) to 1638 (2.0 ms).
- **Infrared remote library (IRremoteESP8266 2.9.0):** only documents support for the previous version. It looks compatible from reading the source, but it's untested. Compile its stock example first thing, or tonight.
- **Agents must be told.** Put this in the firmware folder's CLAUDE.md and AGENTS.md: "core 4.0.0; read the examples under `Arduino15/packages/esp32/hardware/esp32/4.0.0/libraries` first; compile with arduino-cli after every change".
- **Rolling back to version 3.3.x** is the escape hatch. It's about a 1.3 GB download: 20 minutes at home, 45–90 minutes on a hotspot at the venue. Decide by 10am Saturday at the latest.

## Parts: what to rely on, what's worth the risk, what to drop

**Safe bets (30–90 minutes each once the board is working)**
- DHT11 temperature and humidity. A fresh value every 2 seconds, accurate to about ±2 °C and ±5% humidity. Show it as a band, not a precise number.
- DS18B20 temperature probe: the most accurate sensor in the kit, and safe to get wet. Its data wire must go on GPIO15–18.
- Light sensor (photoresistor) and the two thermistors, on GPIO4–10.
- Reed switch with a real magnet (a door or window opening), push button, touch pads made from foil on GPIO1–14.
- Micro servo moving a flap or pointer; relay clicking a low-voltage load such as a USB fan (never mains); the on-board coloured LED; buzzer.
- Infrared receiver: capturing a remote's signal is the reliable half of remote control.
- Water probe: two bare jumper wires in a cup read wet or dry. Several at different heights give a stepped level gauge with no extra parts.

**Worth the risk (each needs a fallback agreed beforehand)**

| Showpiece | Time | Fallback |
|---|---|---|
| AI agent that reads the sensors, decides, moves the servo or relay itself and says why | 4–6 h | A rule moves the actuator; the AI only writes the explanation |
| Controlling a real appliance by replaying its infrared remote | 3–4 h if the library compiles | A servo "finger" pressing the remote's button, or the relay switching a USB fan |
| The system refuses to guess: it flags a faulty or contradictory sensor instead of raising an alert | 1.5–2.5 h | A simple stuck-value check |
| Spoken alerts in the user's language (ElevenLabs), generated in advance and played offline | 1 h | A text alert on screen |
| Acting before a limit is reached: forecast, then pre-empt, shown on a sped-up replay of a real day | 4–6 h | NEA's own 2-hour forecast |
| A physical stage: a cutaway room in cardboard with one servo flap | 2–3 h | A flat labelled board |

**Drop**
- Sound modules for anything except a clap or knock. They aren't microphones. Use the laptop or phone mic for any sound AI.
- Heartbeat sensor, flame sensor outdoors, measuring current with the Hall sensor: none of these work.
- A tipping-bucket rain gauge, a wind-speed rotor, custom 3D-printed parts: 4–10 hours each, mostly waiting and fiddling.
- Running AI on the chip itself (Edge Impulse), Wi-Fi presence sensing, Espressif's RainMaker cloud on the critical path: each can eat half a day and fail.
- Wi-Fi from the board during the judged demo. Keep the board on USB and let the laptop use the phone hotspot.
- Claiming a real heat-stress (WBGT) reading. The advisory bands are 2 °C apart, about the size of our sensor error. Show a relative, local index beside the official station instead.
- The two mercury tilt modules: leave them in the box.

**Electrical rules for the weekend**
- Every sensor module is powered from the **3V3** pin. Only the relay's "+", the servo's red wire and the laser go to **5V**.
- Put a 220 ohm resistor in series with every bare LED and the buzzer.
- Analog sensors on GPIO4–10. Avoid GPIO0, 3, 19, 20, 35–37, 43–46 and the LED pin (38 or 48).
- Unplug USB before changing wires. Add one module at a time and prove it alone before the next.
- Bare infrared LED: range is about 1 metre. Check it fires by looking at it through a phone camera (it shows as a purple glow).
- Only one program can use the board's COM port. On this laptop COM3 and COM7 are Bluetooth, not the board.

## AI and data on the laptop

- **Getting an AI key:** ChatGPT Plus includes no API credit. Claude Max reportedly includes US$100 a month of API credit, but it has to be claimed at claude.ai → Settings → Billing by linking a Console organisation. That link can't be changed later, so it's Ethan's call. The cheapest Claude model (Haiku) costs cents for the whole weekend. Fallback: a few dollars of pay-as-you-go credit.
- **Free tiers are thin:** Google's Gemini Flash is reportedly about 20 requests a day. Don't design around a free quota.
- **Heat models as tools:** the Python library `pythermalcomfort` turns temperature and humidity into numbers a judge cares about, such as the predicted body temperature of a 60–100 year old over the next few hours, or whether a fan still helps. They're published research models with stated limits, not medical advice.
- **Forecasting without training:** a small pretrained model (Chronos-Bolt) runs on a laptop and predicts a sensor reading with an uncertainty band. PyTorch isn't installed, and it's a big download.
- **Voice:** ElevenLabs can speak Mandarin, Malay, Tamil, Hindi and Bengali. Generate the lines in advance so they play with no internet. A live two-way voice agent is fragile in a noisy hall.
- **Singapore-built models** (SEA-LION, MERaLiON) are a talking point for government judges. SEA-LION's trial key allows about 10 requests a minute, so use it for wording only.
- **Dashboard:** a page served from the laptop itself is the safest. Lovable is optional, for a public phone page.

## Singapore hooks (with numbers)

- **2026 is Singapore's Year of Climate Adaptation.** A Heat Resilience Policy Office was set up in March 2026.
- **SUTD's own study (Jan 2026, 416 HDB flats):** about half of flats were hotter inside than outside. 81% of households have a wall air-conditioner, but only 14% of 1–2 room rental flats do. Official heat readings come from about 30 outdoor stations.
- **A S$5 million Climate Adaptation Package** (SG Eco Fund, until April 2028) pays up to 90% of a community project's cost. Its own example is "community volunteer networks and systems to help residents monitor and reduce heat stress". This is close to the organisers' "community climate preparedness" example.
- **Outdoor work:** MOM's heat measures become mandatory on 1 Dec 2026, two days after judging. Only large sites must have their own heat meter; small contractors rely on a distant station.
- **Energy:** households use about 15% of national electricity. Air-conditioning is roughly a quarter to a third of a home's use, mostly at night. The government's "Go 25" message: each degree warmer saves about 10% of cooling energy, and fans come first.
- **HTX's own heat work:** it studies heat strain on police officers with wearables, and is moving "from blanket warnings to personalised alerts".
- **Prior products to stand apart from:** Sensibo (a rule-based air-con controller, sold here), Ambi Climate (an AI air-con controller that shut down in 2024 and left dead devices), the SP app (half-hourly whole-home use, no per-appliance detail), myENV (outdoor stations only).

## Free live data (no key needed)

NEA data through data.gov.sg worked without a key when tested tonight, up to 6 calls per 10 seconds: air temperature, humidity, rainfall, wind, heat stress (WBGT) at 30 stations, PSI, PM2.5, UV, and 2-hour, 24-hour and 4-day forecasts. Base address: `https://api-open.data.gov.sg/v2/real-time/api/`. Adding a `date` gives history, so a real hot day or the October 2026 haze peak can be replayed at speed through the demo.

## What wins, and what judges have seen too often

**Patterns in winners (2023–2026, about 30 projects)**
1. One physical cause and effect the judge triggers in under 10 seconds.
2. A cheap sensor standing in for something nobody normally measures.
3. AI does a job a threshold can't, and then something moves.
4. Honesty about uncertainty. One overall winner showed its error range and let the device say "I can't tell".
5. A named local user, with evidence the team spoke to them.
6. One hard comparison number, such as cost per unit against the existing option.
7. The board kept simple, with a replay or USB fallback so the demo can't die.
8. One strong idea with character beats a pile of features.

**Overdone:** recycling classifiers and smart bins; gamified energy-saving apps; generic energy dashboards with AI tips; plant watering; fridge and food-expiry trackers; water-quality testers; a temperature and humidity chart with a chatbot attached (the default output of this exact kit, so expect other Green teams to build it); carbon-footprint chatbots; pill dispensers.

## The judges

No judge list is published. All five names came from the recording of the briefing, so check spellings on name cards. Judges are assigned by theme in the first round, so we may meet only some of them. A judge from Espressif (the sponsor) is also possible. Don't bring up anything personal with them; use this only to decide what to emphasise.

| As heard | Most likely | What we know |
|---|---|---|
| R.K. Suryavarshan (HTX) | **RK Suriya Varshan**. Name match very likely; current role not confirmed. | SUTD product-design graduate (2025) on an HTX scholarship. Robotics background. HTX wrote that he is "passionate about sustainability" and he was in SUTD's environmental club. Early in his career, so expect builder-level questions. |
| Daryl Snow (OGP) | **Darryl Snow**, Lead Product Manager at Open Government Products. Confirmed. | Works on the government's careers platform. Has co-run a beach clean-up volunteer group since 2021. Known for ruthless prioritising and disliking vanity metrics. Took an AI agents course in 2026. |
| Justin O (OGP) | **Justyn Oh**, software engineer at OGP. Plausible; not confirmed he's still there. | Built parts of FormSG. Previously taught university physics, so he can sanity-check what a sensor really measures. |
| Prof Bradley Campbell | **Bradley Camburn**, SUTD Engineering Product Development. Very likely. | Researches prototyping: "every prototype test should answer a specific question". His November 2026 paper says AI should expand options while the human stays the navigator. Builds AI systems himself, so expect questions on where the model runs, its cost and accuracy. |
| Ariba Franklin | **Franklin Anariba**, SUTD Senior Lecturer. Very likely. | A chemist with environmental materials research (water treatment, CO2 capture) who now works on design education and scoring rubrics. A pitch contest in his programme scored "realistic use of AI, including its limits" and a clear message inside the time limit. |

**What they reward, taken together**
- **A named user and a narrow, real problem.** OGP judges projects on Opportunity, Velocity and Traction. HTX's hackathon winners were simple devices for a specific officer or service.
- **Something simple that works and can be handled.** A student HTX winner: "A solution is useless if no one can use it."
- **One number that proves the outcome,** plus a rough cost per unit. Not counts of sensors or features.
- **Honest limits.** Say what's estimated and how accurate the sensors are before they ask.
- **Human-led AI use.** Say what the team decided and where AI helped. Having Claude build and Codex review (or the reverse) is the cross-checking practice Camburn's group praises.
- **Who runs it after the pilot.** A realistic next step, such as an SG Eco Fund application or a Residents' Network trial, beats "scale nationwide".

## Directions the research points to

1. **Indoor heat guardian for seniors and rental flats.** A node in the flat shown beside the nearest official station; a published model predicts the resident's heat strain; an AI agent picks the cheapest action (fan before air-con, open the window, send a volunteer), does it, and speaks in the resident's language. Fits every judge and the S$5 million package.
2. **Fan-first cooling agent for bedrooms.** Learns the air-con remote, nudges the set-point up and brings in a fan when the room is cool enough, and reports dollars saved. Strongest energy story; depends on the infrared test and on bringing an infrared appliance.
3. **Heat marshal for small worksites or school fields.** The same node, with a work-and-rest plan for the next hour. Timely because of the 1 Dec rules.
4. **Wildcard: a "data hall in a box".** AI's own energy footprint: an agent raises the cooling set-point step by step while watching for hot spots. Nobody else will pitch it, but the user is an operator, not a community.
5. **Flood last-metre model.** Poured water, wire probes, a servo flood gate. Very readable demo; PUB already covers sensing heavily, so originality is lower.

Directions 1 and 2 combine well: "fan first" is how the heat guardian saves energy.

## Tonight (tool checks only, no project work)

- Plug the board into its UART port and check that a new COM port appears.
- Read the code on the board's metal square (N8, N8R2 or N16R8).
- Decide whether to claim the Claude API credit.
- With Ethan's OK: install `pyserial`, and install the infrared library and compile its stock example. If it fails, roll back the board package on home Wi-Fi.
- Pack props for the chosen idea: a real magnet, a small speaker, any infrared-controlled gadget and its remote, a USB fan, tape, a craft knife, a second micro-USB cable.

## Saturday order (from the skeptics)

1. **By 9:45:** first upload of a stock blink example. Proves cable, driver, settings.
2. **By 10:00:** compile-only test of every outside library the idea needs. Stay or roll back.
3. **By 10:30:** one sensor printing a line a second, read by a Python script. The second builder builds the laptop app against a fake feed from the first hour.
4. **By 11:45:** round trip. Python sends a command, the servo moves, and the board doesn't restart.
5. **Around lunch:** one real AI call from Python with the actual key. Save the answer as the cached fallback.
6. **1:00–2:30pm:** the one risky showpiece, time-boxed, with its fallback agreed.
7. **By 4–5pm:** an ugly end-to-end run, and record a backup video straight away.
8. **After dinner:** two full 7-minute run-throughs, one with the hotspot off. **Freeze at 9pm.**
9. **Sunday:** fix and re-record 8:30–9:30, Devpost 9:30–11:00, submit by 11:30. Tape everything to one rigid base before carrying it to the booth.

## Ask the organisers (`/ask` in the Telegram bot)

- Do the top 3 per theme go to the finals (briefing) or only the top 1 (the written rules)?
- Are liquids, a small lamp and a low-power laser allowed at the booth? Is there a power socket?
- Does the FabLab have small magnets, an NPN transistor and tools to strip a USB lead? How does the laser cutter queue work?
- Are spare boards available if one fails?
- Can we keep working off-site after the hacking space closes on Saturday?
