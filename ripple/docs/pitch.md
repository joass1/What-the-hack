# Ripple: pitch materials

Team CTFudders, What The Hack 2026, Green Intelligence. Read this aloud once before using it. Fix any line that is hard to say.

**Opening line (use it everywhere):** "We were handed a 37-sensor kit. The sensor we use is not in it: it is the antenna printed on the board."

**Close line (use it everywhere):** "A motion sensor needs you to do something. Ripple only needs you to exist."

Rules for every speaker:

- Anything written as `[MEASURE: ...]` is a result we do not have yet. Do not say a number there until the team has measured it. If it is not measured by the freeze, say "we have not measured that yet".
- Numbers marked [S] in `evidence.md` are search-summary numbers. They are either left out below or marked "check before quoting".
- We do not claim IEEE 802.11bf. The ESP32-S3 uses its older CSI feature.
- Say the limits before a judge asks. One judge taught physics and one values honest limits.

---

## 1. Booth run-sheet, round 1 (7 minutes: 5 of talk and demo, then 2 of questions)

The organisers give each booth 5 minutes for the talk and demo, then 2 minutes for questions. This run-sheet ends at 3:50, which leaves about a minute for the judge to try it with a hand, a bag or a second person before the questions start at 5:00.

Two roles. The **Pitcher** talks. The **Operator** runs the boards and the laptop and says only the lines marked for them. Decide tonight who is who.

**Before the judges arrive.** Boards on their tape marks. Everyone off the line between the boards. Press C on the laptop (or hold the knob for 2 seconds) to teach the empty room, 10 seconds. Turn the timeout knob down to about 10 seconds. Laptop lid open. Do this again if anyone bumps a board.

| Time | Who | Exact words | What the judge does |
|---|---|---|---|
| 0:00 | Pitcher | "We were handed a 37-sensor kit. The sensor we use is not in it: it is the antenna printed on the board." | Walks up. Stands about a metre off the line between the two boards. |
| 0:15 | Pitcher | "Most rooms switch off when they stop seeing movement. A person who reads, or works, or sleeps, does not move. So buildings set long timeouts, or turn the sensor off. Then the cooling runs on in an empty room." | Listens. |
| 0:40 | Pitcher | "Wi-Fi fills a room like water fills a pond. A person, even a still one, makes ripples. Each board measures about 56 numbers about 100 times a second. Three boards run the same program. One sends. One listens and decides, inside this sealed box. It has no lens and no opening. The third is the model room." | Looks at the box and the model. |
| 1:10 | Pitcher | "Please step between the two boards." | Steps onto the line and walks a little. The screen shows MOVING. The model room lights up, the louvre opens, the needle swings. |
| 1:25 | Pitcher | "Now please stand still. Breathe normally. Watch the four lamps. Each one is a sensor that needs you to do something." | Stands still and quiet. The simulated motion lamp, the microphone, the shock sensor and the infrared sensor go dark one by one. The Ripple lamp stays on. The screen says STILL HERE. |
| 2:00 | Operator | "Three of those are real kit sensors. The motion one is a simulation of a motion sensor with a timeout. We set the timeout short so you can see it." | Keeps standing still. |
| 2:10 | Pitcher (only if the breathing demo is on) | "If you like, hold your breath for ten seconds." | Holds breath. The trace flattens. Say "the verdict stays" only if the measured result below says it does. `[MEASURE: with a seated volunteer holding their breath for 10 s, 10 trials, count how many keep the STILL verdict]` Skip this row if the number is poor. |
| 2:25 | Pitcher | "Open-source Wi-Fi sensing already exists, and it loses a person who sits still. A radar chip also finds still people, for a few dollars. What we built is the still-person hold, on the chip, joined to a room that acts on it." | Listens. |
| 2:50 | Pitcher | "Please step out of the room." | Steps off the line. A few seconds later the relay clicks, the lights fade, the louvre closes and the ledger starts counting. `[MEASURE: stopwatch, 10 exits, seconds from stepping out to the relay click; report median and slowest]` |
| 3:10 | Operator | "The ledger uses an assumed room load. It is not a measurement." | Watches the ledger. |
| 3:20 | Operator | "Now I close the laptop." Closes the lid. Asks the judge to step in once more. | Steps in. The model room lights up again with the laptop shut. |
| 3:40 | Pitcher | "The decision is made on the sensor board. A motion sensor needs you to do something. Ripple only needs you to exist." | Done. Free to ask questions. |
| 3:50 to 7:00 | Both | Answer questions from section 4. Keep each answer short. Offer the dashboard (radio waterfall, breathing trace) if they ask how it works. | Asks questions. May try the demo again with a hand, a bag, or a second person. |

