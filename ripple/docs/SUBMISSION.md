# Submission checklist (Sunday 29 Nov)

From the organisers' message on Saturday evening. **The Devpost link arrives at 9am. Hacking ends at 12:00 noon sharp, so we submit by 11:30.**

## What Devpost wants, and where we stand (Sat 7:55pm)

| # | They ask for | What we have | What is missing | Who |
|---|---|---|---|---|
| 1 | **Slide deck.** Their message says "maximum 10 slides" in one place and "maximum 8 slides" in another, so we make **8**. It must cover: the idea, team members and theme; the problem and who it is for; the solution and how it works; the MVP and its key features; impact and future scope. | Slide-by-slide text in `ripple/docs/slides.md` (new). The talk is in `pitch.md`, the Devpost text in `devpost.md`. | The deck itself. It also needs photos of the build (row 4) and our measured numbers (row 5). | Joash's agent makes the deck from `slides.md`. Ethan and Joash check it. |
| 2 | **Supporting files**: CAD, schematics, hardware and software files, source code | CAD: `ripple/cad/wood5_acrylic3/` (the files we actually cut). Firmware: `ripple/firmware/`. App: `ripple/app/`. Build book and 3D model: `ripple/docs/build-book.html` and `ripple/docs/ripple-3d.html`. Wiring table: `ripple/firmware/room_test/WIRING.md`. | **A drawn schematic.** We only have tables, so Joash's agent is drawing one: `ripple/docs/schematic.svg`. | Joash's agent |
| 3 | **Code repository link** | `https://github.com/joass1/What-the-hack` (public) | **There is no README at the repo root.** A judge who opens the link first sees the parked "Chameleon" plan. Joash's agent is adding a root `README.md` that sends them to `ripple/`. Also, **Ethan's consent form (.docx and .pdf) is public in the repo root.** Ethan decides whether it comes out (`git rm`). It stays in the history either way. | Joash's agent (README), Ethan (consent form) |
| 4 | **Pictures or a short demo video** (recommended, not required) | Nothing yet | **Photos tonight**, while the model room is on the table: the whole model from the front, the panel close up, the sign, the room board's wiring, the sensor box, the two stands on the table. Use daylight or a lamp and a plain background. **Video Sunday 8:30 to 10am:** about 60 to 90 seconds, phone held still. A still person sits between the boards and the motion lamp goes dark while RIPPLE stays on. They leave and the louvre closes. Then the knob is pressed and the room follows the motion sensor. | Ethan (photos tonight, video Sunday), Joash (person in the video) |
| 5 | (Not on their list, but every slide and the Devpost text depend on it.) **Our own numbers** | Nothing yet. Every `[MEASURE: ...]` in `pitch.md` and `devpost.md` is still blank. | **The 5-minute test (J1) tonight, before the 9pm freeze.** Then the overnight diary (T2). Without them the results slide says "not measured". | Joash, then Joash's agent scores it |

## Judging format (this changes the talk)

| Round | Where, when | Time | Which talk |
|---|---|---|---|
| 1, at our booth | Campus Centre, Level 1, 1:30 to 5pm. Set up 1 to 1:30pm. | **7 min: 5 min talk and demo, 2 min questions** | The booth run-sheet, `pitch.md` section 1. The judge stands between the boards. It ends at 3:50, which leaves a minute for the judge to try it before the questions. |
| 2, finals (top 3 per category) | Auditorium, 5 to 7pm | **15 min: 10 min talk and demo, 5 min questions** | `pitch.md` section 2 is written for 5 minutes and has to be stretched to 10. Same 8 slides. The extra time goes on a longer live run (still person, step out, knob hand-over, infrared off) and the results. Joash's agent does this once the numbers are in. |

At least 3 of the 4 team members must be present at both rounds. Wear the event T-shirt and lanyard.

## Sunday plan

| Time | What | Who |
|---|---|---|
| 8:30 | Meet. Power everything on. Teach the empty room (`C`). | all |
| 8:30 to 10:00 | Record the demo video. Take any photos we did not get on Saturday. | Ethan, Joash |
| 9:00 | Devpost link arrives. Make the project, add all 4 members, pick Green Intelligence. | Joash |
| 9:00 to 10:30 | Put the numbers and photos into the slides and the Devpost text. | Joash's agent |
| 10:30 | Slides final. Export a PDF. | Joash |
| 10:30 to 11:15 | Two timed rehearsals of the 5-minute talk. | all |
| **11:30** | **Submit**: slides PDF, repo link, video, photos, the Devpost text. | Joash |
| 12:00 | Hard deadline. Hacking ends. | |
| 1:00 | Booth set-up at Campus Centre L1. Tape the stands down, teach the empty room. | all |
