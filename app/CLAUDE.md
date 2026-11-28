# Laptop app: the screen, the rules and the eyes

Joash is new to this: use plain words and small steps. This is one Python program (Flask), started with `python app.py`, with one page at `http://localhost:5000`. It is developed on Joash's laptop against a fake board, then copied to Ethan's laptop, which runs the demo with the real board on COM4.

## Rules that do not bend
1. **One program owns the serial port.** Only `board.py` opens it. Run Flask with `debug=False, use_reloader=False`: the reloader starts the program twice and the second copy cannot open the port. The app must be stopped before any firmware upload.
2. **Build against the fake feed first.** `config.PORT = "fake"` selects a fake board that prints the same lines and obeys the same commands as the real one, including the 10-second reopen, a pretend torch and a pretend button. Everything must work on `"fake"` before `"COM4"` is tried, and the fake stays as the fallback.
3. **No live AI in the decision.** `brain.py` is a plain rule table. The vision model only returns counts. If its answer fails, takes more than 8 seconds, is refused or says unsure, the east wing counts as occupied.
4. **The board owns the light scale and the comfort band.** Show `light`, `lo` and `hi` as sent. Never recompute light from `raw` and never send targets.
5. **No percent sign on any light number.** Label them "sensor reading, not lux".
6. Nothing loads from the internet. No image is written to disk. The API key is read from the environment variable `ANTHROPIC_API_KEY`, never from a file.
7. Ask before installing anything. Needed later: `pyserial` (real board) and `anthropic` (vision).
8. Cut, do not build: AI-written sentences, voice, a second camera zone, automatic looking, logs, graphs, temperatures, energy or dollar figures.

## Files
`config.py`; `board.py` (`FakeBoard` and `SerialBoard` with the same two methods, `latest()` and `send(line)`); `brain.py`; `ai.py`; `app.py`; `templates/index.html`.

## Serial contract (must match the firmware exactly)
115200 baud. The board prints one line every 200 ms:

`{"t":51234,"light":[52,47,91,8],"raw":[2100,1930,3650,410],"fin":[60,55,20,0],"mode":["occ","occ","occ","empty"],"state":["in","in","move","shut"],"lo":35,"hi":65,"btn":0}`

- Lists are zones 1 to 4, left to right as the judge sees the model. `light` 0 to 100, `raw` 0 to 4095, `fin` 0 shut to 100 open, `btn` 1 while the ORDINARY WINDOW button is held.
- `state`: `in`, `move`, `low`, `high`, `shut`, `man`, `open`, `off` (grey out an `off` tile).
- Event lines have an `ev` key (`boot`, `ack`, `err`). Skip any line that fails `json.loads`.
- Commands: `mode <1-4|all> <occ|empty|man>`, `fin <1-4|all> <0-100>`, `cal dark`, `cal bright <n>`, `trim <n> <shut> <open>`, `band <lo> <hi>`, `save`.
- After opening the real port, wait 2 seconds (opening it restarts the board). If no line arrives for 3 seconds, show BOARD SILENT and keep retrying.
- While the east wing should be empty, re-send `mode 3 empty` and `mode 4 empty` every 2 seconds; the board reopens a zone after 10 seconds of silence.

## Zones and the rule table
West wing is zones 1 and 2: always occupied, never sent a mode. East wing is zones 3 and 4.
1. No look yet, or the last look failed or was unsure: east wing occupied, no set-point change.
2. 0 people: send `mode 3 empty` and `mode 4 empty`, and keep re-sending.
3. 1 or more people: send `mode 3 occ` and `mode 4 occ`, and stop re-sending.
4. Jackets on at least half of the people (and at least 1 person), nothing pending, set-point below 26: show "Raise 24 to 25 °C?" and wait up to 30 seconds.
5. A pressed: set-point up 1, with the time shown.
6. D pressed, or 30 seconds pass: no change.

The set-point starts at 24 and is only a number on the screen.

## Keys
`2` toggle east wing empty or occupied by hand (MANUAL badge). `J` toggle "jacket seen" by hand (MANUAL badge). `Space` look now. `A` approve. `D` decline. `R` reset (set-point 24, east wing occupied, badges cleared, `mode all occ`).

## Screen (one page, readable from 2 metres)
- Top: one sentence, chosen from six stored sentences.
- Four window tiles: a light bar 0 to 100 with the `lo` to `hi` band marked, the fin drawn from `fin`, the mode and state.
- Three-reading panel for window 3: "ordinary window" (light once `btn` has been 1 for 4 seconds), "fin managing" (light 4 seconds after `btn` returns to 0), "fin shut" (light once zone 3 has been in state `shut` for 4 seconds).
- Set-point card, with the line "about 10% of cooling energy per degree: government rule of thumb, not measured".
- A small camera preview with the crop box drawn on it and the label "No images stored. One cropped frame goes to a cloud model; three numbers come back".
- Badges: MANUAL, CAMERA OFFLINE (red), BOARD SILENT (red).
- A text box that sends any typed line to the board (used for calibration).

## Camera (do not start until Joash says gates 4 and 5 have passed)
- A Start button asks the browser for the camera. Space crops the frame to `config.CROP` (default: the right-hand 40%), shrinks it to a 512 px wide JPEG and posts it to `/look`. One call at a time.
- `ai.py` uses the official `anthropic` SDK. Read the claude-api skill or the current Anthropic docs before writing the call; do not write it from memory. Model from `config.EYES_MODEL`, default `claude-opus-5-5`; Ethan may switch to `claude-haiku-5-5` (about 40 times cheaper per token) after the test photos. Send one base64 JPEG image block and the prompt, with effort set low. Ask for structured output with three fields: `people` (int), `jackets` (int), `unsure` (bool). Treat a refusal, an error or a wait over 8 seconds as unsure. Print each look's token usage so the cost per look can be read off.
- Prompt: "Count only people standing close to the camera: head visible and at least half the image height. Ignore anyone smaller, further back or walking past. jackets = how many of those people are wearing a jacket, hoodie, cardigan, blazer or coat. A shirt alone, or a jacket being carried, does not count. If you cannot tell, set unsure to true."