Spoken words in the table: about 271. That is about 2 minutes at a calm pace. The rest of the time is demo and questions.

If the sensor shows the wrong thing: say "That is the radio telling us the empty room has changed. We teach it again, which takes 10 seconds." Then press C with everyone off the line. Do not argue with the board.

If the breathing demo is not working: leave out the 2:10 row and say "We also draw breathing on the laptop, but our hold does not depend on it." Only say that second part if it is true on the final build.

---

## 2. Stage talk (written for 5 minutes; the finals give 10 minutes and 5 of questions)

The organisers' Saturday message says each finalist gets **10 minutes to present and 5 for questions**, not the 5 + 2 the opening slides said. This talk still needs stretching to 10 minutes. Keep the 8 beats and add a longer live run in beat 4 (still person, step out, knob hand-over to the motion sensor, infrared OFF to a real device) and the full results table in beat 6. It also works as a stand-alone 5-minute booth talk if the judge does not want to take part.

About 570 words, which is about 4 minutes 20 seconds at a calm pace and leaves room for the live run. Beats are numbered. The word count is for the spoken text only. Aim for about 60 seconds of live demo inside beat 4.

### 1. Hook (39 words)

We were handed a 37-sensor kit. The sensor we use is not in it: it is the antenna printed on the board. Wi-Fi fills a room like water fills a pond. A person, even a still one, makes ripples.

### 2. The problem (112 words)

A motion sensor needs you to move. A person who reads, or works, or sleeps in a room does not. So the sensor decides the room is empty. Buildings answer this with long timeouts, or by switching the sensor off. Either way the cooling runs on while nobody is there. In Singapore, the climate change secretariat says air-conditioning is 40 to 60 percent of a building's energy. Raising the setting by one degree can save up to 12 percent, says the 2025 Go 25 launch. So cooling is the thing worth protecting. We do not have a measured figure for how often rooms are cooled while empty. We measured one room: `[MEASURE: hours our hacking room was cooled while empty, from the log, over how many hours observed]`.

### 3. The idea (64 words)

The ESP32-S3 on this board can report how each Wi-Fi packet was bent by the room. That is called channel state information. It gives about 56 numbers, about 100 times a second. A person in the way changes those numbers, even when they sit still. So the radio that is already on the board becomes the presence sensor. No camera, no microphone, no wearable.

### 4. What we built, and a live run (98 words)

Three boards run one program. One sends packets. One listens and decides empty, still or moving, on the chip. It needs no cloud and no laptop. The third is a model room. It has an air-con louvre, a needle gauge, lights, a relay and a buzzer, and it obeys the verdict. Now the demo. I step in: moving. I stand still. Four lamps beside the model are sensors that need an action: a simulated motion sensor, a microphone, a shock sensor and an infrared sensor. They go dark. Ripple stays on. I step out. The room is released.

### 5. What is new, and what is not (86 words)

