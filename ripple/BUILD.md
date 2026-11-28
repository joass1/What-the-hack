# Building Ripple: boards, wiring, running

Three boards, one sketch. Each board is told its job once and remembers it.

| Board | Job | Where it sits | Power |
|---|---|---|---|
| **Beacon** | Sends 100 tiny packets a second | On a stand at one side of the "room" | Phone charger or power bank |
| **Sensor** | Reads how each packet was bent by the room and decides: empty, still or moving | On a stand 1.2 to 1.5 m from the beacon, same height | Laptop USB (so the screen can show it), or a charger |
| **Room** | The model room: louvre servo, needle servo, lights, relay, buzzer, knob, temperature and light sensors | Inside the laser-cut model | Laptop USB or a charger |

The fourth board is a spare. Flash it as a second beacon so a dead board costs one minute.

## 1. Flash a board and give it its job

Plug the board into its **UART** port. Close anything that is reading that port (the laptop app holds COM4 while it runs).

```
arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM5 ripple/firmware/ripple_node
python ripple/tools/probe.py COM5 3 "role beacon" save id
```

Use `role sensor` or `role room` for the other two. The last line printed should show the role you set. Ignore the "signature expired" lines from arduino-cli.

What the small light on each board means: dim blue, no verdict yet. Dim green, room empty. Amber, someone still. Bright warm white, someone moving. Purple blinking, learning the empty room.

## 2. Place the beacon and the sensor

- 1.2 to 1.5 m apart, at the same height, antenna end (the metal can) up, nothing between them.
- The person being sensed stands or sits **on the line between them**, or within a forearm's length of it.
- Keep presenters at least 1 m off that line. Their movement shows up too.
- Stick tape on the table where each stand goes. Moving a board by a hand's width changes the picture, and the empty room then has to be learned again.

## 3. Wire the room board

Follow `firmware/room_test/WIRING.md` exactly, one part at a time, **USB unplugged while you move wires**.

Bring-up order (prove each before adding the next), using the test sketch:

```
arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM6 ripple/firmware/room_test
```

Open a serial monitor at **115200** and type `help`. Then: `test` sweeps every output. `moving`, `still`, `empty` show the three looks. `ripple 80` swings the needle. Turn the knob and press it: a line should print each time.

When everything works, flash the real firmware onto the same board and run `role room` then `save` (step 1). Its serial speed is 921600.

Servo power: two servos and the relay from a laptop USB port can dip the voltage and restart the board. If the board restarts when a servo moves, power the servos' red wires from a second board's `5V` pin (that board on a phone charger), and join the two boards' `G` pins.

## 4. Run the laptop screen

```
cd ripple/app
pip install -r requirements.txt        # first time only
python -m ripple.server --port COM4    # COM4 = the sensor board
```

Open http://localhost:8000 . No board to hand? `python -m ripple.server --sim` shows simulated data (the page says so), and `--replay ../recordings/<file>.rpl` plays back a saved session.

## 5. Use it

1. **Teach the empty room.** Everyone steps off the line. Press **C** on the laptop, or hold the knob on the room model for two seconds. It takes 10 seconds. Do this again whenever a board or a big object has moved.
2. Step in: the verdict changes to MOVING, the model's lights come on, the louvre opens, the needle swings.
3. Stand still: the verdict changes to STILL HERE. The "motion sensor" lamp counts down and goes out. The Ripple lamp stays on.
4. Step out: a few seconds later the room is released. The relay clicks, the lights fade, the louvre closes, the ledger starts counting.
5. **The knob** sets how patient the pretend motion sensor is (5 seconds to 30 minutes). Set it short for the demo and say out loud that real ones are set to 15 to 30 minutes.
6. Close the laptop lid. The boards carry on: the decision is made on the sensor board, not on the laptop.

## 6. When something is wrong

| What you see | Likely cause | Fix |
|---|---|---|
| Screen says BOARD NOT CONNECTED | Wrong COM port, or another program holds it | Close serial monitors. Check the port with `arduino-cli board list`. |
| Verdict stuck on "—" | The sensor hears no beacon | Is the beacon powered? Run `python ripple/tools/probe.py COM4 3` and look for `"role":"beacon"` in the `peers` list. Both boards must be on the same channel (`ch 11`). |
| Says STILL HERE with nobody there | The empty room it learned no longer matches (a board or chair moved, or the crowd changed) | Step off the line and teach it again. |
| Flickers to MOVING when people walk past | They are too close to the line | Move the stands closer together, or turn the stands so the line runs away from the aisle. |
| Room board restarts when a servo moves | USB power dip | See "Servo power" above. |
| Upload fails at "Connecting…" | Board not in download mode | Hold BOOT, tap RESET, release BOOT, upload again. |
