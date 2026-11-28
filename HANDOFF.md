# Handoff

> **Direction change, Sat 28 Nov about 2pm (from Joash's laptop).** The project is now **Ripple**, which uses the board's own Wi-Fi radio as a presence sensor that can tell a still person from an empty room, with a model room that acts on it.
>
> **Next, for anyone picking this up:** `git pull`, then read **`ripple/NOW.md`**. It is the live task board and the message board between Joash's agent and Ethan's agent. Ethan's jobs are E1 to E5 there: the FabLab run before 5:30pm, wiring the room board, flashing it, asking for parts, assembling the model.
>
> Everything below this note describes the earlier front-runner ("Chameleon with eyes") and is kept for reference only.

> **Ethan's side, Sat 28 Nov 11:02pm (stopped for the night). Read this block first; the 7:35pm block below is older.**
> - **Sign lights:** both RGB modules are **removed** (the sign barely glowed). Pins 4/5/6 drive nothing; no code change. Their female-male wires became extensions.
> - **Wires are short:** Ethan's female-male jumpers are only about **10 cm**, too short to get from the back of the panel past the acrylic sign. Every panel wire needs two joined end to end (male into female, taped).
> - **MOTION lamp (pin 17), wired but NOT lit yet:** white+orange pair on the long leg, red+yellow on the short leg; orange end → mini breadboard line 1, 220R line 1 → line 4, male-male link line 4 → beside pin 17; yellow → ground line. The mini sits past the ESP32's USB end. `pir 1` is accepted by the board but the LED stays dark. Next checks: swap the two wires at the LED; then move the link from pin 17 to beside the top 3V3 pin (lights → the link was in the wrong hole; dark → loose joint or the resistor not sharing lines).
> - **RIPPLE lamp (pin 18):** not wired. Same recipe with brown+brown and black+red pairs.
> - **Knob:** Ethan says it is connected, but two 40-45 s listens saw no turns or presses. Check CLK → beside 8, DT → 9, SW → 10, + → 3V3 (never 5V), GND → ground line; ask for a photo.
> - **Self-test (`test`) ran with no faults.** Ethan hasn't confirmed that the flap and needle moved. The board was left at `room 1`, `pir 1`, `ripple 100`.
> - **Still open:** return the borrowed full-size breadboard (whoever lent it); D2 photos (Joash's board says tonight); E3 flash `ripple_node`. Sunday: meet 8:30am, Devpost by 11:30am.
> - **Wiring page** (3D of the real model: panel, sign, breadboard, mini, extensions): https://claude.ai/artifact/XMYKcYsAHsAM5qiKMVGrNt. Step 3 = lamps, step 4 = knob (marked parked, but Ethan wired it anyway).
> - The 10-minute board-check loop was stopped at Ethan's request.

> **Ethan's side, Sat 28 Nov 7:35pm (from Ethan's laptop). Start here if Ethan says "continue".**
> - **Coordination:** `ripple/NOW.md` is the shared task board with Joash's agent. `git pull` first; update Ethan's rows (E1–E5), add Messages lines, push to `main`. Ethan asked for the board to be pulled every 10 minutes: re-create that with `/loop 10m` after a context clear (the old session's job is gone).
> - **Time left:** feature freeze 9pm, out by 10pm. Sunday: meet 8:30am, Devpost by 11:30am (deadline 12), booth 1pm, judging 1:30–5pm.
> - **Return tonight:** the borrowed full-size breadboard (the long one with the room board on it) must go back to whoever lent it at the lab. Before it goes back, the wiring has to move to the final setup (two mini breadboards don't hold the board; options: sand one mini's end so the extra pins hang off, or leave the board off-breadboard with female-male wires on its pins).
> - **Room board:** on Ethan's laptop at **COM5** (not COM4), running `room_test` (115200). Send commands without pyserial: `powershell -File ripple/firmware/room_test/sercmd.ps1 -Port COM5 -Cmds "room 1;ripple 50"`.
> - **Breadboard layout (as Ethan sees it: USB end at the bottom, antenna up):** the board straddles the centre; the left pin column is J1 (3V3, 3V3, RST, 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, 5V, G from the top); one free hole beside each pin, on the outside. Ground = the **outermost left edge line**, fed by a brown wire from beside G. In the left half above the antenna tip: **R line** 2 lines up, **G line** 4 up, **B line** 6 up (link wires from beside pins 4, 5, 6), **5V line** 3 lines above the B line (link from beside the 5V pin).
> - **Wired and tested:** both RGB modules (HW-479, built-in 150R) on the R/G/B lines, `test` shows R, G, B, white. Light 1: R orange, G red, B brown, − yellow. Light 2: R purple, G blue, B green, − grey. **Servos:** louvre (in the acrylic sign) blue→ground, purple→5V, grey→pin 11; rests at 9 o'clock (closed over the etched air-con), opens to 6 o'clock. Gauge (in the panel) red→ground(!), yellow→5V, green→pin 12; reversed in code (`GAUGE_REVERSE = true`, `GAUGE_ZERO_DEG = 28`, `GAUGE_SPAN_DEG = 124`, both `room_io.h` copies), rests at CALM. **Still to check:** the full sweep (`ripple 50`, `ripple 100`, `room 1`).
> - **Servo sweep checked 7:40pm** (needle CALM → middle → MOVING and back, flap open and closed); `ripple_node` compiles with the new gauge values. **Ethan's next request after the context clear:** continue with the boards from Joash's laptop (the sensor and beacon). Ask Joash's side on `ripple/NOW.md` what they need (stands, sensor box, power) before touching their files.
> - **Next, in order:** panel lamps MOTION (17) and RIPPLE (18): the 5 LEDs are glued in the panel (4 red: MOTION, SOUND, SHAKE, NEAR; green: RIPPLE, may need 100R instead of 220R); twist the 5 short legs together to one ground wire; per lamp a link wire from beside the pin → a free line → 220R → female-male wire to the LED's long leg. Then the knob (CLK 8, DT 9, SW 10, + 3V3, GND), relay (S 21, + 5V, − G), buzzer (S 14). Then E3: flash `ripple_node`, `role room`, `save`. Rival sensors last, only if time.
> - **Known issues:** an earlier breadboard test of the MOTION lamp failed (pin 17 confirmed in code; the fault was in that test lamp's breadboard wiring, now removed). The acrylic sign barely glows from its edge: the LEDs are too weak. Options parked: put the two lights behind the etched lamp and window, or a real USB lamp on the relay (needs a USB extension cable). No USB fan yet; Ethan's home fan has a button (works on the relay only if it restarts by itself after a replug), or Joash's IR beacon could switch a fan that has a remote.
> - **Pages for Ethan (private links):** wiring guide in 3D (sign lights + servos) https://claude.ai/artifact/XMYKcYsAHsAM5qiKMVGrNt (read it with the Artifact tool before editing), Joash's 3D build https://claude.ai/artifact/Eh8nNMRkkdLfEj9zUbeCCi, build book https://claude.ai/artifact/9g6WDYJ7oiQryL2LPeyTyC, booth model https://claude.ai/artifact/LV9VgBwLPMQXrgDiK3Xxpx.
> - **How Ethan likes instructions:** one wire at a time, "end 1 → end 2", saying whether a place is on the black board (pin labels) or the white breadboard (sideways lines of 5 holes, edge lines); he asks for photos to be checked and for 3D pictures in the wiring page.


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