Open-source Wi-Fi sensing on the ESP32 already exists. ESPectre and Espressif's own esp-csi do motion. ESPectre says plainly that it loses a person who sits still. A radar chip for a few dollars also finds still people, and it is our closest competitor. What we built is a still-person hold running on the chip, a verdict that drives a physical room, and a side-by-side test against the sensors in the kit. We did not invent Wi-Fi sensing, and we do not use the new 802.11bf standard.

### 6. What we measured, and what we did not (79 words)

Here is what we tested. With a person seated between the boards, the still verdict held in `[MEASURE: n of 20 trials of 60 seconds, seated still person between the boards]`. In an empty room, we logged `[MEASURE: false MOVING or STILL events in 30 minutes with nobody in the room]`. After a person leaves, the room is released in `[MEASURE: median and slowest seconds over 10 exits]`. Here is what we have not tested well: two people, pets, a crowded room, and a moved chair. Breathing is fragile when others move nearby, so the hold does not rely on it. The energy ledger uses an assumed room load, not a measurement.

### 7. Who uses it, and what next (73 words)

The user is whoever pays the cooling bill: a campus facilities office, to start. The first step is a pilot in a few rooms next to the existing sensors, logging both. That gives the one number that matters: hours of cooling while empty, with and without Ripple. One node is one board. `[MEASURE: price of one ESP32-S3 board, from the receipt or shop page]`. We have not yet spoken to a facilities office.

### 8. Close (16 words)

A motion sensor needs you to do something. Ripple only needs you to exist. Thank you.

---

## 3. What is new here

Wi-Fi motion sensing on the ESP32 is not new. ESPectre does motion detection on the S3 and runs on Home Assistant. Espressif's esp-csi gives presence and motion examples. Projects such as RuView claim presence and breathing, and a few hobby and paper projects use Wi-Fi presence to switch lights. ESPectre's own README says it reports no motion if you sit perfectly still, and its own breathing test found only weak separation. A few-dollar radar module also finds still people. We do not claim to have invented any of this. What we built that these projects do not give you out of the box is four things. The first is a three-state verdict (empty, still, moving) that holds a still person and runs on the sensor chip itself, with no laptop. The second is a closed loop from that verdict to a physical model room: louvre, gauge, lights, relay, buzzer and a timeout knob. The third is a side-by-side test on the same table against four sensors that need you to act, which makes the stillness problem visible in ten seconds. The fourth is one sketch that runs all three roles, so a dead board is swapped in a minute. How well the still-person hold works is the claim that needs our own numbers, and those are in the `[MEASURE: ...]` items above.

---

## 4. The 12 hardest questions

Each answer is three sentences or fewer. If you do not know, say "we have not measured that".

**1. Why not a $5 radar?**
A radar module costs a few dollars (check before quoting: about US$3 to 6) and it finds still people. It is our closest competitor and a good choice for one room. Ours reuses a Wi-Fi radio that a building may already have, so a node can be a firmware change; whether it works through a partition we have not tested. `[MEASURE: put the boards on either side of a partition or door, 10 trials with a person in the room, count correct verdicts]`

**2. What about privacy? Wi-Fi sensing sounds like surveillance.**
The radio gives us numbers about the signal, not images or sound, and it cannot tell who someone is. It can still show that a person is present and sometimes how they breathe, so we treat it as personal data. The room only needs the three-word verdict, the laptop is optional, and we only save recordings when we ask for them.

**3. Does it work in a crowded room?**
Not well yet. Movement close to the line between the boards shows as MOVING, and a crowd probably makes the room look occupied when it is not, which wastes energy but does not turn anything off by mistake. We keep the boards close together and away from aisles to reduce this. `[MEASURE: false MOVING events per 10 minutes with people walking past at 1 m, 2 m and 3 m from the line]`

**4. How accurate is it?**
We do not have an accuracy number we trust yet. The numbers we will give are the ones in the tests above. `[MEASURE: a table of verdict vs truth: empty, still, moving, 20 trials each, in the booth room with other teams around]` For context, ESPectre's published reports show empty-room false alarms ranging from 3 to 149 an hour across recordings, so rooms differ a lot.

