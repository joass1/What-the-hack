# Novelty scan for Ripple (What The Hack 2026, Green Intelligence)

Scope note. WebSearch snippets were the main source. Several pages (Devpost, X, some GitHub, Home Assistant forum, Hackaday) returned 403 or connection errors when fetched, so items marked (snippet) were not read first-hand. Treat "viral" as a claim unless a number is cited.

## 1. The "CPU in Figma" project

- Name: **Two Figma** (Devpost title "2 figma"). Cal Hacks 13.0 (Oct 2026). Devpost lists "Winner, [Figma] Best Use Case, Cal Hacks 13.0" (snippet).
  - Devpost: https://devpost.com/software/2-figma (403 on fetch)
  - Repo (fetched OK): https://github.com/ericchen356/figma-cpu
  - Launch post: https://x.com/ericzxchen/status/2115453785120321879 ("We built a CPU in @Figma to run Figma in Figma. CC @zoink"). Search snippet reports about 238.9K views and authors Nathan Y, Lay Chen-Alexander, Aum Pahuja (not verified by me; X not fetched).
- The trick (repo README): no code at run time. Figma components are chips, text props are ports, boolean variables are wires, each gate is a `SET_VARIABLE` prototype action with AND/OR/NOT. About 2,300 two-input gates make an 8-bit CPU (4 registers, 16 opcodes, flags). A 31,554-gate "Figma OS" editor runs on top in Present mode. Workarounds: about 700 actions per click limit, no nested conditionals, clock restructured from about 7.6 to about 95 ticks/s. A second laptop mirrors the circuit tick for tick in a Figma Make app (Chrome extension plus Supabase Realtime). Verified with two simulators and a fuzzed reference implementation.
- Why it went viral: it abuses a tool far outside its purpose (a design tool as a computer), the host company's CEO was tagged, and the demo is instantly legible. Caveat: it is not the first Turing-complete Figma file. FIGMA-OS (2023, 8-bit, 10 Hz, 512 bits RAM) preceded it: https://www.figma.com/community/file/1255013656417946962/figma-os-turing-complete-computer-in-figma and https://twitter.com/willdepue/status/1673386249854541830. The new claim is "runs a Figma editor on gates inside Figma".

## 1b. Other audacious projects (2025-2026)

H = hackathon, M = maker / open source.

