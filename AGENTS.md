# What The Hack 2026: team CTFudders

The team's repo for What The Hack 2026, a hardware and software hackathon at SUTD (27–29 Nov 2026). Theme: Green Intelligence. Builders: Ethan (board and model) and Joash (laptop app).

**The front-runner project is "Chameleon with eyes"** (not final as of 28 Nov, 1:15pm; Ethan and Joash were still deciding): a cardboard model building whose window fins move on servos to hold the light inside at a comfortable level, with the laptop webcam reporting which zone has people and whether they wear jackets.

## Start of a session
- If Ethan says "continue" (or similar), read `HANDOFF.md` and follow its "Next" section.
- **`Build plan.md` is the plan for the front-runner idea.** Ask Ethan whether the idea is final before assuming it. Don't start research or brainstorming unless he asks.
- `WTH 2026 Notes.md` is the source of truth for dates, rules, judging criteria and the team.

## Deadlines (Singapore time)
- **Sat 28 Nov:** FabLab shuts 5:30pm. Feature freeze 9pm. Everyone must leave by 10pm.
- **Sun 29 Nov:** Devpost submission by 12 noon sharp. Booth set up 1pm, judging 1:30–5pm.

## Layout
- `firmware/`: the board's program. Read `firmware/CLAUDE.md` before writing any board code.
- `app/`: the laptop program. Read `app/CLAUDE.md` first.
- `cad/`: files for the FabLab.
- `Materials/`: the organisers' files and the raw research results.
- `Research - what we can build and the judges.md` and `Idea shortlist.md`: background for the pitch and for questions from judges.

## The board
- ESP32-S3-DevKitC-1 v1.1 (N16R8), on **COM4** on Ethan's laptop. COM3 and COM7 are Bluetooth, not the board.
- Compile and upload: `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 <sketch folder>`. Prints at 115200 baud.
- The board software (Arduino core 4.0.0) is newer than most tutorials. The ESP32Servo library doesn't compile on it; drive servos with `ledcAttach(pin, 50, 14)` and `ledcWrite`. Details are in `firmware/CLAUDE.md`.
- Only one program can hold the COM port. Close the reader before uploading.

## Working with Ethan
- Ethan is a finance student who codes a little Python and is new to hardware. Explain hardware terms in plain words, and give wiring instructions by the labels printed on the parts.
- Ask before installing software or running anything that needs admin rights.
- **He is short on usage allowance.** Keep answers short. Don't start multi-agent workflows or web research unless he asks.
- Update `HANDOFF.md` before he clears context or a session wraps up.

## Git
- The remote is `github.com/joass1/What-the-hack` and it is **public**. Ethan chose to keep the notes and other files in it.
- **Never commit an API key or password.** The AI key lives in the `ANTHROPIC_API_KEY` environment variable.
- Ethan and Joash both push to `main`. Pull before pushing.

## Tool notes
- The organisers' Canva links render as images. Open them with the Playwright browser tools and read the text with `browser_evaluate`.
- Playwright writes a `.playwright-mcp/` folder into the current folder. Delete it afterwards.
- Put temporary files in the scratchpad, not in this folder.
