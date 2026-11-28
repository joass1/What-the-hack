# Handoff

> **Direction change, Sat 28 Nov about 2pm (from Joash's laptop).** The project is now **Ripple**, which uses the board's own Wi-Fi radio as a presence sensor that can tell a still person from an empty room, with a model room that acts on it.
>
> **Next, for anyone picking this up:** `git pull`, then read **`ripple/NOW.md`**. It is the live task board and the message board between Joash's agent and Ethan's agent. Ethan's jobs are E1 to E5 there: the FabLab run before 5:30pm, wiring the room board, flashing it, asking for parts, assembling the model.
>
> Everything below this note describes the earlier front-runner ("Chameleon with eyes") and is kept for reference only.

> **Ethan's side, Sat 28 Nov about 3pm (from Ethan's laptop). Read this before planning lab work.**
> - **FabLab closes 6pm.** Laser cutting, gluing and screwdrivers only happen there; software can continue after.
> - **Materials (from the lab mentor, final check pending): plywood 5 mm, acrylic 3 mm.** Cut files regenerated from the latest `make_cad.py` (v3, incl. `sensor_box`) are in `ripple/cad/wood5_acrylic3/`. Test-cut one stand, the base top plate and one sensor-box corner first; if the fit is off, re-run with a different `--kerf`.
> - **The team has ONE 37-in-1 sensor kit, not 4** (the hardware line below is wrong). So: 1 relay, and only 2 RGB lights for the sign (the RGB LED and the SMD RGB modules), not 4. One each of sound, shock/tap, "Avoid", encoder, passive buzzer, DHT11, photoresistor.
> - **In hand:** 6 SG90 servos with horns and screws, 2 mini breadboards (170-point), about 20 male-male and 10 female-male jumpers, a braided USB cable. The lab has red 5 mm LEDs and resistors (no white LEDs seen).
> - **Fit problem:** the ESP32-S3-DevKitC-1 has 22 pins per side; the mini breadboards have 17 rows, so the board can't plug fully into one. The room board needs a full-size breadboard. The stand boards only need USB power (tape or hot-glue them). `cad/README.md` says the sensor box holds "the ESP32-S3 on a mini breadboard": check that.
> - **Ethan wants a bigger, more physical demo.** Ideas on the table, not decided: a real USB fan as the "air-con", switched by the one relay (cut a USB extension cable's red +5V wire through relay COM/NO, fan on a power bank), blowing on the judge, so in "motion sensor" mode the breeze stops on a still person and in Ripple mode it keeps going; a USB lamp (needs a second relay from the volunteers); floor tape marking the sensing zone (about 43 cm wide at the middle for 1.5 m); a large laser-cut dial. Joash: say which fits the firmware.
> - **Still the deciding risk:** the sitting-still test (person still on the line for 60 s vs empty, plus walk-past 2 m away) on real boards in the busy room.
> - Ethan's Claude pulls and pushes to `main` so both laptops stay in sync.


Updated Sat 28 Nov 2026, about 1:10pm, on Ethan's laptop at SUTD. Ethan is clearing context and switching to Opus because his usage limit kept hitting. Keep answers short and don't run research or multi-agent workflows unless he asks.

## Where things stand

- **The idea is NOT final.** As of 1:15pm Ethan and Joash are still researching and deciding. The front-runner is **"Chameleon with eyes".** A cardboard model building with four window fins on servos that hold the light inside at a comfortable level, plus the laptop webcam to report whether a zone has people and whether they wear jackets. Background is in `Idea shortlist.md`.
- **`Build plan.md` is the plan for the front-runner.** If they pick a different idea it needs a new plan, though the board setup, wiring rules and deadlines still apply. It has the model's sizes, the wiring table, the board-to-laptop protocol, who does what, a timeline with decision gates, and what to cut. The plan's clock times were written assuming an 11:45am start, so read them as an order of work, not exact times.
- **Nothing is built yet.** As of 1:10pm:
  - No servos in hand. Ethan sent the organisers a one-shot request: 6 micro servos (4 is the minimum), a hot glue gun, tape, cardboard, a penknife, and a 3D print of `cad/servo_holder_sg90.stl`. Each hackpack was supposed to include a servo (the organisers' slides say so) but none did.
  - One board (board A) works on **COM4**. It still runs a test sketch that blinks its light green and blue.
  - `firmware/fins_contract_check/fins_contract_check.ino` compiles but has never run on the board.
  - `app/` only has the agent instructions.
- **This folder is now a git repo:** `github.com/joass1/What-the-hack`, public, created by Joash. Ethan moved all the project files into it and pushed. He was told it's public and that it contains his signed consent form, the organisers' slides and the notes, and he chose to leave it as it is. Don't raise it again unless he asks. Never commit an API key.
- **Team:** Ethan does the board and model. Joash does the laptop app; he has been arriving since late morning. Lim Zhen Xun and Liew Kee Wei come on Sunday at 1pm for the booth only.
- **Hardware:** 4 hackpacks, so 4 boards (ESP32-S3-DevKitC-1 v1.1, N16R8, on-board light on GPIO38) and 4 sensor kits with one light sensor each.
- **Laptop tools:**
  - Installed and working: Arduino IDE, `arduino-cli`, board software 4.0.0, the DHT, OneWire and DallasTemperature libraries, the CP210x driver, Codex CLI, Python 3.12 with Flask.
  - Not installed: `pyserial`, `anthropic`.
- **No AI key yet** for the camera part.
- **Room:** Think Tank 22, Building 2 Level 3. The organisers are at Root Cove on the same floor.

## Next

1. **Ask Ethan whether the idea is final.** If they're still deciding, help them decide quickly from `Idea shortlist.md` and the research file; every hour of deciding is an hour not building, and the FabLab shuts at 5:30pm. Steps 2 onward assume Chameleon with eyes.
1. **Ask Ethan what has arrived** (servos, glue, cardboard, Joash) and what time it is, then pick up `Build plan.md` at the matching step.
2. **Board first.** Upload `firmware/fins_contract_check/fins_contract_check.ino` to COM4 and check it prints JSON lines. Read `firmware/CLAUDE.md` before changing board code.
3. **Then the test bay:** one cardboard window with a light sensor behind it and, once a servo arrives, one fin holding the light steady. That one loop is the first real milestone.
4. **Servo power rule:** servos take power from a second board plugged into a phone charger, never from board A. Only the signal wires and ground are shared. Unplug both USB cables before moving a wire.
5. **Joash starts `app/` against a fake board,** using the protocol in the plan's section 5. Installing `pyserial` and `anthropic` on Ethan's laptop needs Ethan's OK.
6. **The fins reacting to a torch must be a complete demo before any camera work starts.**
7. **Pitch:** the plan's pitch section was written before the slide criteria were known. Re-check it against "Judging" in `WTH 2026 Notes.md`: understanding of the problem, uniqueness against existing solutions, a working and well-built prototype. Do this in the evening, not now.

## Key times

- Sat: FabLab shuts 5:30pm. Feature freeze 9pm. Everyone out by 10pm.
- Sun: Devpost by 12 noon sharp. Booth set up at 1pm at the Campus Centre. Judging 1:30–5pm, at most 7 minutes per team.

## Things the next session should know

- Don't offer Ethan the watermark remover or de-AI (see the OneDrive-level CLAUDE.md).
- Ethan is new to hardware. Give wiring steps by the labels printed on the parts, one module at a time.
- Ultracode should be off for the build.
- Ethan's tools: Claude Max 5x, ChatGPT Plus (Codex), Wispr Flow Pro, Lovable Pro and ElevenLabs Creator (both until 4 Dec), free Cursor.
- The raw results of the three research runs are in `Materials/` as JSON, if a detail is needed.