1. **Human Operator** (H, MIT HARD MODE, Mar 2026, Learn Track winner). Camera + voice into a Claude vision pipeline; Arduino relay stack fires electrical muscle stimulation that moves the user's hand. Covered by India Today, Euronews, Founded. https://letsdatascience.com/news/mit-hackathon-team-builds-wearable-ai-that-moves-limbs-eac3840b ; https://euronews.com/next/2026/05/23/what-if-ai-could-move-your-hand-students-build-a-wearable-device-using-ai-and-electric-pul
2. **Dreaming Objects** (H, HARD MODE 2026, $50K grand prize). Concept: AI living in everyday objects, not screens. Build details not found. https://uwaterloo.ca/engineering/news/engineering-student-takes-top-prize-mits-hardware-ai
3. **Maestro** (H, TreeHacks 2026, 2nd in music track). Webcam hand tracking plus physical markers turn a broom into an instrument. https://www.edtechinnovationhub.com/news/stanford-team-wins-treehacks-with-ai-system-that-turns-a-broom-into-a-playable-instrument
4. **Shepherd** (H, TreeHacks 2026 grand prize). Motorized smart cane steering the user around obstacles with vision. https://stanforddaily.com/2026/02/15/12th-annual-treehacks/
5. **Hack the North ESP32 badges** (H, 2026). Custom ESP32 PCB badges running a networked Among Us across badges. https://circuitdigest.com/news/these-esp32-powered-pcb-badges-run-among-us-and-let-hackathon-participants-build-their-own-games
6. **Gestura** (H, Hack the North 2026, Best Beginner Hackers, self-reported on LinkedIn). Two IMUs and touch sensors on a custom ESP32 posing as a Bluetooth keyboard and mouse. https://ca.linkedin.com/in/tahmeedt
7. **KiDoom** (M, Nov 2025, Show HN about 362 points). DOOM rendered as PCB traces and footprints inside KiCad via a Python plugin socket; companion ScopeDOOM on an oscilloscope. https://hn.svelte.dev/item/46051449 ; https://www.theregister.com/2025/11/26/doom_kicad/ ; https://hackaday.com/2025/11/26/kidoom-brings-classic-shooter-to-kicad
8. **Doom in OpenSCAD** (M, Jan 2026). https://www.theregister.com/2026/01/26/openscad_doom/
9. **Doom on a custom RISC-V CPU** (M, MIT team led by Armaan Gomes). They designed the CPU, then ran Doom on it. https://www.hackster.io/news/armaan-gomes-and-friends-deliver-playable-doom-on-a-whole-new-platform-a-custom-risc-v-cpu-811757ad0c1f.amp
10. **Doom on the OPS-SAT satellite** (M, Oct 2025). https://www.theregister.com/2025/10/28/doom_running_in_space
11. **Nobody Home** (M, element14 Halloween 2025). M5Stack AtomS3R (ESP32-S3) computes Wi-Fi CSI and a doll servo moves only when nobody is in the room. A physical artefact for Wi-Fi sensing; worth borrowing the idea. https://community.element14.com/challenges-projects/halloween/a/projects/c/project/PR186/nobody-home-the-cursed-doll-that-only-moves-when-you-leave-the-room
12. **ESP32-S3 Wi-Fi radar cyberdeck** (M, RSSI not CSI, about $50). Radar-style display from Wi-Fi telemetry. https://www.hackster.io/news/seeing-through-walls-with-wi-fi-c9181252ba1e

Gap: I could not find verified viral hardware winners from HackMIT 2025, Hack the North 2025, PennApps 2025 or Cal Hacks 12 (no winner lists surfaced). Do not cite those.

### Common pattern
- **Wrong medium**: the project does something the host medium was never meant to do (Figma, KiCad, OpenSCAD). Reaction: "that should not work".
- **One-sentence demo**: understood in 5 seconds.
- **Hidden machinery made visible** (gates lighting up, traces as walls), plus verification theatre (a second view proving it is real).
- **Physical or bodily consequence** (Human Operator moves your hand, Nobody Home doll).
- Counter-pattern: "dashboard plus model" projects (most CSI demos) do not feel audacious.

## 2. Prior art: Wi-Fi CSI / Wi-Fi sensing

Verdict: **crowded in open source, moderately common at hackathons, and rarely the visible star of the demo.** "ESP32 CSI presence/motion" alone will not read as novel. Most entries are a laptop plot or an OLED saying PRESENCE.