**5. What about two people?**
It says someone is here, not how many. If one person leaves and one sits still, the hold has to keep working for the one who stays, and we have not tested that. `[MEASURE: two people in the room, one leaves, 10 trials, does the verdict stay STILL?]`

**6. Pets?**
We have not tested a pet. A moving cat or dog probably looks like movement to the radio, so Ripple would keep the room on. We have no way to tell a pet from a person.

**7. Who pays?**
The building owner pays, because the building owner pays the cooling bill. A realistic start is a pilot in a few campus rooms with the facilities office. The BCA Green Buildings Innovation Cluster has a demonstration scheme that says it can fund up to 70 percent of demonstrations by owners and developers (check before quoting, and check the current terms). We have not spoken to any of them yet.

**8. What happens when furniture moves?**
The room it learned no longer matches, and it can say STILL HERE with nobody in it. Today we fix that by pressing one button with everyone off the line, which takes 10 seconds. It does not relearn on its own in this build, and a real product would need that. `[MEASURE: move a chair 0.5 m, record what verdict appears and how long until it is retaught]`

**9. Why on the chip and not on the laptop or in the cloud?**
Three reasons. The room keeps working if the network or the laptop is gone, which we show by closing the lid. Nothing about the room leaves the room except a three-state verdict. And it is cheaper: one board, not a board plus a server.

**10. What does the kit-sensor comparison really show?**
It shows that a sensor which triggers on an event goes quiet when nothing happens. The microphone, the shock sensor and the infrared sensor are not made to be presence sensors, so this is a lesson about triggers, not proof that those parts are bad. A fair test against real presence products is the radar, which we have not run side by side.

**11. Is the motion-sensor comparison fair, since it is simulated?**
No, not fully. The motion lamp is our model of a motion sensor with a timeout, and we set the timeout to seconds so it fits in a demo. Real ones are often set to many minutes, which only makes the problem bigger, but we have not measured a real one. `[MEASURE: a real motion sensor on the same table, a still person, seconds until it goes off]`

**12. How real are the energy numbers?**
The ledger multiplies the minutes the room is released by a room load that we assumed. It is not measured on a real air-conditioner. The only energy fact we stand behind is the time: `[MEASURE: hours the hacking room was cooled while empty, from the log]`, and the load we assumed is `[MEASURE: the watts used in the ledger and where we got that figure]`.

**13. Does it switch off a real air-conditioner, or only the model?**
Both, if the air-con has a remote. A board with the kit's infrared receiver and LED learns the remote's OFF and ON buttons once, then replays them when the room is released or taken back. We checked the hardware ourselves: the receiver hears every test flash from our LED. `[MEASURE: name the appliance we switched, and from how far]`. Range with the kit's bare LED is about a metre, in line of sight.

**14. Could Ripple switch off someone else's devices?**
No, by design. The infrared side only replays buttons the owner taught it, and it never tries other brands' codes. The Wi-Fi side lists smart devices it finds but only switches ones the owner ticks, and automatic switching is off until the owner arms it. On campus Wi-Fi it found nothing, because guest networks hide devices from each other.

**15. Can it tell which air-conditioner is in the room?**
Not by itself. An air-conditioner never sends anything; it only listens. Ripple hears its remote when someone uses it, and that is how it learns.

---

## 5. Numbers we may quote

Status key. **Verified**: the number was read on the source page or in the source code. **Own**: it is from our boards or log, say "we measured". **Check**: from a search summary and not re-read; open the link first or leave it out. **Do not quote**: weak or vendor source.

