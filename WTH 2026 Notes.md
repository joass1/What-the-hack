# What The Hack 2026: Notes

Last updated: 28 Nov 2026, 1:10pm

**Front-runner project (28 Nov, not final): "Chameleon with eyes".** Its plan is in `Build plan.md`. This folder is now the team's git repo (`github.com/joass1/What-the-hack`, public).

**Read `Research - what we can build and the judges.md` before picking or planning the idea.** It covers what the board and kit can really do, the time budget, the judges, Singapore problem data, and the Saturday test order.

## Status

- **Team:** CTFudders (4 members)
  - Ethan Tay Ying Hao: building
  - Joash Lau Rong Wei: building
  - Lim Zhen Xun and Liew Kee Wei: registered so the team meets the 4-person minimum. They check in and attend judging but don't build.
- **Fri 27 Nov check-in: Joash can't come.** He messaged the organisers and they said it's fine. Ethan, Zhen Xun and Kee Wei attend. That's exactly the minimum of 3, so if either of the other two drops out, the team falls below 3. Ethan is the only builder at the briefing and passes everything on to Joash.
- **Registration: confirmed for all 4.** All four names are on the organisers' final team and theme list (checked 27 Nov). Being on that list is what counts as registered. The team wasn't merged with anyone.
- **Theme: Green Intelligence** (our 1st choice). 12 teams are in Green, including us.
- **Workshops (21 Nov):** none of us went because of finals. The workshop materials are listed under Links.
- **Fab lab:** said Yes
- **Telegram bot:** @Wth2026_bot. Announcements come through it, so all 4 should join. Every complete team, including ones already registered through the form, must also register in the bot with `/team` by **24 Nov**. One member registering is enough. Questions go through `/ask`, and a person from the organising team replies in the chat.

## Key dates

Times are from the **opening briefing on 27 Nov**. They replace the earlier email's times: submission moved from 1pm to **noon**, and judging from 2:30pm to **1:30pm**.

| Date | What | Who must be there |
|---|---|---|
| Fri 27 Nov | Check-in and opening briefing (done). Nothing else tonight; it ended at 8pm. One person per team collects the hackpack. | Done |
| Sat 28 Nov | **Hacking opens 8:30am.** Lunch 12–1pm, dinner 6–7pm. Closing time wasn't stated (the email said 10pm). | – |
| Sun 29 Nov | Spaces open 8:30am. **12:00 noon sharp: submission deadline** (the transcript says "DevForce", almost certainly Devpost; get the link from Telegram). FabLab closes at noon. Lunch 12–1pm. **1:00–1:30pm: set up the booth at the Campus Centre.** **1:30–5pm: first round of judging.** 5–7pm: finals and closing in the auditorium. 7–9pm: buffet and networking. **Wear the event T-shirt and lanyard.** Table numbers come from the team's assigned contact. | **At least 3 of 4, from 1pm to about 7pm** |

**Bring every day:** laptop and charger, the micro-USB data cable (the hackpack also includes a USB cable), and a water bottle.

**Getting around SUTD:**
- **Organisers and food collection:** outside the Level 3 lift lobby between Building 1 and Building 2.
- **Makerspace / FabLab:** Building 5, Level 2. From the lecture theatre, follow the arrows to Building 5, take the lift to Level 2, then follow the signs.
- **Emergency contact point:** Building 2 basement, 2B-30. The fire assembly area is the sports field by the Sports and Recreation Centre. Each room has a first-aid kit and a volunteer.
- **Updates:** through the Telegram channel and bot.

The venue is SUTD, 8 Somapah Road. **Zhen Xun and Kee Wei must be there by 1pm on Sunday** (not 2:30 as first planned), and stay until about 7pm if we make the finals. If only one comes and someone falls sick, the team drops to 2 and is disqualified.

**Build time is about 17 hours:** Sat from 8:30am to closing (probably 10pm), plus Sun 8:30am–noon. Hacking starts Saturday at 8:30am, so treat that as the official start. Brainstorming tonight is fine; code isn't. Whether we can work off-site overnight on Saturday wasn't answered. Ask with `/ask` in the bot.

## Hardware provided

