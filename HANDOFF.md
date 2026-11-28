# Handoff

Updated Fri 27 Nov 2026, late night, on Ethan's laptop (the one he takes to the venue).

## Where things stand

- **Kick-off and briefing are done.** Hacking opens Sat 28 Nov 8:30am; Ethan plans to arrive about 9am. Submission is Sun noon. The schedule and rules are in `WTH 2026 Notes.md`.
- **A research run finished tonight.** Read `Research - what we can build and the judges.md` first: what the kit can do, the time budget (about 10 board-hours), the judges, Singapore problem data and the Saturday test order. The raw results are in `Materials/Research raw results (27 Nov).json`.
- **The idea is not chosen yet,** but there is a ranked shortlist (see below and `Idea shortlist.md`).
- **Laptop tools installed and tested:**
  - Arduino IDE 2.3.11
  - esp32 board package 4.0.0
  - libraries: DHT sensor library, Adafruit Unified Sensor, OneWire, DallasTemperature
  - CP210x driver
  - Codex CLI (signed in)
  - `arduino-cli` works by name
- **Known software risk:** board package 4.0.0 was released 19 Nov 2026.
  - ESP32Servo can't compile on it: use the core's `ledcAttach(pin, 50, 14)` instead.
  - IRremoteESP8266 is untested on it.
  - The installed sensor libraries are fine on it: the stock examples for DHT (DHTtester), DallasTemperature (Simple) and OneWire (DS18x20_Temperature) all compiled for the ESP32-S3 on 27 Nov. Compiled only, not run on the board.
- **Not installed:** `pyserial` (needed for the Python bridge), PyTorch, the infrared library. Each needs Ethan's OK.
- **Sat 28 Nov, 9:45am: Ethan is at SUTD and hacking has officially started,** so project work is now allowed. He can't fetch anything from home today; props from home can only arrive Sunday morning.
- **Boards: the team has 4 hackpacks, so 4 boards and 4 sensor kits** (Ethan's count). From his photos the board is a genuine **ESP32-S3-DevKitC-1 v1.1** with module **ESP32-S3-WROOM-1 N16R8** (16 MB flash, 8 MB PSRAM, the largest version). The on-board coloured LED is on **GPIO38**. The USB chip is a CP2102N, which matches the installed driver. The research assumed one board; with four, each builder has one, there are spares, and multi-node ideas are possible.
- **First board tested and working at about 9:55am.** It shows up as **COM4** (COM3 and COM7 are Bluetooth). Ethan's micro-USB cable carries data. A test sketch uploaded with `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 <folder>` and the board printed lines at 115200 baud, read back from PowerShell. `rgbLedWrite(38, r, g, b)` drives the on-board light. The test sketch is still on that board (blinks green and blue). The other three boards are untested, and each may get a different COM number.
- **The idea brainstorm finished at about 10:40am. Read `Idea shortlist.md`.** Four finalists were stress-tested. Recommended: **Jacket Index** (a webcam counts people wearing jackets and nudges the air-con set-point up; a pinch probe is the no-internet fallback). Backup: **Knock First** (a heat triage arrow for volunteers visiting seniors). **Ethan has not chosen yet.** Full detail is in `Materials/Idea brainstorm raw results (28 Nov).json`.
- **About 11:15am: Ethan chose "Chameleon with eyes"** (see the update at the top of `Idea shortlist.md`): window fins on servos that react to a torch, plus the webcam for occupancy and jackets. Servos and hot glue must be **requested from the organisers**; none are in the hackpacks.
- **The build plan is saved: read `Build plan.md` and follow it.** Saved at 11:30am Saturday (earlier times in this file run about 40 minutes fast). Also created:
  - `firmware/CLAUDE.md` and `firmware/AGENTS.md`, and the same pair in `app/`: instructions for the coding agents.
  - `firmware/fins_contract_check/fins_contract_check.ino`: a sketch that compiles but has never run on the board.
  - `cad/servo_holder_sg90.stl`: an optional 3D-printed servo cradle. The plan glues the servo into a cardboard hole instead.
  - `Materials/Build plan raw results (28 Nov).json`: the four full designs and the skeptic's notes.
- **The judging criteria on the organisers' slides differ from the rules document** (see "Judging" in the Notes). The plan's pitch section was written before that was known, so re-check it against the slide criteria: understanding of the problem, uniqueness against existing solutions, a working and well-built prototype.
- **Ethan hit his usage limit at 11:30am** just as the plan was saved. He has not read the plan yet. He was sending the organisers a one-shot request for servos (none had arrived), hot glue and a 3D print.
- **Turn Ultracode off for the build.**
- **Steps written before the idea was chosen (still apply):**
  1. Do the idea's go or no-go checks from the shortlist.
  2. Write a short build plan with the cuts already applied.
  3. Create `firmware/` and `app/` folders. Put the core-4.0.0 instruction in the firmware folder's `CLAUDE.md` and `AGENTS.md`.
  4. Build the fallback path end to end before the showpiece.
  5. Feature freeze at 9pm.
- **Ethan downloaded the briefing slides** and wants them read after the brainstorm. Ask him where the file is.
- **Cable:** a micro-USB data cable from home (printed "28AWG/1PR"), not yet tested with the board. The hackpack includes a USB cable too.
- **Hacking room:** unknown. It isn't on the organisers' Canva team list. Check the Telegram bot or `/ask`.

## Next

1. **Brainstorm and pick the idea** with Ethan. Use the judging criteria and the research. Then write the pack list from things already at home.
2. **Tonight's tool checks** (see "Today" in the Notes):
   - plug in the board and check a new COM port appears (COM3 and COM7 are Bluetooth)
   - read the code on the metal square
   - install `pyserial` (ask first)
   - compile-test the infrared library if the idea needs it (ask first)
   - decide on the Claude API credit
3. **Saturday:** follow "Saturday order" in the research file. Put the core-4.0.0 instruction in the firmware folder's `CLAUDE.md` and `AGENTS.md` before any agent writes firmware. Turn Ultracode off for the build.
4. **Questions for the organisers** are listed at the end of the research file.

## Things the next session should know

- Don't offer Ethan the watermark remover or de-AI (see the OneDrive-level CLAUDE.md).
- Teammates:
  - Joash Lau Rong Wei builds; he missed tonight with the organisers' OK.
  - Lim Zhen Xun and Liew Kee Wei don't build. They're needed on Sunday from 1pm (booth setup at the Campus Centre) until about 7pm, in the event T-shirt and lanyard.
- Ethan's tools: Claude Max 5x, ChatGPT Plus (Codex), Wispr Flow Pro, Lovable Pro and ElevenLabs Creator (both until 4 Dec), free Cursor.
- The Playwright browser is shared: only one agent or session can use it at a time. Delete `.playwright-mcp/` afterwards.
- The organisers' PDFs are in `Materials/`.
