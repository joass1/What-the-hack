# ir_test: teach the board a remote button, then replay it

This sketch checks the infrared parts before they go into `ripple_node`.
You point an appliance's own remote at the board, press its OFF button once,
and the board remembers that exact signal (also after power-off). Later the
board sends the same signal to switch the appliance off.

The board only ever sends what you taught it. It never tries codes for other brands.

## Parts

- ESP32-S3-DevKitC-1
- KY-022 infrared receiver module (the one with the black dome-shaped sensor)
- KY-005 infrared LED module (the one with a clear or blue LED)
- 6 jumper wires
- Maybe a 100 ohm resistor (see "Is there a resistor?" below)

## Wiring (six wires)

Read the tiny labels printed on each module next to its pins.

### KY-022 receiver

| KY-022 pin | Goes to board pin |
|---|---|
| `S` (signal) | **GPIO42** |
| middle pin (`+`) | **3V3** (not 5V) |
| `-` | **GND** |

### KY-005 LED

| KY-005 pin | Goes to board pin |
|---|---|
| `S` (signal) | **GPIO47** |
| middle pin | **leave it unconnected** (see below) |
| `-` | **GND** |

The third wire for the KY-005 is the second GND. Both modules share the board's ground.

**How to tell what the KY-005 middle pin is.** Turn the module over and look at
the copper tracks. On many KY-005 boards the middle pin has no track at all,
so it does nothing. On others it is marked `+` and is joined to the LED.
To check, set a multimeter to continuity (beep) mode and touch the middle pin
and each LED leg. No beep means the pin is unused. A beep means it is a `+`
pin. **In both cases leave it unconnected.** This sketch drives the LED from
`S` alone. Wiring `+` to 3V3 could leave the LED on all the time or fight the
GPIO.

**Is there a resistor?** Touch the meter probes to `S` and the LED's long leg.
If it beeps (a direct wire, 0 ohm), the module has no current-limiting
resistor. Put a 100 ohm resistor between GPIO47 and `S`. If there is a small
resistor on the board in that path, you don't need another one.

## Bring-up steps

1. Wire everything as above, plug in the USB port marked **COM** (the UART
   one), then compile and upload `ir_test`.
2. Open the Serial Monitor at **115200** baud with line ending "Newline".
   You should see a line like `{"ev":"ir","what":"boot","off":0,"on":0}`.
   Type `help` to list the commands.
3. **Learn the OFF button.** Type `learn off` (or hold the BOOT button for
   1.5 s until the LED turns steady blue, then let go). The LED pulses blue
   for up to 10 seconds. Hold the remote 5 to 30 cm from the black dome and
   **tap** its OFF (or power) button once. Don't hold the button down.
   You should see:
   `{"ev":"ir","what":"learned","slot":"off","len":292,"saved":true}`
   and a green flash. `len` is how many pulse and gap lengths were recorded:
   a TV remote is usually about 67, an air-conditioner usually 200 to 600.
   Red flash with `learn_timeout` means it heard nothing usable. Try again
   closer, and out of direct sunlight.
4. **Check it.** Type `status`. `"off":292,"off_saved":true` means the code
   is in flash and survives unplugging. `dump off` prints the raw lengths
   (in microseconds) as one comma-separated line, if you want to inspect them.
5. **See the LED work.** Infrared is invisible to your eyes, but most phone
   cameras can see it. iPhone rear cameras often filter it out, so use the
   front (selfie) camera. Point the camera at the KY-005 LED and type
   `send off` (or tap BOOT). The LED should blink violet-white on the phone
   screen for a moment, the board's RGB LED flashes white, and you get
   `{"ev":"ir","what":"sent","slot":"off","len":292,"saved":true}`.
6. **Switch the appliance off.** Aim the KY-005 LED straight at the
   appliance's IR window from **within 1 metre** and type `send off`.
7. Optional: `learn on` (or hold BOOT 4 s until the LED is steady cyan, then
   release) to teach the ON button too, then test it with `send on`.
   `clear off` / `clear on` forget a slot.

### Command list

| Command | What it does |
|---|---|
| `learn off`, `learn on` | open a 10 s window to learn that button |
| `send off`, `send on` | replay the stored code once |
| `clear off`, `clear on` | forget the stored code (RAM and flash) |
| `status` | stored lengths, whether saved in flash, learning or not |
| `dump off`, `dump on` | print the stored durations as one comma-separated line |
| `help` | list the commands |

BOOT button: tap = send OFF, hold 1.5 s = learn OFF, hold 4 s = learn ON.
The action happens when you release it.

LED: blue pulsing = learning, green = learned, red = timeout or nothing stored,
white = sent.

## Toggle remotes and air-conditioner remotes

- **Toggle-type remote** (common on fans, TVs, projectors). There is one power
  button, and it sends the *same* signal every time. The appliance flips
  between on and off. Replaying it switches the appliance off only if it was
  on. If it was already off, replaying turns it **on**. For these, learn only
  the `off` slot, and make sure the room logic only sends it when the
  appliance is known to be on.
- **Air-conditioner remote.** The remote keeps the whole state (power, mode,
  temperature, fan) and every button press sends a long frame with *all* of
  it. The frame from the OFF button means "be off", so sending it twice is
  harmless. Learn OFF on the `off` slot. If you also learn `on`, it brings
  back the mode and temperature that were set on the remote when you
  learned it.

## Honest limits

- **Range about 1 m** with a bare LED driven from a GPIO pin. Real remotes
  use a transistor and more current. Aim straight at the appliance.
- **Line of sight only.** Infrared doesn't pass through walls, cupboards or
  people. Some reflection off a white wall can work, but don't rely on it.
- **No learning in direct sunlight.** Sunlight contains a lot of infrared and
  blinds the receiver. Learn indoors, away from windows and halogen lamps.
- **Tap, don't hold.** Holding a remote button makes many remotes send repeat
  codes, which get recorded too (up to 1.5 s worth).
- Remotes that use an unusual carrier (not 36 to 40 kHz) cannot be learned
  with this receiver. The board always transmits at 38 kHz, which most
  appliances accept.
- A few protocols (for example Philips RC5/RC6) flip a "toggle bit" on every
  press. Replaying one recorded frame twice in a row may be treated as one
  long press.
