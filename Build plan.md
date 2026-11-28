# Build plan: Chameleon with eyes

**Stay with this idea and ask for servos now:** a hand sketch is enough. The pins and data lines below compile on the installed board software; nothing has run on hardware. "(nv)" = not verified.

## 1. What we are building

A 38 cm cardboard building with four windows. Behind each is a closed white room with a light sensor; in front, a blade on a servo (a small motor that turns to a set angle) shuts like an eyelid to keep the room's light in a comfort band. The webcam watches one taped spot, the "east wing", where an AI vision model counts people and jackets. Empty: its fins shut. Jackets: the screen proposes +1 °C on the air-con set-point and a person approves.

**Demo in one sentence:** a judge sweeps a phone torch across the windows and each squints differently; a helper leaves and the east wing shuts; she returns in a jacket and the judge approves 24 to 25 °C.

## 2. Requests to make right now

- **Organisers: 5 micro servos** (SG90 size, 180-degree positional, with arms and screws): 4 window fins plus 1 spare, because a first-timer will strip or glue one. Show a hand sketch (a box, four windows, a servo under each) and quote the slide listing a servo per hackpack. Get one this minute if five take time; with 2 or 3, build that many fins. Also a hot glue gun and 5 sticks.
- **FabLab (shuts 5:30pm):** 0.7 m² of cardboard, penknife, steel ruler, small screwdriver, masking and black tape, white paper, a stiff 45×30 cm offcut.
- **Teammates:** phone charger (1 A or more) with micro-USB cable; a bright, bulky jacket; all 4 light sensor modules.
- **Ethan, before lunch:** the AI key (Claude API; the Console link can't be undone), kept in environment variable `ANTHROPIC_API_KEY`, not OneDrive; yes or no to `pip install pyserial anthropic`.

## 3. The model

Cardboard only. The `cad/` servo holder isn't needed: the servo is glued into a hole by its tabs. Sizes in mm.

- **Parts:** front wall 380×130; room floor 380×60; back strip 380×55; lift-off lid 380×80 (overhangs the front); 2 end walls 60×130; 3 dividers 60×55; 6 blades 57×67; base 420×297.
- **Layout:** the wall's bottom 75 is blank (servos, parked blades). Four closed, white-lined rooms sit above; below the floor the back stays open for wires.
- **Windows:** 35 wide, 40 tall, bottoms 75 up, left edges 38, 128, 218, 308 from the wall's left end.
- **Servo hole:** trace the real servo (about 23×12.5, nv), long side level, shaft at its left end, 7 left of the window's left edge and 12 below its bottom.
- **Blade:** screw hole 7 in from the bottom-left corner. Shut is upright over the window; open is swung 90° clockwise, below it.
- **Rim:** card strips round the window's top and sides, 2 shallower than the wall-to-blade gap, to seal a shut blade.
- **Sensor:** through the back strip near the ceiling, bent to face **down at the white floor**, a tape visor hiding the window from it.
- **Sun spots:** marks 10 cm in front of each window; further away the torch floods all four.

**Assembly**
1. Measure the servo, test its hole in scrap, draw a paper template of one bay (90×130).
2. Build a **test bay** wired as zone 1: front piece, closed white room, sensor. Run gate 2.
3. Off the servo, glue its arm along the blade's left edge. Send `fin 1 50`, press the blade on tilted 45°, screw it, find shut and open with `trim`.
4. Trace the template four times; build the box. Fit bays 2 and 3 first (one per wing), then 1 and 4. The test bay stays the spare.
5. Tape every plug, label every wire, black-tape leaky seams.

## 4. The wiring

Board A is on COM4. These pins are on its left edge; read the printed labels, don't count.

|Board A pin|Goes to|
|---|---|
|3V3|red rail, then "+" (middle pin) of each light sensor and the button|
|G|blue rail, then "−" of each sensor and the button; two wires to the servo breadboard's blue rail|
|GPIO4, 5, 6, 7|"S" of light sensors 1–4|
|GPIO11, 12, 13, 14|orange wire of fin servos 1–4|
|GPIO16|"S" of the push button (ORDINARY WINDOW)|

**Servo power rule.** Servos never take power from board A. A second breadboard holds only board B (a spare board on the phone charger): B's 5V pin to the red rail, B's G to the blue rail, each servo's red wire on red, brown on blue. Only the orange signal wires and two ground wires cross to board A; no 5 V wire ever does. Unplug both USB cables before moving a wire.

## 5. The data protocol

115200 baud, one line at a time.

**Board to laptop, every 200 ms:**

`{"t":51234,"light":[52,47,91,8],"raw":[2100,1930,3650,410],"fin":[60,55,20,0],"mode":["occ","occ","occ","empty"],"state":["in","in","move","shut"],"lo":35,"hi":65,"btn":0}`

- Lists are zones 1–4, left to right as the judge sees them: 1–2 west wing (always occupied), 3–4 east wing (camera).
- `light`: 0–100 on the board's scale. `raw`: sensor, 0–4095. `fin`: 0 shut, 100 open. `btn`: 1 while held.
- `state`: in, move, low, high, shut, man, open, off.
- Event lines: `{"ev":"boot","fw":"fins-1","reason":1}` (9 = power dip), `{"ev":"ack","cmd":"mode 3 empty"}`, `{"ev":"err","cmd":"..."}`. The laptop skips anything that isn't JSON.

**Laptop to board:**

|Command|Effect|
|---|---|
|`mode <1-4 or all> <occ, empty or man>`|occ holds the band, empty shuts, man stays put|
|`fin <1-4 or all> <0-100>`|go there and stay (man)|
|`cal dark`|readings now become 0 (fins shut, torch off)|
|`cal bright <n>`|zone n's reading becomes 100 (fin open, torch on its sun spot)|
|`trim <n> <shut> <open>`|servo end positions in microseconds (start 1000, 2000)|
|`band <lo> <hi>`|comfort band|
|`save`|keep calibration, trim and band after power-off|

**Rules.** The board owns the scale and band; the laptop only displays them. Zones start in `occ`, so the fins work with no laptop. The laptop re-sends `mode n empty` every 2 s; after 10 s without one the board reopens that zone. Holding the button opens every fin.

Compiled today (never run): `firmware/fins_contract_check/fins_contract_check.ino`

## 6. Who does what

|Ethan (board, model)|Joash (laptop)|
|---|---|
|Requests; `firmware/` with its agent instructions; upload the compiled sketch to board A, then grow it|Check Python and Flask; `app/` with its agent instructions; a fake board first|
|Test bay, light test, Campus Centre check|The page: four light bars with the band, fin positions, one large sentence, set-point card, a box for typed commands|
|Servo breadboard, first servo, one loop holding the light; film it|Rule table and keys (**2** east wing empty/occupied, **J** jacket, **A** approve, **D** decline, **Space** look, **R** reset): the whole no-camera demo|
|Bays 2 and 3, then 1 and 4|Cut the box while the agent adds the three-reading panel|
|Button, calibrate, `save`|Zip `app` to Ethan's laptop (the demo laptop); on COM4, key 2 must shut a real fin|
||Camera last: Space sends one photo, cropped to its right-hand 40%, to `claude-opus-5-5`, which returns people, jackets, unsure; the rule table decides|

## 7. Timeline and gates

Lunch 12–1, dinner 6–7.

|Time|Ethan|Joash|
|---|---|---|
|11:45–12:00|Sketch uploaded, JSON printing|Laptop check; agent starts|
|1:00–1:45|Test bay, light test|Page on fake board; one photo through the AI key|
|1:45–2:05|Campus Centre check|Rules, keys|
|2:05–3:30|First servo, one loop|Box from 2:30|
|3:30–5:30|Bays 2, 3, then 1, 4; button|App on demo laptop, then camera|
|5:30–6:00|Rough full run, filmed|Camera stops 6:00|
|7:00–9:00|Section 9||

|Gate|Check|If it fails|
|---|---|---|
|1. 1:00pm|A servo and glue in hand; JSON printing; sections 4–5 agreed|Go to the desk. None by 3pm: draw fins on screen from live sensors; the jacket half leads|
|2. 1:45pm|Test-bay `raw`, blade open: hall light and torch at 10 cm differ by 500+, neither within 200 of 0 or 4095. Blade shut, torch at 45°: bottom fifth of that range|Paper over the sensor, smaller window, deeper rim or a paper tube on the torch; retest by 2:15|
|3. 2:05pm|The same 500+ gap at the Campus Centre|Add a three-sided card hood|
|4. 3:00pm (hard stop 3:30)|One bay holds the band against the torch from power-on: 20 sweeps, no `boot` line, filmed|Two bays only (2, 3); Joash stops and helps|
|5. 4:00pm|On the demo laptop, key 2 shuts a real fin|Fix it first; past 5pm the page only displays|
|6. 4:45pm|Bays 2 and 3 hold the light in the building|Stop at two; label the others "ordinary window"|
|7. 6:00pm|A Space look counts people right in 10 of 12 photos|Sunday uses keys 2 and J under a CAMERA OFFLINE banner|
|8. 8:50pm|Two run-throughs done; video on three devices|Cut, don't add. Freeze at 9:00|

Camera code starts only after gates 4 and 5 pass.

## 8. What to cut, in order

Already cut: needle servo, DHT11, laser parts, voice, automatic looking.

If behind:
1. Jackets by camera: use the J key under a MANUAL badge.
2. The three-reading panel: read the bars aloud.
3. Fins 1 and 4.
4. The camera: keys 2 and J under the banner.
5. Page control: type `mode 3 empty` into a serial monitor.

Never cut: one bay holding the light against the torch from power-on, no laptop program, filmed.

## 9. Saturday evening

**7:00–7:45, numbers on one card**
- Calibrate: `fin all 0`, `cal dark`, `fin all 100`, torch on each sun spot with `cal bright n`, then `mode all occ`, `save`. Hall light with fins open must read under 30, or add the hood.
- Window 3, torch on its sun spot: ordinary window (button held 4 s), fin managing (4 s after release), fin shut (wing empty). Readings, never percentages.
- Camera: N of 12 test photos right; keep the wrong ones; note cost per look.

**7:45–8:30, two timed run-throughs:** full script, then Wi-Fi off, using the keys.

**8:30–8:50, backup video:** one uncut take under 2 minutes, stopwatch in shot, on both laptops and a phone.

## 10. Sunday morning

- 8:30: glue building, breadboards and boards to the stiff base; tape the USB cable down; shake-test it running.
- 9:00–11:00: re-shoot the video if needed, then the Devpost write-up. **Submit by 11:30am.**
- 1:00pm booth: model left, laptop right, taped cross 1.2 m out inside the crop box, plain backdrop behind. One helper is the occupant, one times and resets. Recalibrate, `save`, full run by 1:20.

## 11. Demo script and limits

**Limits to state first (at 0:30):** four fins and a phone torch, not a facade in the sun. Light stands in for heat; we measured no heat or energy. Readings are sensor units, not lux. No air-con is connected. A six-line rule table decides; a cloud AI only counts people and jackets, when we press a key.

|Time|What happens|
|---|---|
|0:00|Hand the judge the lit phone: "This is the sun. Hold it on any sun spot." Each window squints differently|
|0:50|Judge holds ORDINARY WINDOW: fins open, the reading jumps; release, it falls back|
|1:30|Helper leaves the cross; Space; fins 3 and 4 shut. "It can only do this because the camera said the room is empty"|
|2:20|Helper returns in a jacket; Space; fins reopen; the screen asks "Raise 24 to 25?" Judge presses A. "About 10% of cooling energy per degree is the government's rule of thumb, not ours"|
|3:10|User: a facilities manager whose glass building has motorised blinds; we add per-window sensing and eyes. Never say "first"|
|3:40|Questions: Joash on AI, Ethan on hardware|


## Request list

| Item | Quantity | Ask | Reason |
|---|---|---|---|
| Micro servos, SG90 size, the 180-degree positional kind (not continuous rotation), each with its bag of plastic arms and screws | 5 (get 1 immediately if the rest take time; take a 6th if offered; 2 or 3 still makes a demo) | Organisers' help desk, in person, with a hand sketch (a box, four windows, one servo under each) and the opening slide that lists a servo in every hackpack | Four window fins plus one spare, because a first-timer will strip a gear or glue one solid and it cannot be replaced today. |
| Hot glue gun and glue sticks | 1 gun, about 5 sticks | Organisers (on request); the FabLab if they have none | Fixes servos, blades, sensors and walls so the model survives being carried to the booth. |
| Corrugated cardboard, 3 to 5 mm thick | About 0.7 square metres (two large flattened boxes) | FabLab, before 5:30pm; the hackpack boxes as a last resort | Every wall, the room floor, the lid, six blades and the one-room test bay. |
| Hand tools and consumables: penknife, steel ruler, cutting mat, small cross-head screwdriver, masking tape, black tape, white A4 paper, a thick marker | 1 of each; about 8 sheets of paper | FabLab hand tools; organisers for tape and paper if the FabLab is short | Straight cuts and small holes, the servo arm screws, wire labels, sealing light leaks, white room lining and the cards for the booth. |
| Stiff base board, about 45 x 30 cm (a 5 to 6 mm plywood or MDF offcut) | 1 | FabLab, today before 5:30pm (it shuts at noon on Sunday) | On Sunday morning everything is glued to one rigid base so no wire pulls loose on the walk to the Campus Centre. |
| Phone charger rated 1 A or more, with a micro-USB cable | 1 | Teammates first; organisers if nobody has one | Powers the servos through a second board so servo current never passes through the board running the program; a spare laptop USB port is the fallback. |
| Light sensor (photoresistor) modules | 4, one from each hackpack | Teammates: count them now, and check the two kits handed to the Sunday-only members | One per room, and there is no fifth, so a missing kit means one fewer window. |
| Spare kit parts: a second board, a second breadboard, about 20 pin-to-pin and 18 socket-to-pin jumper wires, 1 push button module | Pooled from the four hackpacks | Teammates | The second board and breadboard are the separate servo power feed; each sensor and each servo needs 3 wires; the button is ORDINARY WINDOW. |
| Capacitor, 470 to 1000 microfarads, 10 V or more (optional) | 1 | FabLab electronics bench | Goes across the servo power rails (striped leg to ground) if the board restarts when fins move; not verified as needed. |
| AI key and install decisions | 1 key; yes or no to pip install pyserial and pip install anthropic | Ethan decides, before lunch | The camera needs a vision model; claiming the Claude credit links a Console organisation and cannot be undone, and both installs need his OK. |
| Booth facts for Sunday | 4 questions | Organisers, with /ask in the Telegram bot | Table size, a power socket, a wall behind the booth and whether a webcam with a sign is allowed decide where the camera and the floor cross go. |
| Bright, bulky jacket or hoodie | 1, the same one today and on Sunday | Whichever teammate has one in the room today | Tonight's test photos and Sunday's demo must use the same jacket; a thin dark layer is the hardest case for the camera. |

## First three actions

1. Ethan, right now: walk to the organisers' desk with a hand sketch (a box, four windows, one servo under each) and ask for 5 micro servos (SG90 size, 180-degree positional, with their arms and screws; at least one handed over on the spot) plus a hot glue gun and 5 sticks. No 3D design is needed for this. On the way, count the light sensor modules across the four kits (4 needed) and ask teammates for a phone charger (1 A or more) with a micro-USB cable.
2. Ethan and Joash, 15 minutes before lunch: read sections 4 and 5 of the plan together and agree them (the pin table, the JSON line, the commands, zones 1 to 4 left to right). Create firmware/ on Ethan's laptop and app/ on Joash's laptop, each holding CLAUDE.md and AGENTS.md with the supplied instruction text. Ethan decides the AI key and says yes or no to pip install pyserial and pip install anthropic.
3. Start both coding agents before going to lunch. Ethan's copies the compile-checked sketch (C:\Users\ethan\AppData\Local\Temp\claude\28fd1c197c95d052\dd86d4b8-dea1-44b4-9506-2d0e4c7ec595\scratchpad\fins_contract_check\fins_contract_check.ino) into firmware/, compiles it and uploads it to board A on COM4 so the JSON line prints with nothing wired. Joash's builds the fake board and the first page in app/.

## Decision gates

| Time | Check | If it fails |
|---|---|---|
| 1:00pm | At least one servo and the glue gun are in hand; board A prints the JSON line five times a second with nothing wired; both builders have agreed the pin table and the protocol (plan sections 4 and 5). | No servo: one person goes back to the organisers' desk in person with the sketch and the slide. Meanwhile run the light test with a loose blade held by hand, which needs no servo. If there is still no servo at 3pm, stop making blades: the page draws the fins from the live light sensors and the jacket and set-point half becomes the main demo. JSON not printing: fix that before any wiring. |
| 1:45pm | Light test on the one-room test bay, reading raw in a serial monitor. Write down four numbers: window covered; hall light with the blade open; torch 10 cm away with the blade open; torch 10 cm away with the blade shut. Pass: 'hall, open' and 'torch, open' differ by 500 or more and neither is within 200 of 0 or 4095; with the blade shut and the torch held 45 degrees to the left, right and above, the reading stays in the bottom fifth of that range. Also note the reading with the torch slid 9 cm and 18 cm sideways. | Reading jammed near 0 or 4095: tape one or two layers of paper over the sensor, or make the window smaller. Shut blade leaks: deepen the rim round the window and widen the lid overhang. Neighbouring windows would see too much torch: tape a black paper tube about 6 cm long and 2 cm wide over the torch. Retest by 2:15pm, then carry on with the best version. |
| 2:05pm | Ethan carries the test bay, board A, his laptop and the 'sun' phone to the Campus Centre (the same time of day as judging) and repeats two readings there: hall light with the blade open, and torch at 10 cm with the blade open. Pass: they differ by 500 or more. | The hall light swamps the torch, so a three-sided cardboard hood (top, back and both ends, open at the front) becomes part of the model from the start; repeat the two readings under it. Bringing the torch closer than 10 cm is the second resort. |
| 3:00pm (hard stop 3:30pm) | One bay holds its light inside the comfort band against the torch, starting from power-on with no laptop program running: 20 torch sweeps, the blade follows every time, and no new boot line appears. Film it on a phone the moment it works. | At 3:30pm the build becomes two bays only (2 and 3). Joash pauses the app and helps with cutting and wiring until one bay works. No camera code is written before this gate passes. |
| 4:00pm | On the demo laptop (Ethan's) the app reads the real board on COM4: the tiles follow the real sensors, pressing 2 shuts a real fin, pressing 2 again reopens it, and closing the app lets the fin reopen by itself within about 10 seconds. | Fix it before anything else; no camera code until it passes. Usual causes: another program holding COM4, the Flask reloader left on, or not waiting 2 seconds after opening the port. If it still fails at 5pm, the page becomes display-only and 'empty' is shown by typing mode 3 empty into a serial monitor. |
| 4:45pm | Bays 2 and 3, fitted in the building, each hold the light against the torch with no restarts. | Stop at two fins. Do not fit bays 1 and 4; label those windows 'ordinary window'. Zone 2 is the always-occupied wing and zone 3 is the camera's wing, so the story is unchanged. |
| 6:00pm | Camera work stops, whatever state it is in. Pass: pressing Space gives the right people count in at least 10 of 12 test photos taken at the cross (with and without the jacket, long sleeves, someone walking behind), each look answering within about 8 seconds. | Sunday's demo uses the keys: 2 for empty or occupied and J for the jacket, under a red CAMERA OFFLINE banner, and the pitch says so first. If only the jacket count is unreliable, keep the people count live and use J for the jacket under a MANUAL badge. |
| 8:50pm | Two timed run-throughs are done (the full script, then one with Wi-Fi off using the keys), the demo part takes under 4 minutes 30 seconds, and the backup video is on both laptops and one phone. | Cut features in the plan's order instead of fixing them, and add nothing new. At 9:00pm everything freezes: no new code, no new glue. |


_Written by the build-plan workflow on Sat 28 Nov 2026, about 11:30am. The servo holder in `cad/` is optional. The four full designs and the skeptic's notes are in `Materials/Build plan raw results (28 Nov).json`._
