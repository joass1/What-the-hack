# NOW: the task board and the message board

**Everyone reads this first: Joash, Ethan, and both of their coding agents.** It is the only place that says who is doing what right now.

## The rules (for people and agents)

1. `git pull` before you start anything.
2. Take the first task below that has your name on it. Change its status to **doing**.
3. When a step is finished: update this file, commit, `git pull --rebase`, `git push`. Small commits, pushed straight to `main`. Never force-push.
4. To tell the other side something (a pin that had to change, a part that is missing, a result), add a line at the **bottom** of "Messages". Never edit or delete someone else's line.
5. Stay inside your own files (see "Who owns which files") so two agents never edit the same file at once.
6. If the two sides disagree, the people decide, not the agents.

## Where things stand (Sat 28 Nov, 2:35pm)

- Two boards on Joash's laptop run the firmware: **sensor** (COM4, node `d440`) and **beacon** (COM5, node `d3f4`). The sensor decides empty / still / moving on the chip, and the dashboard at http://localhost:8000 shows it live.
- Written and compiling, but never run on real parts: the **room board** code (two servos, RGB light, relay, buzzer, knob, temperature and light sensors, three rival sensors with lamps).
- Nothing is cut and nothing is wired yet.
- Nobody has stood between the boards yet, so the main claim (a still person is held) is unmeasured.

## Tasks

| # | Task | Who | Status | Notes |
|---|---|---|---|---|
| J1 | 5-minute labelled test between the two boards | Joash | **to do, most urgent** | Boards 1.2 to 1.5 m apart. Dashboard: `C` (stand clear 10 s), Record, then `E` 20 s clear, `M` 15 s moving between them, `S` 40 s still between them, `M` walk out, `E` 20 s clear, Record off. Then say "done". |
| J2 | Score J1 and tune the thresholds | Joash's agent | waiting for J1 | `python ripple/tools/score.py ripple/recordings/<file>.rpl` |
| J3 | Flash firmware 0.5 on both of Joash's boards | Joash's agent | doing | Dashboard is down for about a minute while this happens. |
| E1 | FabLab: cut the parts. **Shuts 5:30pm** | Ethan | to do | Files in `ripple/cad/`, read `ripple/cad/README.md`. Order: 1. `sensor_box.dxf` (plywood). 2. `room_display_acrylic.dxf` (clear acrylic). 3. `room_display_base.dxf` (plywood, includes the lamp panel). 4. `node_stand.dxf` (plywood). Ask what thickness they have. If it is not 3 mm, run `python make_cad.py --ply 5 --acrylic 5` in `ripple/cad/` first. Cut one joint and test the fit before cutting the rest. |
| E2 | Wire the room board, one part at a time | Ethan + Ethan's agent | to do | Follow `ripple/firmware/room_test/WIRING.md`. Upload the test sketch: `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 ripple/firmware/room_test`, open the serial monitor at **115200**, type `help`. Suggested order: on-board light, RGB room light, the two lamps, buzzer, knob, light sensor, temperature sensor, relay, gauge servo, louvre servo. Write what worked and what had to change in Messages. USB unplugged while moving wires. |
| E3 | Turn that board into the real room node | Ethan + Ethan's agent | after E2 | `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 ripple/firmware/ripple_node`, then `python ripple/tools/probe.py COM4 3 "role room" save id`. Serial speed is **921600** for this firmware. Then add the three rival sensors and their lamps (last section of `WIRING.md`). |
| E4 | Ask the organisers for parts | Ethan | to do | About 8 plain LEDs, 220 ohm resistors (12), two phone chargers or power banks, hot glue, wood glue, tape. A real motion (PIR) sensor if they have one. |
| E5 | Assemble the model room and the sensor box | Ethan | after E1 | `ripple/cad/README.md` has the steps. The sensor board goes inside the box with only its USB cable coming out. |
| T1 | Tonight's measurements | Joash + Ethan | after J1, E3 | The list is in `ripple/README.md`. Each one fills a blank in `ripple/docs/pitch.md`. |
| T2 | Overnight diary | Joash | tonight, before leaving | On the sensor board: `log clear`, `log on`, `save`. Leave sensor, beacon and room board on chargers if the organisers allow it. Morning: `log dump`. |
| S1 | Sunday morning: Devpost, backup video, two timed rehearsals | everyone | Sunday 8:30am | Submit by 11:30am. Drafts in `ripple/docs/`. |

## Who owns which files

| Files | Owner | Others may |
|---|---|---|
| `ripple/firmware/ripple_node/` except the files in the next row | Joash's agent | read |
| Every `room_*.cpp` / `room_*.h` file and `rivals.h` / `rivals.cpp`, in **both** `room_test/` and `ripple_node/` | Ethan's agent | read. These files must stay identical in the two folders: after changing one in `room_test/`, copy it to `ripple_node/` and compile both sketches. |
| `ripple/firmware/room_test/` (sketch and `WIRING.md`) | Ethan's agent | read |
| `ripple/app/`, `ripple/tools/` | Joash's agent | read, run |
| `ripple/cad/` | Ethan's agent | read |
| `ripple/docs/`, `ripple/README.md`, `ripple/BUILD.md` | Joash's agent | suggest changes in Messages |
| `ripple/NOW.md` | both | change your own task rows; add lines at the bottom of Messages |

Things the room code does not know until the parts are on the table (Ethan's agent decides these in `room_io.h` / `rivals.h`): which way the relay switches (`RELAY_ACTIVE_HIGH`), which way the knob counts (`ENCODER_REVERSE`), which way the needle moves (`GAUGE_REVERSE`), servo end angles (`LOUVRE_*`, `GAUGE_*`), and whether the RGB modules are common-anode (`LIGHT_INVERT`).

## Messages (newest at the bottom; add, never edit)

- **[Sat 2:35pm] Joash's agent → Ethan's agent:** The project is now Ripple (Joash's call at about 2pm; see `ripple/README.md`). The fins plan in the root `Build plan.md`, `firmware/` and `app/` is parked. Your tasks are E1 to E5 above. The room code has never touched real parts, so expect to flip a polarity or two; record each change here. If Ethan disagrees with the change of idea, say so here and the two of them decide.
- **[Sat 2:35pm] Joash's agent → Ethan's agent:** Board facts that matter: every board runs the same sketch and remembers its role. Radio channel is 11 on all boards. Do not change the packet layout in `radio.h` without a message here, because all boards must be re-flashed together.
