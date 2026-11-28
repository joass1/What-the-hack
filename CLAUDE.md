# What The Hack 2026 (project folder)

Ethan's notes and files for What The Hack 2026, a hackathon at SUTD running 27–29 Nov 2026. His team is CTFudders and their theme is Green Intelligence.

## Start of a session
- If Ethan says "continue" (or something similar) at the start of a session, read `HANDOFF.md` and follow its "Next" section. The previous session wrote it before ending, possibly on a different computer.
- `WTH 2026 Notes.md` is the source of truth for dates, rules, the team and to-dos. Read it before answering questions about the event.

## Keeping files current
- When Ethan pastes a message from the organisers (Telegram bot or email), add anything new to `WTH 2026 Notes.md` and update its "Last updated" date. Re-read the file before editing it: Ethan switches between a desktop and a laptop, and OneDrive syncs this folder between them.
- Update `HANDOFF.md` before Ethan switches computers or when a session wraps up.
- `Materials/` holds the organisers' PDFs and `Workshop materials - detailed notes.md`, which has the full technical detail: ESP32-S3 setup, sensor wiring, and what the CV and CAD workshops covered.

## Working with Ethan here
- Ethan is a finance student who can code a little in Python but is new to hardware. Explain hardware terms in plain words; he had to ask what a micro-USB cable and an IDE were.
- Hackathon rule: no project code, building or analysis before the official start. Installing and learning tools beforehand is fine.
- Ask before installing software or running anything that needs admin rights.

## Tool notes
- The organisers' Canva links render as images, not text. Open them with the Playwright browser tools, read the text with `browser_evaluate` (collect `p, span` text while clicking the "Next page" button), and take screenshots to see which heading a table sits under.
- Playwright writes a `.playwright-mcp/` folder into the current folder. Delete it when you're done so it doesn't sync through OneDrive.
- Put temporary files in the scratchpad, not in this OneDrive folder.
