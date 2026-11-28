# Ripple: the room that feels you through Wi-Fi

Tagline: A Wi-Fi chip that tells a room someone is still there, so cooling does not switch off on a person sitting quietly.

## Inspiration

We were handed a 37-sensor kit. The sensor we use is not in it: it is the antenna printed on the board.

A motion sensor needs you to move. A person who reads or works does not. So the sensor calls the room empty, and buildings answer with long timeouts or by switching it off. Cooling then runs on in rooms nobody uses. The National Climate Change Secretariat says air-conditioning is 40 to 60 percent of a building's energy in Singapore.

Wi-Fi fills a room like water fills a pond. A person, even a still one, makes ripples.

## What it does

Ripple uses the ESP32-S3's own Wi-Fi radio as the presence sensor. The chip measures about 56 radio sub-carriers about 100 times a second (channel state information). Three boards run one sketch. A beacon sends packets. A sensor board listens and decides empty, still or moving on the chip, with no cloud and no laptop. A model-room board obeys the verdict with a servo air-con louvre, a servo needle gauge, edge-lit acrylic, a relay, a buzzer and a timeout knob.

Beside the model sit four lamps for sensors that need you to do something: a simulated motion sensor and three real kit sensors (microphone, shock, infrared proximity). When a visitor stands still and quiet, they go dark one by one. The Ripple lamp stays on. The sensor board sits in a sealed plywood box with no lens and no opening.

Ripple can also switch real appliances. A board with the kit's infrared receiver and infrared LED learns the OFF and ON buttons of any remote: you point the remote at it once. When the room is released it replays OFF, and when someone comes back it replays ON. This works with almost any air-conditioner, fan or TV, because nearly all of them use infrared remotes. The laptop app can also find WiZ and Yeelight bulbs and Daikin Wi-Fi air-conditioners on the local network and switch the ones the owner ticks. Ripple never switches anything it was not taught or ticked, because on a shared network or in a shared building other people's devices are in reach too.

## How we built it

One Arduino sketch runs all three roles. Each board is given its job once. The sensor board learns the empty room for 10 seconds, then compares each moment with it. The verdict is made on the chip, so the model room works with the laptop lid closed. An optional Python dashboard shows the radio waterfall, a breathing trace and an energy ledger. We used Claude to help write code. The team chose the design, decided what to claim, and tested it.

Results from our tests:

- Still-person hold: `[MEASURE: n of 20 trials of 60 seconds with a person seated still between the boards]`
- Empty-room false events: `[MEASURE: false MOVING or STILL events in 30 minutes with nobody present]`
- Release time after someone leaves: `[MEASURE: median and slowest seconds over 10 exits]`

## Challenges

Open-source Wi-Fi motion sensing on the ESP32 already exists (ESPectre, esp-csi), and it loses a person who sits still. Breathing detection is fragile when others move nearby, so our hold does not rely on breathing alone. Moving a board or a chair changes what "empty" looks like, so the room must be taught again, which takes 10 seconds. The board software we were given (Arduino-ESP32 4.0.0) was released eight days before the event, so no servo or infrared library worked with it: we drove the servos and the 38 kHz infrared carrier directly from the chip's own timers. The chip also gives no channel state information for packets sent at the default slow rate, so the beacon has to send at an 802.11n rate.

## Accomplishments that we're proud of

All three roles run from one sketch, and the decision lives on the sensor board. The model room reacts with real moving parts. The side-by-side lamps make the stillness problem visible in ten seconds. We wrote the limits down before anyone asked. A few-dollar radar module also detects still people. Our motion sensor is a simulation, not a measured product. The energy ledger uses an assumed room load, not a measurement.

## What we learned

We did not invent Wi-Fi sensing. We added a still-person hold on the chip, a verdict that drives a physical room, and a comparison against sensors that need you to act. We do not claim IEEE 802.11bf. Our prototype uses the chip's older CSI feature.

## What's next

Measure first: hours our hacking room was cooled while empty (`[MEASURE: hours cooled while empty, from the log, over hours observed]`) and how long a real motion sensor takes to give up on a still person (`[MEASURE: seconds until a real motion sensor goes off]`). Then test two people, pets, a partition and a crowd. Build automatic relearning of the empty room. Then pilot a few campus rooms with a facilities office. We have not spoken to one yet.

## Built with

ESP32-S3, Arduino-ESP32 core 4.0.0, arduino-cli, C++, Python, FastAPI, micro servos, relay, buzzer, RGB LEDs, DHT11, light sensor, kit microphone, shock and infrared proximity sensors, infrared receiver and infrared LED, laser-cut plywood and acrylic.