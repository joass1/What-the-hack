# Ripple: the room that feels you through Wi-Fi

**Team CTFudders, What The Hack 2026, Green Intelligence.** New direction, started Sat 28 Nov about 1:30pm. It replaces "Chameleon with eyes" unless the team decides otherwise.

## The idea in three lines

- Buildings cool and light rooms that are empty, because the cheap sensor everyone uses (a motion sensor) cannot tell an empty room from a person sitting still. So timeouts are set to 15 to 30 minutes, or the sensor is switched off.
- Wi-Fi fills a room like water fills a pond. A person, even a still one who is only breathing, makes ripples in it. The ESP32-S3 in our hackpack can read those ripples (Channel State Information, 52 to 56 numbers per packet, about 100 packets a second).
- So the board's own antenna becomes the presence sensor. No camera, no wearable, no extra parts. We were handed a 37-sensor kit and the sensor we use is not in it.

## What a judge sees (target)

1. Two small boards about 1.5 m apart. The judge steps between them: the screen's radio picture reacts at once and the model room lights up.
2. The judge stands perfectly still. A motion-only sensor (shown side by side) gives up and would switch the room off. Ripple holds: "still here", with the judge's breathing drawn live.
3. The judge walks away. Within seconds Ripple releases the room: lights fade, the air-con louvre closes, and a counter starts adding the energy not wasted.
4. One honest number from our own log: how many hours our hacking room was cooled while empty.

## Proven so far (2:05pm Saturday)

- The Arduino core on our laptops (4.0.0) has CSI switched on. `ripple/firmware/ripple_node` compiles and runs on the board.
- One board alone already receives about 60 CSI frames a second from the venue's own access point, and sends its own 100 beacons a second.
- Not yet proven: detection quality with a person between two boards, the still-person hold, breathing rate. These are being built and tested now.

## What everyone does now

| Who | Now |
|---|---|
| Joash (with Claude) | Firmware, detection, laptop app. Flashes every board. |
| Ethan | 1. Bring the other boards to Joash's laptop to be flashed (5 minutes each). 2. Ask the organisers for: 4 or more RGB LEDs, 220 ohm resistors, 1 micro servo, and two phone chargers or power banks for the boards that run on their own. 3. FabLab before 5:30pm: cut the stands and the edge-lit "room" from the files in `ripple/cad/` (ready by about 2:45pm). |
| Zhen Xun, Kee Wei | Sunday 1pm booth, as before. |

## Folders

- `firmware/ripple_node/`: the one sketch every board runs.
- `app/`: the laptop program (reads the board over USB, detects, shows the screen).
- `tools/`: `probe.py` (what is the board hearing?) and `record.py` (save a session for replay).
- `recordings/`: saved sessions. The app can replay them with no board attached.
- `docs/`: evidence with sources (`evidence.md`), prior art and twists (`novelty-scan.md`), radio notes.
- `cad/`: laser-cut files.

## Flash a board

Plug it into the UART port, close anything reading the port, then:

```
arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 ripple/firmware/ripple_node
python ripple/tools/probe.py COM4 5
```

The serial speed is 921600. Type `help` for commands.

## Honest limits (say them before a judge asks)

- A radar presence sensor costing a few dollars also detects still people. Ripple's case is that the Wi-Fi radio is already in the room and needs no new part and no line of sight.
- Open-source Wi-Fi motion sensing exists (ESPectre, esp-csi). It loses a person who sits still. Holding the still person, and closing the loop to the room's energy, is our work.
- Breathing detection is fragile when other people move nearby. If it is not solid by the freeze, the still-person hold falls back to the radio "shadow" a body leaves, which is steadier.