Open source / products:
- ESPectre (motion detection, ESPHome/Home Assistant, ESP32-S3/C3/C6, no ML). https://github.com/sunbox/espectre ; https://community.home-assistant.io/t/espectre-wi-fi-motion-detection-for-home-assistant/961251 ; Show HN https://hn.svelte.dev/item/45953977 ; Hackaday https://hackaday.com/2026/01/28/make-your-own-esp32-based-person-sensor-no-special-hardware-needed ; Adafruit https://learn.adafruit.com/espectre-human-detector-for-feather/overview
- RuView (formerly wifi-densepose): presence, breathing, heart rate, pose, mesh up to 6 nodes, ESP32-S3 firmware, camera-supervised pose with webcam used only in a short training session. Beta; a CNX commenter alleged AI-generated code and a mirror README states camera-free pose PCK@20 of 2.5%. https://github.com/ruvnet/RuView ; https://www.cnx-software.com/2026/03/26/ruview-project-leverages-esp32-nodes-for-presence-detection-pose-estimation-and-breathing-heart-rate-monitoring/ ; https://huggingface.co/ruv/ruview ; https://github.com/ruvnet/RuView/issues/34
- Espressif esp-csi (official; lists intruder detection, human activity, "multipath imaging"). https://documentation.espressif.com/esp-csi/master/README.md
- Better Stack YouTube build using RuView: 3x ESP32-S3 plus webcam teacher, 79.5% over 8 movements, 96% occupancy, waving 13%. https://circuitdigest.com/news/this-diy-esp32-s3-wi-fi-sensing-system-detects-people-and-tracks-movements-without-a-camera-at-80-accuracy
- WiFi Sense (ESP32-S3 + Pi 4, breathing through walls) https://www.electronicsforu.com/news/open-source-wifi-project-detects-breathing-through-walls ; Hackaday "lifesigns with ESP32 and Raspberry Pi" https://hackaday.com/2026/08/15/scanning-for-lifesigns-with-esp32-and-raspberry-pi-now-open-source/ ; WiFi Ghost (sleeping adult 14-17 BPM through drywall, self-reported) https://github.com/heyfinal/wifi-ghost ; wisense https://pypi.org/project/wisense/
- Energy angle already exists: RoomSense (vacancy/presence, patent pending) https://github.com/siyan38/RoomSense-public ; RuView smart-building modules (HVAC/lighting) https://gitcode.com/GitHub_Trending/wi/RuView/blob/1d4af7c7578c9fd80373caed0b08b24574dacb9b/docs/edge-modules/building.md ; MDPI paper on ESP32-S3 CSI driving LED control with estimated savings https://www.mdpi.com/2624-831X/7/1/25/html ; preprint estimating temperature, humidity and occupancy from CSI https://sciety.org/articles/activity/10.21203/rs.3.rs-8690669/v1 ; room-level occupancy preprint https://www.preprints.org/manuscript/202601.2295

