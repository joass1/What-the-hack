# Ripple: the room that feels you through Wi-Fi

**Team CTFudders, What The Hack 2026, Green Intelligence.** Started Sat 28 Nov about 1:30pm. It replaces "Chameleon with eyes" unless the team decides otherwise.

## The idea in three lines

- Buildings cool and light rooms that are empty, because the usual sensor (a motion sensor) cannot tell an empty room from a person sitting still. So timeouts are set long, or the sensor is switched off.
- Wi-Fi fills a room like water fills a pond. A person makes ripples in it. The ESP32-S3 in our hackpack can read those ripples (Channel State Information: about 56 numbers per packet, about 100 packets a second).
- So the board's own antenna becomes the presence sensor. No camera, no wearable, no new sensor. We were handed a 37-sensor kit and the sensor we use is not in it.

## What a judge sees (target)

1. A sealed plywood box (the sensor board, no lens, no opening) and a second small board about 1.5 m away. The judge steps between them: the model room lights up, its air-con louvre opens, a needle swings.
2. The judge stands still and quiet. On the model, four "sensors that need you to do something" (motion, sound, shake, near) go dark one by one. The Ripple lamp stays on.
3. The judge walks away. A few seconds later the relay clicks, the lights fade, the louvre closes, and the ledger starts counting.
4. We close the laptop lid. Everything keeps working: the decision is made on the sensor board.
5. One number from our own log: how long our hacking room was lit and cooled with nobody in it.

## Where it stands (Sat 28 Nov, 2:30pm)

Working, checked on real boards:
- Firmware `ripple_node` (one sketch, three roles). The sensor board reads the beacon at 100 packets a second and decides empty / still / moving on the chip. It also works with no beacon at all, off the venue access point's own beacons (`amb` command).
- Laptop app and dashboard, fed live by the sensor board. 40 automated tests pass.
- Laser-cut files, wiring guide, bring-up sketch for the room board.

Not yet measured (the list for tonight is below):
- How often the verdict is right with a real person between the boards.
- Whether a still person is held. This is our main claim and it is unproven.
- Breathing rate. An early uncontrolled reading looked plausible; treat it as a bonus.

Not yet built: the room board is not wired, nothing is cut.

## Who does what now

| Who | Now |
|---|---|
| Joash (with Claude) | Firmware, detection, laptop app. Flashes every board. Runs the measurements below. |
| Ethan | 1. FabLab before 5:30pm: cut the files in `cad/` (test-fit one joint first). 2. Wire the room board from `firmware/room_test/WIRING.md`, one part at a time. 3. Ask the organisers for LEDs, 220 ohm resistors and two phone chargers or power banks. |
| Zhen Xun, Kee Wei | Sunday 1pm booth, as before. `docs/pitch.md` has the run-sheet and the hard questions. |

## Tonight's measurements (each one fills a blank in the pitch)

Use the dashboard: press **C** to teach the empty room, click **Record**, press **E / S / M** as each part starts, click **Record** again, then run `python tools/score.py recordings/<file>.rpl`. It prints a truth table and the release times.

1. Truth table: empty, still, moving, 20 short trials each, with other teams around.
2. Still-person hold: seated still between the boards, 60 seconds, 20 trials.
3. Empty room: false alarms in 30 minutes with nobody near.
4. Release time: 10 exits, from stepping out to the relay click.
5. Walk-by: people passing 1 m, 2 m and 3 m from the line.
6. Through a partition or door: 10 trials.
7. Two people in, one leaves: does it hold?
8. A chair moved half a metre: what happens, and how long to re-teach.
9. Overnight: `log on` then `save` on the sensor board, leave it on a charger, read it back with `log dump` in the morning.

## Folders

- `BUILD.md`: flash, place, wire, run, fix. Start here to build.
- `firmware/ripple_node/`: the one sketch every board runs. `firmware/room_test/`: bring-up sketch and `WIRING.md` for the room board.
- `app/`: the laptop program and dashboard. `python -m ripple.server --port COM4`, then http://localhost:8000 .
- `tools/`: `probe.py` (what is a board hearing, send it commands), `record.py`, `score.py`.
- `recordings/`: saved sessions; the app can replay them with no board.
- `docs/`: `pitch.md`, `devpost.md`, `evidence.md` (numbers with sources), `novelty-scan.md` (prior art), `csi-tech-notes.md`.
- `cad/`: laser-cut files and how to assemble them.

## Honest limits (say them before a judge asks)

- A radar presence sensor costing a few dollars also detects still people. Our case is that the Wi-Fi radio is already in the room, so there is no new sensor to buy, mount or aim.
- Open-source Wi-Fi motion sensing exists (ESPectre, Espressif's esp-csi). Holding the still person, deciding on the chip, and closing the loop to a room's energy are what we added.
- The demo senses a person on or near the line between two boards. We have not tested a whole room or a wall.
- The motion-sensor lamp is a model (any motion restarts a timer). The sound, shake and near lamps are real kit sensors.
- The energy ledger multiplies time by an assumed room load. It is not a measurement.
- Furniture moving changes the radio picture, so the empty room has to be taught again.
