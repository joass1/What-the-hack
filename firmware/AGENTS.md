# Firmware: window fins on an ESP32-S3

You write the code. Ethan does the wiring and you cannot see it. He is new to hardware: use plain words, change one thing at a time, and when something physical needs checking, say exactly what to look at. Remind him to unplug both USB cables before he moves a wire.

## Board and tools
- Board: ESP32-S3-DevKitC-1 v1.1 (module N16R8) on its UART micro-USB port. COM4, 115200 baud.
- Arduino core: esp32 4.0.0, released 19 Nov 2026. It is newer than most tutorials and probably newer than what you remember. Read the installed examples and headers first and copy their calls:
  - `C:/Users/ethan/AppData/Local/Arduino15/packages/esp32/hardware/esp32/4.0.0/libraries/ESP32/examples` (AnalogOut/ledcWrite_RGB, AnalogRead, GPIO/BlinkRGB, ResetReason)
  - `C:/Users/ethan/AppData/Local/Arduino15/packages/esp32/hardware/esp32/4.0.0/cores/esp32` (esp32-hal-ledc.h, esp32-hal-adc.h, esp32-hal-rgb-led.h)
- Compile after every change: `arduino-cli compile --fqbn esp32:esp32:esp32s3 <sketch folder>`
- Upload only after Ethan confirms the laptop app and every serial monitor are closed (one program owns COM4): `arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM4 <sketch folder>`
- Starting point: if it still exists (it is in a temp folder), copy `C:\Users\ethan\AppData\Local\Temp\claude\28fd1c197c95d052\dd86d4b8-dea1-44b4-9506-2d0e4c7ec595\scratchpad\fins_contract_check\fins_contract_check.ino` into this folder. It compiled on this core on 28 Nov 2026, already follows the pins and contract below, and has never run on a board.

## Calls to use
- Servo: `ledcAttach(pin, 50, 14)` once per pin, then `ledcWrite(pin, duty)`. duty = microseconds x 16384 / 20000: 1000 us = 819, 1500 us = 1229, 2000 us = 1638. Never go outside 500 to 2400 us, or past a fin's trimmed shut and open values.
- Light: `analogReadResolution(12)`, `analogSetPinAttenuation(pin, ADC_11db)`, `analogRead(pin)` (0 to 4095). Average 16 reads.
- On-board light: `rgbLedWrite(38, r, g, b)`, with the pin written as 38.
- Restart reason: `esp_reset_reason()` from `esp_system.h` (1 = power-on, 9 = power dip).
- Saved settings: `Preferences`. Timing: `millis()`.

## Never
- ESP32Servo or any other servo library: it does not compile on this core.
- `ledcSetup` and `ledcAttachPin`: removed from this core. `neopixelWrite`: deprecated.
- `RGB_BUILTIN` or `LED_BUILTIN`: this board definition points them at GPIO48, but this board's light is on GPIO38.
- A blocking delay longer than 20 ms in `loop()`, or a blocking serial read (`readStringUntil`, `parseInt`). Delays in `setup()` are fine.
- Wi-Fi, Bluetooth, a new library, or a pin not listed below, without asking Ethan. GPIO0, 3, 19, 20, 35, 36, 37, 43, 44, 45 and 46 are off limits.
- Features that were cut: DHT11, a set-point servo, status colours, a second button, extra commands, switching servo pulses off when a fin is still.

## Pins (fixed)
- Light sensors, zones 1 to 4: GPIO4, 5, 6, 7 (modules powered from 3V3).
- Fin servos, zones 1 to 4: GPIO11, 12, 13, 14. Servo power comes from a second board on its own breadboard; only signal and ground wires reach this board.
- Button (ORDINARY WINDOW): GPIO16, `INPUT_PULLUP`. Read its resting level in `setup()`; "held" means different from resting.
- Zones run left to right as the judge sees the model. A constant near the top lists which zones have a servo fitted: start with zone 1 only (the test bay). An unfitted zone reports state `off`.

## Serial contract (the laptop app depends on it; change it only if Ethan and Joash both agree)
Print one line every 200 ms:

`{"t":51234,"light":[52,47,91,8],"raw":[2100,1930,3650,410],"fin":[60,55,20,0],"mode":["occ","occ","occ","empty"],"state":["in","in","move","shut"],"lo":35,"hi":65,"btn":0}`

- `light`: 0 to 100 from that zone's stored dark and bright readings; it must work whichever way the sensor reads. `raw`: 0 to 4095. `fin`: 0 shut to 100 open, mapped onto that servo's trimmed pulses. `btn`: 1 while held.
- `state`: `in`, `move`, `low` (fully open, still too dark), `high` (fully shut, still too bright), `shut`, `man`, `open` (button held), `off`.
- Events: `{"ev":"boot","fw":"fins-1","reason":1}` once at start; `{"ev":"ack","cmd":"..."}` or `{"ev":"err","cmd":"..."}` after every command.

Commands, lower case, each ending in a newline:
- `mode <1-4|all> <occ|empty|man>`
- `fin <1-4|all> <0-100>` (also sets man)
- `cal dark` (every zone's current reading becomes 0)
- `cal bright <n>` (zone n's current reading becomes 100)
- `trim <n> <shut_us> <open_us>` (shut may be the larger number if the servo turns the other way)
- `band <lo> <hi>`
- `save` (calibration, trim and band survive power-off)

## Behaviour
- Every zone starts in `occ`, so the fins work with no laptop.
- Handle one zone every 75 ms in turn: each fin decides every 300 ms and no two servos step in the same instant.
- `occ`: decide on the fresh 16-sample average, with no smoothing. Above `hi` close, below `lo` open, inside do nothing. Step 5 when more than 15 outside the band, otherwise 2. When the direction changes, wait 600 ms before the first step. No "freeze after several reversals" rule. The band starts at 35 to 65; all of these are starting values to tune with Ethan on one bay.
- `empty`: go to 0 in steps of 10. `man`: go to the commanded value in steps of 10 and stay.
- Button held: every fitted fin goes to 100 at once. Released: back to its mode.
- A zone in `empty` returns to `occ` when no `mode` command has arrived for 10 seconds.
- Keep the servo pulses on all the time.

## Bring-up order (prove each step before the next)
1. Nothing wired: JSON lines appear five times a second.
2. One light sensor on GPIO4: `raw` changes when it is covered or lit.
3. One servo on GPIO11, powered from the second board: `fin 1 0`, `fin 1 100`, then `trim`. No new boot line should appear; reason 9 means the power dipped.
4. One closed loop with the torch. Tune it here.
5. More zones, then `cal dark`, `cal bright n`, `save`.

