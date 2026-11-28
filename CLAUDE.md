# What The Hack 2026: team CTFudders

The team's repo for What The Hack 2026, a hardware and software hackathon at SUTD (27–29 Nov 2026). Theme: Green Intelligence. Builders: Ethan (board, wiring and model) and Joash (firmware and laptop app).

**The project is now "Ripple"** (Joash's decision, Sat 28 Nov about 2pm): the ESP32-S3's own Wi-Fi radio senses whether a room is empty, has a still person, or has a moving person, and a model room with servos, lights and a relay acts on it. Everything for it is under `ripple/`. The earlier idea ("Chameleon with eyes": `Build plan.md`, root `firmware/` and `app/`) is parked; do not build it.

## Start of a session
1. `git pull`.
2. Read **`ripple/NOW.md`**. It is the task board and the message board shared with the other builder's agent. Take the first task with your builder's name on it.
3. After each finished step: update `ripple/NOW.md`, commit, `git pull --rebase`, `git push`. Leave a line in its "Messages" section for anything the other side needs to know.
- If Ethan says "continue", do steps 1 to 3.
- Stay inside the files `ripple/NOW.md` says your side owns.
- `ripple/README.md` explains the idea and its honest limits. `ripple/BUILD.md` covers flashing, wiring and troubleshooting. `WTH 2026 Notes.md` is the source of truth for dates, rules, judging criteria and the team.

## Deadlines (Singapore time)
- **Sat 28 Nov:** FabLab closes 6pm (laser cutting, glue, tools). Feature freeze 9pm. Everyone must leave by 10pm.
- **Sun 29 Nov:** Devpost submission by 12 noon sharp. Booth set up 1pm, judging 1:30–5pm.

## Layout
- `ripple/firmware/ripple_node/`: the one sketch every board runs (roles: beacon, sensor, room).
- `ripple/firmware/room_test/`: bring-up sketch and `WIRING.md` for the room board.
- `ripple/app/`: the laptop program and dashboard. `ripple/tools/`: small scripts.
- `ripple/cad/`: laser-cut files. `ripple/docs/`: pitch, Devpost draft, evidence, prior art.
- `Materials/`: the organisers' files and the raw research results.

## The board
- ESP32-S3-DevKitC-1 v1.1 (N16R8). On Ethan's laptop it is **COM4** (COM3 and COM7 are Bluetooth, not the board). On Joash's laptop COM4 is the sensor and COM5 the beacon.
- Compile and upload: `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 <sketch folder>`. `ripple_node` prints at **921600** baud, `room_test` at **115200**.
- The board software (Arduino core 4.0.0) is newer than most tutorials. Servo libraries do not compile on it; servos are driven with `ledcAttach(pin, 50, 14)` and `ledcWrite`. No extra libraries are installed and none are needed.
- Only one program can hold the COM port. Close the reader before uploading.
- Electrical rules: every module on 3V3 except servos and the relay's `+` (5V); a 220 ohm resistor in series with every bare LED; unplug USB before moving a wire.

## Working with Ethan
- Ethan is a finance student who codes a little Python and is new to hardware. Explain hardware terms in plain words, and give wiring instructions by the labels printed on the parts.
- Ask before installing software or running anything that needs admin rights.
- **He is short on usage allowance.** Keep answers short. Don't start multi-agent workflows or web research unless he asks.
- Update `HANDOFF.md` before he clears context or a session wraps up.

## Git
- The remote is `github.com/joass1/What-the-hack` and it is **public**. Ethan chose to keep the notes and other files in it.
- **Never commit an API key or password.**
- Ethan and Joash both push to `main`, and so do their agents. Pull before pushing, commit small, never force-push.

## Tool notes
- The organisers' Canva links render as images. Open them with the Playwright browser tools and read the text with `browser_evaluate`.
- Playwright writes a `.playwright-mcp/` folder into the current folder. Delete it afterwards.
- Put temporary files in the scratchpad, not in this folder.