| Number | Source | Status | Sentence to say |
|---|---|---|---|
| Air-conditioning is 40 to 60 percent of a building's energy in Singapore | National Climate Change Secretariat, Buildings page | Verified (evidence.md [V]) | "The climate change secretariat says air-conditioning is 40 to 60 percent of a building's energy." |
| Up to 12 percent saved per degree, 23 to 25 C, offices | Ministry of Sustainability and the Environment, Go 25 launch, 16 May 2025 (Ngee Ann Polytechnic study) | Verified (evidence.md [V]) | "Raising an office from 23 to 25 degrees can save up to 12 percent for each degree, according to the Go 25 launch." |
| Go 25: set indoor air-con to 25 C or above | Ministry of Sustainability and the Environment, 2025 | Verified (evidence.md [V]) | "The national Go 25 campaign asks people to set air-con to 25 degrees or above." |
| The ESP32-S3 gives 56 valid sub-carriers per packet with a 20 MHz packet | Espressif IDF guide and esp-radar table, read in the source | Verified (csi-tech-notes [VERIFIED]) | "The chip reports about 56 numbers, one per sub-carrier, with every packet." Do not say 52 or 56 with equal confidence; say "about 56". |
| About 100 packets a second from our beacon | Our firmware setting | Own | "Our beacon sends about 100 packets a second." |
| About 60 CSI frames a second from the venue's access point on one board | Our own log, Saturday 2:05 pm (README) | Own, one observation | Do not quote. Use only to say "we first tried it on the venue's own Wi-Fi." |
| ESPectre: motion detector, reports no motion for someone perfectly still; it "does not identify people, count them, prove that a room is empty" | ESPectre README | Verified for the "does not prove a room is empty" wording (csi-tech-notes). The "sit perfectly still" wording is in evidence.md without a tag, so reread the README first. | "The open-source ESPectre project says itself that it does not prove a room is empty." |
| ESPectre's breathing test found weak separation (AUC about 0.63; 8 of 50 presence files above the empty threshold) | ESPectre FEATURES.md, read in source | Verified (csi-tech-notes) | "Even the best open-source project found breathing hard to pick out on this chip." Use to explain why our hold does not rely on breathing. |
| ESPectre empty-room false alarms: 3 to 149 an hour across test sets for one detector | ESPectre performance report | Verified (csi-tech-notes), but it is their number, not ours | "Another project reports that false alarms in an empty room vary from a few to over a hundred an hour, depending on the room." |
| Breathing rate error about 2 breaths a minute on a desk-scale ESP32 setup | HKU COMP3516 student report, April 2025 | Verified (csi-tech-notes), student report, desk-scale | "A university course project got breathing within about 2 breaths a minute with a person sitting at a desk next to the boards." Say it only as prior art. |
| Occupancy-based lighting saves 24 percent on average | Williams et al., LBNL, 2011 | Check before quoting [S]. Old and simply averaged. | "Check before quoting." If rechecked: "A 2011 review of 88 studies found occupancy control saves 24 percent of lighting energy on average." |
| Occupancy-based HVAC saves 10 to 14 percent | LBNL, 2010 | Check before quoting [S]. It is a modelled estimate. | Leave out unless rechecked. |
| Motion sensor timeouts are typically 15 to 30 minutes; ASHRAE caps auto-off at 30 or 20 minutes | Vendor and code summaries | Check before quoting [S] | Say "long timeouts", not a number. |
| A radar module costs about US$3 to 6 | LCSC and a hobby site | Check before quoting [S] | "A radar module costs a few dollars." |
| About 40 percent of booked meeting rooms are no-shows | Vendor blogs | Do not quote [WEAK] | Do not say it. |
| Buildings are over a fifth of Singapore's emissions; over a third of electricity | BCA and speeches | Check before quoting [S] | Leave out. Use the 40 to 60 percent figure. |
| Ripple implements IEEE 802.11bf | None | False | Never say it. "The new 802.11bf standard is a tailwind. Our prototype uses the chip's older CSI feature." |
| Accuracy, hold rate, false alarms, release time, hours cooled while empty, cost per node | Our own tests, not done yet | Not available | Use the `[MEASURE: ...]` items in this file. |