Hackathon / student entries (Devpost pages 403 on fetch; details from search snippets):
- bouy (Devpost): 4 ESP32 boards, LSTM + Transformer, fall detection, threshold tuning pain. https://devpost.com/software/bouy
- WallSense (Devpost): through-wall human detection with $10 ESP32 boards and a webcam. https://devpost.com/software/wallsense
- GuardWave (Devpost): CSI plus motion sensor fusion for falls; notes CSI is "incredibly noisy". https://devpost.com/software/guardwave
- Landa: ESP32 CSI fall/inactivity, 3rd place at the Cambridge UP&A Philippines Women in Tech Hackathon 2026. https://github.com/anneryeo/landa
- if-i-wi-fi: Arduino UNO Q + ESP32, presence and 2D position, Politecnico di Milano Arduino Hackathon 2026. https://github.com/vincenzoparente04/if-i-wi-fi
- Wi-Fi Guardian (James Dyson Award 2026 entry, falls). https://authoring.jamesdysonaward.org/en-US/2026/project/wi-fi-guardian
- A "Haven" repo was described in one search as webcam-teacher Wi-Fi fall detection built at a hackathon (https://github.com/luisscheibe9-git/Hackathon). I could not open it; unverified.
- Texas State posters: ESP32 CSI 67% vs RSSI 74% on their setup (RSSI can match CSI for coarse presence). https://docs.gato.txst.edu/787829/E2.14%20Poster.pdf

Skeptic notes: a Home Assistant forum thread argues most ESP32 projects reliably deliver only motion/presence and doubts breathing claims (https://community.home-assistant.io/t/wi-fi-sensing-in-home-assistant/1022831, snippet only). GuardWave and bouy authors both report heavy noise and tuning. Breathing from ESP32 CSI is therefore the riskiest claim in Ripple; keep a motion-energy fallback.

What the best ones demoed: falls and elder care (most common), occupancy plots, pose skeleton overlays (RuView), webcam-teacher-then-unplug (RuView, Better Stack, WallSense).

What I found nobody doing (absence in my searches, not proof):
- A **physical artefact that shows the radio field itself** (edge-lit acrylic or LED mesh) instead of a screen plot.
- A **head-to-head with a conventional sensor at the booth**, where a motionless person defeats the IR/beam sensor but not Wi-Fi.
- **Green framing with a live S$/kWh ledger** tied to a real relay and fan/lamp. Papers exist; no demoable hackathon entry found.
- Radio tomography **image** from just 4 ESP32 nodes (only an academic thesis found).

## 3. Five twists (6-hour buildable), ranked by wow per hour

Assumes the baseline already streams CSI from 4 ESP32-S3 to the laptop (start from ESPectre or RuView firmware to save hours).

1. **Still-person A/B duel, about 1 h.** Beside Ripple, put a conventional detector built from the kit (IR emitter/receiver beam break and/or sound sensor) driving one lamp; Ripple drives another. A visitor sits motionless: the conventional lamp times out, Ripple's stays on. Highest wow per hour: self-explanatory, honest, uses kit parts. Risk: needs motion-energy and breathing-band tuning in the venue.
2. **Webcam teaches, then is unplugged on stage, about 2 h.** Record about 5 minutes of MediaPipe pose/occupancy labels aligned with CSI (RuView's documented method, https://huggingface.co/ruv/ruview), train a small classifier, then physically unplug or cover the webcam and keep the room map alive. Prior art exists (RuView, Better Stack, WallSense), so the novelty is the ritual and the green angle ("the camera was a training wheel"). Risk: retrain at the venue if the layout changes; keep a recorded fallback.
3. **Edge-lit acrylic "radio field" lamp, about 3 h.** Laser-cut acrylic slab with the four node positions marked at the corners and RGB LEDs under each of the 6 links; brightness or colour follows per-link CSI variance, so a person walking or sitting visibly bends the field. Most memorable and most "ours", and I found nobody doing it, but it costs the most fabrication time. Cut a first draft early.
4. **Four-node radio tomography image, about 3 h.** 6 links, coarse back-projection weighted by per-link variance to a blob on a 2D room map. A 2025 thesis reports localisation with as few as four ESP32 nodes and CSI beating RSSI: https://dl.ucsc.cmb.ac.lk/jspui/bitstream/123456789/4933/1/20002033%20-%20WDNC%20Weerasiri%20-%20Mr.%20WEERASIRI%20W.D.N.C..pdf . Espressif lists "multipath imaging" as a CSI use: https://documentation.espressif.com/esp-csi/master/README.md . Resolution will be coarse (a blob, not a body), so frame it as "where the heat load is".
5. **Breathing lung, about 1.5 h plus tuning risk.** A servo-driven paper bellows or LED that "breathes" at the estimated rate, inspired by Nobody Home's physical output. High charm, but breathing from ESP32 CSI is the shakiest claim (see skeptic notes), so build it last and gate it behind a confidence value.

Top 3 for the booth by wow per hour: (1) still-person duel, (2) unplug-the-webcam, (3) acrylic field lamp. Add a live "S$ and kWh saved" counter bound to the kit's relay to keep the green story explicit.

## 4. Different audacious ideas for this kit and theme

**None clear the bar.** Checked:
- Non-intrusive load monitoring with TinyML on ESP32: works (https://www.elektormagazine.com/articles/project-update-5-esp32-based-energy-meter-train-edge-impulse-model , https://www.hackster.io/coderscafe/gridiq-energy-optimisation-with-iot-assisted-ai-daf479 ) but needs a current/voltage sensor (PZEM, ACS712, CT clamp) that a 37-in-1 kit does not normally include, and I found nothing for ESP32-S3 with the kit's Hall sensor. Not audacious either.
- Ultrasonic occupancy (HC-SR04): exists (https://omarghader.github.io/esp32-ultrasonic-room-occupancy-tracker) and is not novel.
- Acoustic leak or room-impulse-response sensing on ESP32-S3: searched, no working precedent found. Fails the evidence requirement.
- RSSI "Wi-Fi radar" cyberdeck (https://www.hackster.io/news/seeing-through-walls-with-wi-fi-c9181252ba1e) works on ESP32-S3 but is the same family as Ripple, so it adds no novelty.

Recommendation: keep Wi-Fi sensing and win on presentation (twists 1-3), not on a new core idea.
