# Ripple: the 8 slides

The deck has 8 slides, so it meets the stricter of the organisers' two limits. Each slide covers part of what they asked for. Keep the words on each slide short and say the rest out loud. The script is in `pitch.md` section 2. `[MEASURE]` marks a number from tonight's tests. `[PHOTO]` marks a picture still to be taken (see `SUBMISSION.md` row 4).

---

## 1. Ripple *(the idea, the team, the theme)*

**Ripple: the room that feels you through Wi-Fi**

The air-con stays on for a person sitting still, and turns off when the room is really empty.

- Team CTFudders: Joash Lau Rong Wei, Ethan Tay Ying Hao, Lim Zhen Xun, Liew Kee Wei
- What The Hack 2026, theme **Green Intelligence**

`[PHOTO: the model room glowing, from the front]`

---

## 2. Rooms are cooled for nobody *(the problem)*

- In Singapore, air-conditioning is **40 to 60%** of a building's energy (National Climate Change Secretariat).
- A motion sensor only knows you are there when you move. A person reading, typing or listening looks the same to it as an empty room.
- So buildings choose between two bad options:
  - **Long timeouts:** cooling runs on for a long time after everyone has left.
  - **Short timeouts:** the lights go off on people who are still in the room, and they learn to wave their arms.

**Who it is for:** the facilities teams who run meeting rooms, lecture rooms and study rooms. They pay for the empty hours, and they get the complaints when the lights go out on people.

---

## 3. The sensor is already in the room *(the solution)*

- Every Wi-Fi chip measures how the signal reaches it, many times a second. A body changes that pattern, even one that is sitting still.
- Ripple uses the hackpack's **ESP32-S3** board as the sensor. There is no camera, no microphone and no lens. Its box is closed plywood.
- It tells three states apart: **empty, still, moving.**
- "Still" holds the room. "Empty" releases it. Ripple switches off **the air-con the room already has**: it learns the remote's OFF button once and replays it.

---

## 4. How it works *(how it works)*

```
 BEACON board ──Wi-Fi packets, 100 a second──►  SENSOR board
 (+ infrared LED                                 measures 56 sub-carriers per packet
  and receiver)                                  decides EMPTY / STILL / MOVING on the chip
      │                                                 │
      │ replays the remote's OFF / ON                   │ verdict over Wi-Fi
      ▼                                                 ▼
 real air-con, fan, TV                          ROOM board: louvre, gauge, lights, relay, buzzer, knob
```

1. **Teach the empty room** for 10 seconds.
2. **Moving** = the signal shakes. **Still** = the signal is steady but no longer looks like the empty room. **Empty** = it looks like the empty room again.
3. The decision is made on the sensor board itself. It needs no cloud and no laptop.

---

## 5. What we built *(the MVP and its key features)*

`[PHOTO: the booth: two stands, the model room, the sealed sensor box]`

- **Three boards, one sketch.** Each board is told its job once (beacon, sensor or room). If one dies, a spare takes over in a minute.
- **A model room that obeys:** a servo air-con louvre, a servo needle gauge, RGB edge-lit acrylic, a relay for a real load, a buzzer, and a knob for the timeout.
- **Real appliances:** the board learns the OFF and ON buttons from the infrared remote of any air-con, fan, TV or projector. On a network we control, it can also switch WiZ and Yeelight bulbs and Daikin Wi-Fi air-cons. It only switches what the owner has taught it or ticked.
- **Laser-cut plywood and acrylic,** with the sensor in a box that has no openings.
- **A live dashboard** showing the radio signal, the verdict and the energy count.

---

## 6. Head to head *(the MVP: does it work?)*

`[PHOTO: the panel with five lamps: MOTION, SOUND, SHAKE, NEAR off, RIPPLE on]`

Four ordinary sensors sit next to Ripple on the same table: a motion sensor with a timeout, and the kit's microphone, shock and infrared proximity sensors. **Sit still and quiet, and they go dark one by one. RIPPLE stays on.**

| Test | Result |
|---|---|
| Person seated still between the boards, 60 s | `[MEASURE: n of 20 held]` |
| Empty room, 30 min | `[MEASURE: false events]` |
| Time to release after someone leaves | `[MEASURE: median and slowest, seconds]` |

What we have not tested: two people, pets, a crowd, a moved chair.

---

## 7. What it saves *(potential impact)*

- Our own hacking room: cooled while empty for `[MEASURE: hours, from the overnight log]` out of `[MEASURE: hours logged]`.
- It switches off an air-con without rewiring, because it uses the remote's infrared signal. That fits a room's existing units, not only new buildings.
- Each room needs two small boards and USB power, and nothing in the building has to be rewired. That is what lets it spread to many rooms.
- The energy count on the dashboard multiplies the released minutes by a room load we assumed (`[MEASURE: watts, and the source]`). It is an estimate, not a measurement.

---

## 8. What next *(future scope)*

- **Measure more:** two people, pets, a partition, walk-bys, and a real motion sensor on the same table.
- **Relearn the empty room automatically** when furniture moves. Today that is a 10-second button press.
- **Pilot it in a few campus rooms** with a facilities office. We have not spoken to one yet.
- Wi-Fi sensing is being written into the Wi-Fi standard itself (IEEE 802.11bf). Ripple uses the older feature that today's chips already have.

**Ripple: hold the still, release the empty.**
`github.com/joass1/What-the-hack` → `ripple/`