From the organisers' list:
- **Boards and electronics:** ESP32-S3-DevKit-C, breadboards, resistors, LEDs and RGB LEDs, servo motors, rotary encoders, and jumper wires (M-M, M-F, F-F)
- **Fab materials:** 3D printing filament (PLA), acrylic, plywood
- **37-in-1 sensor kit** ([Cytron list](https://sg.cytron.io/p-37-in-1-sensors-kit-for-arduino)): temperature and humidity, three temperature sensors (DS18B20 and two thermistors), light (photoresistor, LDR), two microphones (sound), flame, IR obstacle and line tracking, IR emitter and receiver, reed switches (door or window open), hall/magnet sensors, touch, tap, shock, tilt, heartbeat, joystick, button, relay, buzzers, laser emitter, light-blocking

**Not in the kit:** a camera, gas or air-quality sensor, power/current meter, motion (PIR) sensor, ultrasonic distance sensor or soil moisture sensor. Any computer vision has to use a laptop or phone camera. Anything else has to be hardware we already own.

**What we actually have (28 Nov):** **4 hackpacks**, one per member, so 4 boards and 4 sensor kits. The board is a genuine ESP32-S3-DevKitC-1 **v1.1**, module ESP32-S3-WROOM-1 **N16R8** (16 MB flash, 8 MB PSRAM). The on-board coloured LED is on **GPIO38**. Two micro-USB ports: UART (use this one) and USB.

**From the opening slides (PDF and extracted text are in `Materials/`):**
- **Each hackpack is listed as including a micro servo**, but ours had none, and the organisers told Ethan servos are given on request. Quote the slide when asking.
- **Saturday hours:** hacking 8:30am–10pm at the Think Tanks and FabLab. "All participants must leave the venue by 10pm."
- **Organisers:** Root Cove, Building 2 Level 3 (room 2.311A), and the Building 1 Level 3 bridge during event hours.
- **FabLab:**
  - 6 Bambu P1S printers (STL files, black or white).
  - AEON Nova 10 laser cutter, working area 980 × 680 mm, acrylic or wood, DXF or DWG files.
  - Nothing may be left in the lab overnight.
  - Electrical builds must be inspected by the Fabrication Assistants.
  - The design mentors can help prepare files.
- **Board tips from the slides:** in Arduino IDE choose "ESP32S3 Dev Module"; if an upload over USB fails, use the UART port; to use the extra memory set PSRAM to "OPI PSRAM" and flash size to 16MB.

**From the briefing (it said one per team, but each member was handed one):** each hackpack has: an ESP32-S3, a micro servo, wires, a USB cable, a breadboard and the sensor kit (called a "38-sensor kit" at the briefing). That means **one ESP32 board per team**, so ESP-NOW (which needs two boards) is out unless we borrow one. Only one laptop can program the board at a time. Volunteers can help with missing items, and the ESP32 tips are on the slides.

**FabLab rules (from the briefing):**
- **Hours:** 9am–5:30pm, and it **closes at noon on Sunday**.
- **Equipment:** 3D printers (Bambu P1), laser cutters, soldering stations, power and hand tools. Get help for the bandsaw, drill press and sander.
- **Dress code:** **long pants and closed-toe shoes**, hair tied back, safety goggles with power tools. Outside visitors (that's us) use equipment only under supervision.
- **3D printing:** bring STL files to the fabrication assistant. Black or white filament only, first come first served.
- **Laser cutting:** needs DXF or DWG files. Ask about the acrylic and wood stock.

## Tech cheat sheet (from the workshop materials)

**Laptop setup (do before kick-off):**
1. Install Arduino IDE 2.x from https://www.arduino.cc/en/software. This is the app you write code in and use to send it to the board.
2. Go to File > Preferences > "Additional boards manager URLs" and paste `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.
3. Open Boards Manager (left sidebar), search "esp32", and install **"esp32 by Espressif Systems"**. Not "Arduino ESP32 Boards". It's a big download.
4. Install the Silicon Labs **CP210x** USB driver (https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers?tab=downloads, "CP210x Universal Windows Driver"). Without it the board may not appear on your laptop.
5. Test the install: choose board **"ESP32S3 Dev Module"** and click the ✓ (Verify) on the blank sketch. It should finish without errors.
6. Optional: under Sketch > Include Library > Manage Libraries, install "DHT sensor library" (Adafruit, plus its "Adafruit Unified Sensor" dependency), "OneWire" and "DallasTemperature".

**Plugging in the board:**
- The ESP32-S3-DevKitC has two USB ports. Use the one labelled **UART**, with a micro-USB *data* cable.
- In the IDE, pick board "ESP32S3 Dev Module" and the new COM port. **Don't pick "ESP32 Dev Module"**: one slide's screenshot shows it, but it's the wrong chip.
- Serial Monitor (Ctrl+Shift+M) must be set to the same baud rate as `Serial.begin()` in the code, usually 115200.
- If an upload fails at "Connecting…": hold BOOT, tap RESET, release BOOT, then upload again.
- The built-in RGB LED is on GPIO48 (v1.0 boards) or GPIO38 (v1.1).

**Wiring sensors to the ESP32-S3:**
- Power every sensor from **3V3, not 5V**. 5V can damage the board's pins. The only exception is the relay's "+" pin, which goes to 5V.
- **Analog sensors** (light, sound level, thermistor, flame) go on **GPIO1–10** only. GPIO11–20 can't read analog values while Wi-Fi is on.
- Avoid GPIO0, 3, 45, 46 (they affect boot), 19 and 20 (USB), 43 and 44 (Serial Monitor), and 35–37 (reserved on some boards).
- Analog readings run 0–4095, not the Arduino Uno's 0–1023.
- Wire by the letters printed on each module (S/+/- or G/+/DO/AO), not by position. Clone modules differ.
- Unplug USB while changing wires.
- The online sensor guide's code is written for the Arduino Uno. Use the library examples instead (e.g. File > Examples > DHT sensor library > DHTtester).
- Sensors that fit a Green project: DHT11 (temperature and humidity), DS18B20 (the most accurate temperature sensor), LDR (light), the sound modules (rough "is anyone here" signal, not decibels), reed switch (window or door open; **needs a magnet, not in the kit**), IR receiver and emitter (can copy an aircon remote), and the relay (switches a low-voltage load; no mains wiring).

**What the workshops did and didn't cover:**
- **Electronics:** IDE setup, breadboard/LED/button basics, and **ESP-NOW** (board-to-board radio). ESP-NOW needs **two** boards. Copy code from the deck's Wokwi links, not the slide images: the slide code has typos.
- **Not covered:** getting sensor data from the ESP32 to a laptop or AI model. Simplest options: USB serial into Python, Web Serial in Chrome, or an ESP32 Wi-Fi web server.
- **CV workshop:** students used AI coding assistants to build webcam gesture apps in the browser with **MediaPipe**, which is free, needs no API key and runs locally. Lessons from it:
  - AI reads numbers on displays reliably, which suits something like reading a meter.
  - AI is weak at judging physical events.
  - Its confidence isn't a sign it's right, so show evidence on screen.
  - Always build a no-camera fallback.
- **CAD workshop:** a click-by-click Autodesk Fusion tutorial (designing a headphone hook) → export STL (in millimetres) → Bambu Studio → print. **The printer at the hackathon is a Bambu Lab P1S.** A small case takes hours to print and the printer is shared. Treat a case as optional polish.

## Rules that matter (from the official Terms & Conditions)

- **Eligibility:** students at a Singapore school or institution, aged 13+, or NSFs.
- **Team size:** 4 to 5 members. The form only considers individuals or full teams of 4–5.
- **Attendance:** at least 3 members must be present at registration and at both judging rounds, or the team is disqualified.
- **No early building:** no coding, building or analysing before the official start time. Brainstorming and learning tools beforehand is fine.
- **Allowed:** freely available data, APIs, open-source code, and any hardware or tools you already own.
- **Submission:** on Devpost, by 1pm Sun 29 Nov.
- **One theme only per team.**
- **Ownership:** you own your IP. The organisers get a licence to use it for publicity.
- **Sponsor:** co-sponsored by **Espressif**, the company behind the ESP32 boards. Expect ESP32 hardware, and using it may impress sponsor judges.
- **Length:** the T&C says "24-hour" and the website says 36 hours, but the email's schedule gives about 17 hours of open hacking space (see above).

## Judging

**From the organisers' opening slides (read 28 Nov; text saved in `Materials/Opening slides - extracted text.txt`). These are what the judges were shown, so use them over the rules document.**

**Green Intelligence problem statement:** "How might we rethink the way we consume, manage and utilise our everyday resources to minimise waste, reduce our environmental impact and create more sustainable communities for the future?"

**Criteria on the slide, 5 points each:**
- **Innovation:** How clearly is the problem defined? Does the team demonstrate a deep understanding of the problem? Did they select a meaningful and relevant problem to solve?
- **Scalability & Feasibility:** Is the solution novel or does it apply existing ideas in a clever way? Does it offer a unique approach compared to existing solutions? How creatively did the team address the problem's constraints?
- **Presentation & Pitch:** Is the solution technically sound? Does it work as intended? How complete or functional is the prototype or MVP? How well is the code or system architected (if applicable)?

So in practice the three scores are: understanding of the problem, uniqueness against existing solutions, and a working, well-built prototype. The slides don't mention AI use, deployment or storytelling, which the rules document does.

**Also confirmed by the slides:**
- Judges: RK Suriya Varshan (Engineer and Manager, HTX), Darryl Snow (Lead Product Manager, OGP), Justyn Oh (Software Engineer, OGP), Bradley Camburn and Anariba Franklin (Senior Lecturers, SUTD).
- The **top 3 teams per category** present in the finals (5 minutes plus 2 minutes Q&A).
- **Our hacking space: Think Tank 22, Building 2 Level 3.** The design mentors confirm our table number for Sunday.

The rules document's version, for reference. Three criteria, each scored 1–5, equal weight:

| Criterion | What judges look for |
|---|---|
| Innovation | Originality, **creative use of AI**, uniqueness vs existing solutions, boldness |
| Scalability & Feasibility | Real-world deployment, scalability, maintainability, practicality beyond the hackathon |
| Presentation & Pitch | Clear communication, demo quality, storytelling, value proposition |

**Process (Sun 29 Nov, from the opening briefing; replaces the email and T&C versions):**
1. **First round, 1:30–5pm, at our booth:** judges visit each booth for **up to 7 minutes per team**, including the demo and their questions. The **top 3 teams in each theme** go through, so 9 finalists in total.
2. **Finals, 5–7pm, in the auditorium:** **5-minute presentation plus 2 minutes of Q&A.** Then 1st/2nd/3rd overall ($1,000 / $600 / $300).
- **Criteria** (confirmed at the briefing): innovation, scalability & feasibility, presentation. 5 points each.
- **Judges** (heard on the recording; no list is published, so confirm spellings on name cards). Researched 27 Nov; profiles are in the research file:
  - **RK Suriya Varshan**, HTX (Home Team Science & Technology Agency). Heard as "R.K. Suryavarshan". Name match very likely.
  - **Darryl Snow**, Lead Product Manager, OGP (Open Government Products). Confirmed.
  - **Justyn Oh**, software engineer, OGP. Heard as "Justin O". Plausible.
  - **Bradley Camburn**, SUTD Engineering Product Development. Heard as "Bradley Campbell". Very likely.
  - **Franklin Anariba**, SUTD Senior Lecturer. Heard as "Ariba Franklin". Very likely.
  - First-round judges are assigned by theme, so we may meet only some of them. A sponsor judge from Espressif is possible.
- **Conflict to settle with `/ask`:** the briefing said the top 3 per theme reach the finals; the written rules say only the top 1 per theme does, and say the rules prevail.

**What this means for us:**
- We compete with the other 11 Green teams for 3 finalist places.
- **7 minutes in total at the booth.** Rehearse a 2-minute pitch and a 2–3 minute live demo, which leaves 2–3 minutes for questions.
- The finals need a separate 5-minute talk, ideally with slides. Prepare it Sunday morning or during booth setup.
- The judges come from government (HTX, OGP) and SUTD. They'll care about whether it could really be deployed in Singapore and who exactly uses it. The briefing's Green example, "community climate preparedness", fits HTX's public-safety focus.
- There's no score for technical difficulty, so two-thirds of the marks are feasibility and pitch.
- AI should be central to the idea, and a working physical demo helps at the booth.
- Booth setup is only 30 minutes (1:00–1:30pm), right after the noon deadline and lunch. Have the demo working before noon.
- The non-building members can help with the booth, slides and user testing. Judges may question anyone on the team.

## Themes

| Theme | Official description | Our take |
|---|---|---|
| **Green Intelligence** (1st choice) | Monitoring and reducing environmental impact across energy and climate systems | Sensors + ESP32 + an AI model is buildable in the time and demos well. Easy scalability story (Singapore Green Plan 2030, HDB estates). |
| **Human-centered Intelligence** (2nd) | Enhancing access to education, healthcare and essential services at scale | Most past winners came from here, so it's probably crowded with similar ideas (pill dispensers, fall detection). Harder to stand out on Innovation. |
| **Autonomous Intelligence** (3rd) | Automating systems to perform physical tasks independently | Robots are the riskiest choice with only 2 builders. A broken demo hurts Feasibility and Pitch. |

**We got Green Intelligence**, along with 11 other teams.

## Past winners (for idea research)

- **2024:**
  - [Digital Fridge](https://devpost.com/software/digital-fridge) (Software, circular economy)
  - [NUTRAIL](https://devpost.com/software/nutrail) (AI/ML, everyday automation)
  - [eloQUAINT](https://devpost.com/software/eloquaint) (Hardware, healthcare and accessibility)
  - [Project Heartland Hampers](https://devpost.com/software/lasst-project) (Hardware, reducing inequalities)
- **2023:**
  - [Foodio](https://devpost.com/software/foodio-67c350) (Software, sustainable living)
  - [EmoSense](https://devpost.com/software/emosensel) (AI/ML, accessibility)
  - [Project PulseWatch](https://devpost.com/software/project-pulsewatch-sraz5b) (Hardware, AI + IoT)
  - [GaruPay](https://devpost.com/software/garupay) (Software, fintech)
- **2022:**
  - [Car-Tell](https://devpost.com/software/car-tell) (Software, smart cities)
  - [WHack Only](https://devpost.com/software/whack-only) (Hardware, healthcare)
  - [Slay](https://devpost.com/software/go-gai-gai) (Software, games)
- **2025:** Singapore Polytechnic's Team GITPUSH was 1st runner-up with a smart medical dispenser for the elderly. The judges praised a "fully functioning prototype" with good "technical integration". The event had about 70 teams.

## Build workflow (decided 27 Nov)

Adapted from a hackathon winner's video ("Jonathan", 5/5 wins). Only the parts that fit this event are kept.

- **Pick the idea by thinking backward:** what live moment at our booth makes a judge say "that's the winner"? Then cut it down to what 2 builders can finish in about 17 hours with the kit's sensors.
- **Plan before building (after the official start only), about 45–60 min.** Use Claude's `superpowers:brainstorming` skill: it does what his "/interview" skill does, asking questions until the idea is clear and saving a plan. Split the plan into separate parts, each in its own folder:
  - `firmware/`: the ESP32 code
  - `app/`: the laptop side (reads sensor data, runs the AI, shows the dashboard)
  - the pitch and Devpost write-up
- **Two engines:**
  - **Claude Code**, in Cursor's terminal (Max 5x).
  - **Codex**, via ChatGPT Plus. The CLI (codex-cli 0.172.0) was installed 27 Nov: type `codex` in a second Cursor terminal tab.
  - Use one to build a part and the other to review it.
  - Burn the ChatGPT resets that expire 1 and 2 Dec this weekend, and save Claude's resets (1 full + 3 Fable) for the Saturday afternoon and Sunday morning crunch.
- **Running agents in parallel:** separate terminal tabs, one agent per folder. No Superset (Mac only) and no T3 Code (very early, buggy). Git worktrees are only needed if two agents edit the same folder.
- **Wispr Flow Pro** (free month): for long planning prompts. Use earphones with a mic in the noisy hall.
- **Lovable Pro (expires 4 Dec):** an option for a polished dashboard or phone page. It can read the ESP32 directly in Chrome or Edge using "Web Serial", or through Supabase. Only if the idea needs a nice UI.
- **ElevenLabs Creator (expires 4 Dec):** an option for spoken alerts played through the laptop (the ESP32 only has a buzzer), or a voiceover for the demo video. Only if voice suits the idea.
- **Design:** give the agent a screenshot of a design you like to copy. Use the `frontend-design` skill (already installed) for any web UI.
- **Sleep normally.** The venue closes 10pm Saturday, and tired hardware wiring breaks boards.
- **Pitch:**
  - About 2 minutes, then a live demo, then questions.
  - Keep a recorded backup video in case the demo fails.
  - Focus on the 3 criteria: creative use of AI, real-world scale and feasibility, a clear story.
  - Judges get up to 7 minutes per booth, so keep it tight. Clarity is scored.

## Next steps

- [x] Registered: all 4 are on the organisers' final list. Theme: Green Intelligence.

**Today, Fri 27 Nov (kick-off)**
- [ ] Confirm Zhen Xun and Kee Wei are both coming tonight. Joash is away (the organisers OK'd it), so all 3 of us are needed to reach the minimum.
- [ ] Before leaving: charge laptops. Buy and pack a micro-USB data cable (Joash can't lend his tonight) (plus a USB-C data cable as backup, in case the board differs), a water bottle, and a small magnet if we might use the reed switch.
- [x] Laptop setup on Ethan's laptop (done 27 Nov): Arduino IDE 2.3.11, esp32 by Espressif 4.0.0, and the 4 sensor libraries are installed, and a blank sketch compiled for the ESP32-S3. The CP210x USB driver v11.6.0 was installed later the same day (downloaded in the browser). Codex CLI is installed too. **Cable:** Ethan has a micro-USB to USB-A cable from home printed "28AWG/1PR + 28AWG/2C", which means it has data wires. It hasn't been tested with the board yet.
- [ ] On the way: skim the Tech cheat sheet above.
- [ ] **6pm:** report outside Albert Hong LT1, register, collect the hackpack. Dinner is provided.
- [ ] **7pm:** opening briefing. Ethan takes notes and photos of the slides and sends them to Joash afterwards. Listen for these, and ask afterwards if they aren't covered:
  - When does hacking officially start (tonight after the briefing, or Sat 9am)?
  - Can we keep working off-site overnight?
  - What's the Devpost link, and what has to be submitted?
  - How does judging work: by theme, or across everyone?
  - How do we queue for the 3D printer (a Bambu Lab P1S): do staff start prints, and is there a time limit? Is there a laser cutter for the acrylic and plywood?
  - How many ESP32 boards does each team get? (ESP-NOW needs two.)
- [x] Briefing attended (Ethan, Zhen Xun, Kee Wei). Ethan's Wispr Notetaker summary is copied into the sections above.
- [x] Research run done: `Research - what we can build and the judges.md` (raw results in `Materials/`).
- [ ] Count the ESP32 boxes. Ethan thinks each person who checked in got a hackpack, so the team may have 3 or 4 boards, not 1. Get the packs from Zhen Xun and Kee Wei: they aren't back until Sunday 1pm. The research assumed one board.
- [ ] Tonight at home: plug the board into the UART port and check that a **new** COM port appears (COM3 and COM7 on Ethan's laptop are Bluetooth). Read the code on the board's metal square (N8, N8R2 or N16R8).
- [ ] Tonight, with Ethan's OK: `pip install pyserial`; install the IRremoteESP8266 library and compile its stock example (the board package, core 4.0.0, is 8 days old and the library is untested on it).
- [ ] Tonight: decide whether to claim the Claude Max API credit (claude.ai → Settings → Billing; the Console link can't be changed later).
- [ ] Find our hacking room: check the Telegram bot and channel, or `/ask`. The Canva team list doesn't show rooms.
- [ ] Send Joash the briefing summary.
- [ ] Tell Zhen Xun and Kee Wei: **Sunday 1pm** at the Campus Centre (not 2:30), wearing the event T-shirt and lanyard, until about 7pm.
- [ ] Ask in the bot (`/ask`): can we keep working off-site overnight on Saturday? What's the Devpost link? When do the hacking spaces close on Saturday?
- [ ] If nobody has run `/team` in the bot yet, one person does it.
- [ ] Brainstorm the idea tonight: Green Intelligence, AI at the core, built from the kit's sensors, and doable in about 17 hours. Lock it in first thing Saturday.

**Sat 28 Nov:** hacking opens 8:30am. Ethan wears **long pants and closed-toe shoes** in case we use the FabLab (open 9am–5:30pm). Plan for 45–60 minutes, then build.

**Sun 29 Nov**
- [ ] Final build 8:30am–noon. **Submit by 12:00 noon sharp** (Devpost). The FabLab closes at noon too.
- [ ] 1:00–1:30pm: set up the booth at the Campus Centre. Zhen Xun and Kee Wei arrive by 1pm and stay until about 7pm. All wear the event T-shirt and lanyard.
- [ ] 1:30–5pm: booth judging, up to 7 minutes per team. If we're in the top 3 in Green: 5-minute presentation plus 2 minutes Q&A, 5–7pm.

**Ongoing**
- [ ] Plan the pitch: problem, live demo, how AI is used, scale, impact
- [ ] Give Zhen Xun and Kee Wei a role (booth, slides, user feedback)

## Links

- **Official site:** https://root.sutd.edu.sg/WhatTheHack2026
- **Registration form:** https://forms.cloud.microsoft/r/X4k1fevV56
- **Terms & Conditions:** https://sutdapac-my.sharepoint.com/:w:/g/personal/dhyeya_anand_mymail_sutd_edu_sg/IQCwYHDcM_7yRq4CmPvVwca9AQzKd9L5PksjexwZLRa_Um8?e=DFaJJg
- **Over-18 consent form:** https://sutdapac-my.sharepoint.com/:w:/g/personal/dhyeya_anand_mymail_sutd_edu_sg/IQAr6qiY-XT8Q5_pi7ZuzL_TAVOR3fY8KQHpOO2KZtZsGqo?e=a3VbOL
- **Consent form upload folder:** https://sutdapac-my.sharepoint.com/:f:/g/personal/dhyeya_anand_mymail_sutd_edu_sg/IgD0WEQXerKRQZuDOmnF8EaNAfpM0JskvCLP6EIK1a9mYIU
- **Organiser email:** sutdwth@studentgov.sutd.edu.sg
- **Final team and theme list:** https://canva.link/oyrihi0wqdgjj0h (CTFudders is on page 7, under Green Intelligence)
- **Computer Vision workshop slides:** https://talks.s-anand.net/2026-11-21-sutd-cv-workshop/
- **Electronics workshop slides, CAD workshop slides ("REDESIGN FOR 3DP.pdf") and directions to LT1 ("albert hong guide.pdf"):** PDFs in the Telegram bot, also saved in `Materials/`
- **ESP-NOW example code (Wokwi):** sender https://wokwi.com/projects/415759637690847233, receiver https://wokwi.com/projects/415759650411127809, find a board's MAC address https://wokwi.com/projects/415711191357714433
- **Free webcam AI demos from the CV workshop (MediaPipe):** https://handsymphony.vercel.app/, https://emotion-tracker-ashen.vercel.app/
- **Sensor kit guide:** https://www.instructables.com/Arduino-37-in-1-Sensors-Kit-Explained/ (written for an Arduino Uno; pin numbers and readings differ on the ESP32-S3). Per-sensor details: https://arduinomodules.info/
- **Sensor kit contents:** https://sg.cytron.io/p-37-in-1-sensors-kit-for-arduino
- **Telegram bot:** @Wth2026_bot (announcements, FAQs)
- **Organisers on Telegram:** @DhyeyaAnand, @tiszn
- **Instagram:** [@sutdwth](https://www.instagram.com/sutdwth/)

## Files in this folder

- `WTH 2026 Consent Form - Ethan Tay Ying Hao.pdf`: signed and uploaded
- `WTH 2026 Consent Form - Ethan Tay Ying Hao.docx`: unsigned working copy
- `CLAUDE.md`: instructions Claude reads automatically when started in this folder
- `HANDOFF.md`: where the last session left off, and what to do next
- `Research - what we can build and the judges.md`: the 27 Nov research summary (capabilities, time budget, judges, Singapore data, Saturday test order)
- `AGENTS.md`: the same instructions as `CLAUDE.md`, for Codex
- `Materials/`: the organisers' PDFs (Electronics workshop, CAD workshop, directions to LT1) and `Workshop materials - detailed notes.md`
