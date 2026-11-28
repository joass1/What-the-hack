# Ripple model room: wiring and bring-up

Board: **ESP32-S3-DevKitC-1 (N16R8)**. Pin numbers below are the numbers printed next to the
header pins on the board (for example "4" means GPIO4). `3V3` and `5V` are the power pins, and `G` is ground (GND).

## Before you touch any wire

1. **Unplug the USB cable before you move, add or remove any wire.** Plug it back in when you're done.
2. **3V3 vs 5V:** only the **servos** and the **relay's `+` pin** go to **5V**. Everything else goes to **3V3**.
   The ESP32 pins are 3.3 V only. If you power a sensor's `+` from 5V, it can push 5 V into a GPIO and damage the chip.
3. All the grounds (`−`, `G`, `GND`, the servo's brown wire) connect together on the board's `G` pins. Use the
   breadboard's blue (−) rail as one shared ground.
4. **Every bare LED needs a 220 Ω resistor in series**: GPIO → 220 Ω → LED long leg (+), short leg (−) → G.
5. Use the USB-C port marked **COM** (the UART port) for the Serial Monitor. The port marked **USB** only shows serial output if
   "USB CDC On Boot" is enabled.

## Wiring table

| Part | Module pin (as printed) | Goes to board pin | Power |
|---|---|---|---|
| **Louvre servo** (SG90, air-con flap) | brown | `G` | |
| | red | `5V` | **5V** |
| | orange / yellow (signal) | `11` | |
| **Gauge servo** (SG90, needle) | brown | `G` | |
| | red | `5V` | **5V** |
| | orange / yellow (signal) | `12` | |
| **Room light** (KY-016 RGB, all modules in parallel) | `R` | `4` | |
| | `G` | `5` | |
| | `B` | `6` | |
| | `−` | `G` | |
| **PIR lamp** (bare LED) | long leg (+) via **220 Ω** | `17` | |
| | short leg (−) | `G` | |
| **Ripple lamp** (bare LED) | long leg (+) via **220 Ω** | `18` | |
| | short leg (−) | `G` | |
| **Relay** (KY-019) | `S` | `21` | |
| | `+` | `5V` | **5V** |
| | `−` | `G` | |
| **Passive buzzer** (KY-006) | `S` | `14` | |
| | middle pin | not connected | |
| | `−` | `G` | |
| **Rotary encoder** (KY-040) | `CLK` | `8` | |
| | `DT` | `9` | |
| | `SW` | `10` | |
| | `+` | `3V3` | **3V3, not 5V** |
| | `GND` | `G` | |
| **Temp/humidity** (DHT11 module) | `S` (data) | `1` | |
| | `+` (middle) | `3V3` | 3V3 |
| | `−` | `G` | |
| **Light sensor** (KY-018 photoresistor) | `S` | `2` | |
| | `+` (middle) | `3V3` | 3V3 |
| | `−` | `G` | |
| On-board RGB LED | (built in) | GPIO38 | nothing to wire |

Do not use these pins for anything: `0`, `3`, `19`, `20`, `35`, `36`, `37`, `43` (TX), `44` (RX), `45`, `46`.

### Notes per part

- **KY-016 RGB modules:** look at the three small resistor pads on the module. If the resistors are **missing (empty pads)**,
  add a **220 Ω resistor in each of the R, G and B wires, one set per module**. Don't share one resistor between modules.
  If the module already has resistors, wire it directly. Don't put more than **3 modules on one colour pin**. More than that needs a transistor.
- **Bare LEDs:** the long leg is +. If an LED doesn't light up, it's probably in backwards. Turn it around (it won't be damaged).
- **Servos:** with the 3-pin plug, brown is GND, red is 5V and orange is signal. Fit the horn, flap or needle only **after** the
  servo has moved to its rest position (see the bring-up steps below).
- **Relay:** on the other side of the relay, use the `COM` and `NO` screw terminals to switch a **low-voltage load only**
  (a 5 V fan or an LED strip). Never connect mains.
- **Encoder:** the KY-040 has pull-up resistors on CLK and DT, wired to its `+` pin. Because of that, `+` **must** go to 3V3.

## Upload and open the monitor

1. Open the `room_test` folder in the Arduino IDE. Choose board **ESP32S3 Dev Module** and the COM port.
2. Upload, then open **Serial Monitor** at **115200** baud with line ending **Newline**.
3. You should see `# Ripple room_test ready` and the help text. After that, one line arrives every second, like this:
   `{"temp":null,"hum":null,"light":1830,"enc":0,"btn":0,"long":0,"presence":"empty","room":0,...,"faults":0}`
   `"faults":0` means every PWM output started up OK. `temp`/`hum` stay `null` until the DHT11 gives its first good reading.

Each command you type gets an `{"ok":"..."}` reply, or `{"error":"..."}` if it wasn't understood.

## Bring-up order (one part at a time, with USB unplugged while you wire each one)

| # | Connect | Type | Correct behaviour |
|---|---|---|---|
| 0 | nothing | `still` | On-board RGB LED fades in to a dim warm white and slowly breathes. `empty` fades it out. |
| 1 | Ripple + PIR lamps | `room 1` / `room 0` | Ripple lamp on / off. |
| | | `pir 1`, `wrong 1`, `wrong 0`, `pir 0` | PIR lamp on, then a fast blink (4 times a second), then on steadily again, then off. |
| 2 | Room light (KY-016) | `moving` | Panel fades up to warm white over about 0.4 s. |
| | | `still` | Warm white that gently swells and dims about every 4 s. `bpm 30` makes it about every 2 s, `bpm 0` goes back to 4 s. |
| | | `unknown` | A dim blue glow that pulses every 2 s. |
| | | `empty` | Fades out to dark. |
| | | `test` | The first 3 s show red, green, blue, then white. If two colours are swapped, swap those two wires. If nothing lights up at all but the module is common-anode, set `LIGHT_INVERT = true` in `room_io.h`. |
| 3 | Buzzer | `room 1` / `room 0` | A rising two-note chirp when the room switches on, a falling one when it switches off. |
| | | `mute 1` / `mute 0` | Silent / sound back on. |
| 4 | Relay | `room 1` / `room 0` | You hear a click and the relay's LED lights up / click and the LED goes off. If it works backwards, set `RELAY_ACTIVE_HIGH = false`. |
| 5 | Louvre servo | `room 0`, then `room 1` | `room 0` sends it to closed. **Fit the flap now, in the closed position.** `room 1` swings the flap open smoothly (about 0.75 s). |
| 6 | Gauge servo | `ripple 0` | The needle goes to the zero end. **Fit the needle now, pointing at 0.** |
| | | `ripple 100`, `ripple 50` | It swings about 140° to full scale, then to the middle. |
| 7 | Encoder | turn the knob | You get `{"event":"enc","steps":1,...}` for each click. Clockwise gives positive numbers, and the gauge needle moves 5% per click. If the direction is wrong, set `ENCODER_REVERSE = true` (or swap CLK/DT). |
| | | press | `{"event":"btn",...}` and a short tick sound. |
| | | hold for 1.5 s | `{"event":"long",...}` and the self-test starts. |
| 8 | DHT11 | wait 3 s | `temp`/`hum` show numbers (for example `26.0` / `60.0`). Breathe on the sensor and `hum` should go up within a few seconds. If they stay `null`, check that S goes to pin 1 and + goes to 3V3. |
| 9 | Light sensor | cover it with a finger | `light` changes by a few hundred or more. Which way it moves depends on the module. Any clear change is fine. |
| 10 | everything | `test` | In about 11 s it runs red, green, blue, white, PIR lamp, Ripple lamp, relay click, flap open, flap close, needle sweep up and back, then a 4-note beep. After that, everything goes back to the last command. |

## Electrical caveats (read before the demo)

- **Servo power:** each SG90 draws about 100–250 mA while moving and up to about 650 mA if it gets blocked. Two servos plus the relay coil (about 75 mA)
  running from a laptop's USB 5V can make the voltage dip, and the board will **reset**. Common signs are the board rebooting
  during `test` or when the flap moves. To fix it, put a 470–1000 µF capacitor across the servo 5V and G wires (long leg to 5V), or power the servos
  from a separate 5V supply such as a USB power bank, with its GND **joined to the board's G**.
- **LED current:** keep each GPIO under about 20 mA. With 220 Ω at 3.3 V, a red LED draws about 6 mA. Green and blue draw only about 1–2 mA, because
  their forward voltage is close to 3.3 V. That's why green and blue look dimmer and the warm-white mix is tuned in `room_io.h` (`WARM_R/G/B`).
  For more than 3 modules per colour, drive them through a transistor.
- **Relay at 3.3 V:** the KY-019 has a transistor on its input. A 3.3 V signal on `S` normally switches it fine, as long as `+` is on 5V.
  Some other relay boards use an optocoupler and are active-low. On those, a 3.3 V HIGH may not switch the relay fully off. If yours behaves like that,
  set `RELAY_ACTIVE_HIGH = false`. If it still won't release, the module needs a 5 V logic signal.
- **Buzzer:** the KY-006 is driven directly from the pin, so it's fairly quiet. That's normal.

## Rival sensors (the head-to-head)

These are only read by the real firmware (`ripple_node` in the `room` role), not by `room_test`. Three ordinary kit sensors each try to answer "is someone here?", and each has its own lamp. A lamp lights when its sensor is triggered and goes dark after the timeout set by the knob. A still, quiet person a metre away triggers none of them, while the Ripple lamp stays on.

| Part | Module pin (as printed) | Goes to board pin | Power |
|---|---|---|---|
| **SOUND**: microphone module (Bigsound KY-037 or Small sound KY-038) | `D0` | `7` | |
| | `+` | `3V3` | 3V3 |
| | `G` | `G` | |
| | `A0` | not connected | |
| **SHAKE**: shock module (KY-002) or tap module (KY-031), taped to the desk or chair | `S` | `15` | |
| | `+` (middle) | `3V3` | 3V3 |
| | `−` | `G` | |
| **NEAR**: infrared proximity module ("Avoid", KY-032) | `OUT` | `16` | |
| | `+` | `3V3` | 3V3 |
| | `GND` | `G` | |
| | `EN` | leave the jumper on | |
| **SOUND lamp** (bare LED) | long leg (+) via **220 Ω** | `13` | |
| **SHAKE lamp** (bare LED) | long leg (+) via **220 Ω** | `40` | |
| **NEAR lamp** (bare LED) | long leg (+) via **220 Ω** | `41` | |
| | every lamp's short leg (−) | `G` | |

The five lamps on the panel, left to right: MOTION (pin 17), SOUND (13), SHAKE (40), NEAR (41), RIPPLE (18).

Setting them up:
- **SOUND:** turn the small blue screw on the module until its own little light is just off in a quiet room, then clap. The lamp should light.
- **NEAR:** the two clear screws set range and frequency. Hold a hand 10 cm in front and adjust until the module's light comes on, and goes off when the hand is taken away.
- The firmware takes each sensor's resting level when the board powers on, so keep hands away and stay quiet for the first two seconds.
- Each trigger prints a line such as `{"ev":"rival","name":"sound"}` on the room board's serial port (921600 baud), which is the quickest way to check the wiring.
