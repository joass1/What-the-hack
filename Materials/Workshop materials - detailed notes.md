# WTH 2026: Workshop materials, detailed notes

Written 27 Nov 2026. Each source was read in full by an AI agent; this is what it found. Tags like [Guide], [Espressif] or [General knowledge] show where a claim came from. Nothing here was tested on real hardware.

The short version is the "Tech cheat sheet" in `../WTH 2026 Notes.md`. This file has the full detail for the build.


## Electronics workshop slides (WTH 2026 ELECTRONICS WORKSHOP.pdf)

**What it is:** This is the slide deck from the WTH 2026 Electronics Workshop, "Wireless Communication with ESP32". It covers setting up Arduino IDE for the ESP32-S3 board, basic parts (LED, resistor, button, breadboard), basic Arduino C++, and one wireless method, ESP-NOW, used to make a button on one board light an LED on a second board.

**Relevance to us:** high


### Key points

- Tools taught: Arduino IDE (the program where you write code and send it to the board) plus Espressif's 'esp32' board package. The board type to select is 'ESP32S3 Dev Module'. The code language is Arduino C++, not Python.
- Which USB port: the ESP32-S3-DevKitC-1 has two USB ports at the bottom, labelled 'UART' and 'USB'. The deck says 'Connect ESP32S3 UART Bridge' and circles the UART one, so use the port labelled UART. It goes through a CP2102 chip, which is why you need the Silabs CP210x driver. In Arduino IDE it shows up as something like 'COM4 Serial Port (USB)'.
- First test sketch (Hello World): Serial.begin(115200) starts a text link to the laptop at 115200 baud. Serial.println prints a line. delay(500) waits 0.5 s. setup() runs once and loop() repeats forever. To see the output: Tools > Serial Monitor (Ctrl+Shift+M), then set the dropdown at the right to '115200 baud'. That number must match the one in Serial.begin.
- Board facts from the pinout slide: ESP32-S3-WROOM-1, dual-core at 240 MHz, Wi-Fi 2.4 GHz plus Bluetooth LE 5. Power pins: 3V3 (pins 1-2), 5V0 (left pin 21), several GND pins. There is a built-in RGB LED on GPIO48 (no wiring needed), plus BOOT and RESET buttons. Analog-capable pins: GPIO1-10 are ADC1 and GPIO11-20 are ADC2.
- Pins to avoid (from the pinout): GPIO43/44 (TX/RX serial), GPIO19/20 (USB D-/D+), and GPIO0, 3, 45, 46 (strapping/boot pins).
- Breadboard basics: the long red (+) and blue (-) rails along each edge are connected along their length. In the middle area, each short column of 5 holes (a-e, and separately f-j) is connected. The centre gap separates the two halves.
- LED wiring: the long leg is the anode (+) and goes toward the GPIO pin. The short leg is the cathode (-) and goes toward GND. Always put a resistor in series; the deck uses 1 kOhm. On the colour chart, 1 kOhm is brown-black-red (4-band) or brown-black-black-brown (5-band).
- Blink example (Wokwi 416072162655647745): GPIO2 goes to the LED's long leg, the short leg goes through a 1 kOhm resistor to GND. The code sets pinMode(2, OUTPUT) and turns the LED on and off with digitalWrite HIGH/LOW once per second.
- Button example (Wokwi 416072541098314753): the button connects 3V3 to GPIO35, with a 1 kOhm pull-down resistor from GPIO35 to GND. digitalRead(35) == HIGH means pressed, which flashes the LED on GPIO2. There are 2 resistors in total.
- Wireless overview slide: a comparison table of 5G, NFC (up to 4 cm), Bluetooth 5.0 (2.4 GHz, up to 100 m, low power), Wi-Fi 5 (2.4/5 GHz, up to 100 m outdoors, high power, high data rate) and IR (TV remote, 38 kHz, up to 10 m).
- The only wireless method actually taught is ESP-NOW. It is Espressif's direct board-to-board radio link. It uses the Wi-Fi radio in station mode but needs no router and no internet. You need two ESP32 boards.
- ESP-NOW step 1: find each board's MAC address (its unique hardware ID). Run 'Program 1' (Wokwi 415711191357714433, which uses esp_wifi_get_mac). If that fails, use 'Program 2' (Wokwi 415711330554094593, which uses esp_read_mac and prints the Station MAC 'for ESP-NOW'). Both print the MAC in Serial Monitor at 115200. Write the receiver board's MAC down.
- ESP-NOW step 2, sender (Wokwi 415759637690847233): button on GPIO38 set as INPUT_PULLUP, so no resistor is needed and the reading is reversed (false = pressed). It sends a 1-byte bool to the receiver once per second. You must replace the hard-coded broadcastAddress[] = {0x64,0xe8,0x33,0x5d,0x0f,0x84} with YOUR receiver's MAC in the same format. Libraries: esp_now.h and WiFi.h (both come with the board package, nothing extra to install).
- ESP-NOW step 3, receiver (Wokwi 415759650411127809): LED on GPIO42 with a resistor on the LED's short leg. loop() is empty; all the work happens in an OnDataRecv callback that receives a struct with one bool, button_value. The LED toggles when the received value means 'pressed'. The receiver doesn't need the sender's MAC. The data struct must be identical on both boards.
- The ESP-NOW code is adapted from Random Nerd Tutorials (Rui and Sara Santos). Keep their attribution header if you reuse it.
- Not covered at all: connecting the ESP32 to a Wi-Fi network, HTTP, MQTT, BLE, or sending sensor data to a laptop, cloud or AI model. Since AI is supposed to be central to your project, that link (Wi-Fi to a laptop or server, or USB serial into Python) is something you'll have to learn elsewhere.
- Component types listed (generic examples, NOT a confirmed hackpack list): push button, toggle switch, potentiometer, joystick, DHT11 temperature/humidity sensor, LDR light sensor, HC-SR04 ultrasonic sensor, ToF distance sensor, LED, NeoPixel strip, SSD1306 OLED, LCD 1602, servo, stepper motor, piezo buzzer, speaker.
- No event-specific info in this deck: no venue Wi-Fi names or passwords, no hackpack contents, no hackathon rules.


### Steps

- Download Arduino IDE from https://www.arduino.cc/en/software: choose 'Windows Win 10 or newer (64-bit)', click DOWNLOAD, run it, click Install (default folder is fine), then click Finish with 'Run Arduino IDE' ticked.
- File > Preferences (Ctrl+Comma) > 'Additional boards manager URLs': paste https://espressif.github.io/arduino-esp32/package_esp32_index.json and click OK.
- Click the Boards Manager icon (second icon on the left sidebar), type 'esp32', and click INSTALL on 'esp32 by Espressif Systems'. Not the 'Arduino ESP32 Boards' entry.
- Unplug everything from the board while wiring. Then plug a micro-USB data cable into the port labelled 'UART' on the board and into the laptop.
- Click the top dropdown 'Select Board' > 'Select other board and port...'. Under BOARDS type 'esp32s3 dev' and pick 'ESP32S3 Dev Module'. Under PORTS pick the COM port (e.g. 'COM4 Serial Port (USB)'). Click OK.
- If no port appears: install the CP210x driver from the Silabs link, then unplug and replug. (General tip, not from the deck: Windows Device Manager > 'Ports (COM & LPT)' should list a 'Silicon Labs CP210x' entry. If nothing appears there, try another cable.)
- Test: enter the Hello World sketch (Serial.begin(115200); Serial.println(...); delay(500);). Click the checkmark (Verify), then the right arrow (Upload).
- Tools > Serial Monitor (Ctrl+Shift+M), set the baud dropdown to '115200 baud', and you should see the printed text.
- For ESP-NOW: copy Program 1 from Wokwi into Arduino IDE and upload it to each real board. Note each MAC from Serial Monitor. Paste the receiver's MAC into the sender sketch's broadcastAddress[]. Upload the sender sketch to board A (button on GPIO38) and the receiver sketch to board B (LED and resistor on GPIO42). Press the button on A and the LED on B changes.


### Gotchas

- Slide 8's screenshot shows 'ESP32 Dev Module' in the board box, but the instruction (slide 7) is 'ESP32S3 Dev Module'. Use ESP32S3 Dev Module. The plain ESP32 one is the wrong chip and uploads will fail.
- The slides say to 'run Program 1 on Wokwi' to get your MAC, but Wokwi is a browser simulator and would only show a fake MAC. To get your REAL board's MAC, copy the code into Arduino IDE, upload it to the physical board and read Serial Monitor.
- The ESP-NOW sender has someone else's receiver MAC (64:e8:33:5d:0f:84) hard-coded. If you don't replace it with your receiver's MAC, nothing arrives.
- ESP-NOW needs TWO ESP32 boards. Check how many your team gets in the hackpack.
- The sender's button uses INPUT_PULLUP, so the reading is reversed (pressed = false/LOW). The earlier single-board button example uses an external pull-down, where pressed = HIGH. Don't mix the two wirings.
- Code on the programming slides is pseudo-code and won't compile as typed. 'True'/'False' must be lowercase 'true'/'false', and the for-loop example has a comma where a semicolon belongs: 'i < 5, i++' should be 'i < 5; i++'. Copy working code from the Wokwi links, not from slide images.
- Repeated warnings in the deck: always disconnect the board while building the circuit, always use a resistor with an LED (on its short/negative leg in the ESP-NOW slide), and check part ratings with Ohm's Law.
- Serial Monitor baud must match Serial.begin (115200), or you'll see garbage or nothing. 'Hello world' prints only once at startup, so you may only see the repeating 'I am ESP32' line.
- Charge-only USB cables power the board but no COM port appears.
- General ESP32-S3 tips, NOT from the deck: (1) If you plug into the 'USB' port instead of 'UART', set Tools > 'USB CDC On Boot' > Enabled or Serial Monitor stays blank. (2) If upload says 'Failed to connect', hold BOOT, tap RESET, release BOOT, and upload again. (3) ADC2 pins (GPIO11-20) can't do analogRead while Wi-Fi or ESP-NOW is running, so put analog sensors such as the LDR on ADC1 pins GPIO1-10. (4) On ESP32-S3 boards with octal PSRAM (e.g. N8R8 or N16R8 modules), GPIO35-37 are taken, so the deck's GPIO35 button example may not work. Use another pin.
- The deck teaches no way to get sensor data to an AI model, laptop or cloud (no Wi-Fi/HTTP/MQTT). ESP-NOW alone won't give you the 'AI' part, so plan that link separately.


### Links

- https://www.arduino.cc/en/software : Arduino IDE download
- https://espressif.github.io/arduino-esp32/package_esp32_index.json : URL to paste into 'Additional boards manager URLs'
- https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers?tab=downloads : CP210x USB-to-UART driver (needed if no COM port shows up)
- https://wokwi.com/projects/416072162655647745 : Blink LED on GPIO2 (simulator plus code; not opened, described from the slide)
- https://wokwi.com/projects/416072541098314753 : button on GPIO35 controls LED on GPIO2 (not opened, described from the slide)
- https://wokwi.com/projects/415711191357714433 : MAC address Program 1 (esp_wifi_get_mac)
- https://wokwi.com/projects/415711330554094593 : MAC address Program 2, fallback (esp_read_mac, prints the Station MAC 'for ESP-NOW')
- https://wokwi.com/projects/415759637690847233 : ESP-NOW SENDER (button on GPIO38; paste receiver MAC here)
- https://wokwi.com/projects/415759650411127809 : ESP-NOW RECEIVER (LED on GPIO42)


**Gaps (what couldn't be read):** Slide 38 ('ESP-NOW') is just a blank grey box. It was probably an embedded video or animation that didn't survive the PDF export (I extracted the image and it is plain grey), so the deck's own explanation of how ESP-NOW works is missing. Slide 11 says 'Link to these slides:' and slide 43 says 'Feedback Form', but neither has a URL, hyperlink or QR code in this PDF. The 'Data Type' box on slide 25 is empty. I did not scan the QR codes. Each has its URL printed next to it, and I assumed they match. The two Wokwi URLs on slides 32-33 (blink and button) are printed text, not clickable links; I read them off the slide images and didn't open them. For the 4 Wokwi pages I did open, I only got summaries of the code (pins, libraries, logic), not the full code.


## Sensor kit guide (Cytron 37-in-1 kit, used with the ESP32-S3)

**What it is:** A short beginner guide with one step per module in the generic 37-in-1 kit (the same kit Cytron sells). Each step has 1 to 3 sentences and a downloadable Arduino Uno example sketch (.ino). The text has no pinouts, voltages or wiring diagrams, and pin numbers only show up inside the code. The author says "none of the provided codes are mine." It is useful for identifying each board and for starter code. It is not enough on its own for an ESP32-S3.

**Relevance to us:** high


### Key points

- HOW TO READ THE GUIDE: it targets a 5V Arduino Uno. Its example code uses Uno pin names (A0, A5, 3, 8, 10, 11), an LED on pin 13, readings from 0 to 1023, and Serial at 9600 baud. None of these carry over to the ESP32-S3 directly. The ESP32 uses GPIO numbers (the numbers printed next to each pin), and its analog readings run from 0 to 4095. [Guide + General knowledge]
- RULE 1: power every sensor module from the board's 3V3 pin, not 5V. The only exception is the relay's '+' pin. ESP32-S3 pins only take 3.3V. A module powered from 5V can send up to 5V back into a pin and damage it. Every module below is rated to work at 3.3V: DHT11 3.3-5.5V, DS18B20 3.0-5.5V, thermistor 3.3-5V, digital thermistor 3.3-5.5V, LDR 3.3-5V, sound 3.3-5.5V, flame 3.3-5.5V, reed 3.3-5V, IR receiver 2.7-5.5V. [Voltage ranges: arduinomodules. 5V risk: General knowledge; the arduinomodules KY-018 page also says 'do not apply 5 V to the signal or VCC pin']
- RULE 2: connect analog sensors only to ADC1 pins: GPIO1, 2, 4, 5, 6, 7, 8, 9 or 10. On the ESP32-S3, ADC1 covers GPIO1-GPIO10 and ADC2 covers GPIO11-GPIO20. Wi-Fi also uses ADC2, so analog reads on GPIO11-20 can fail while Wi-Fi is on, and your project needs Wi-Fi to send data to the AI. [Espressif ADC docs and FAQ]. Skip GPIO3 as well: it is ADC1 but also a 'strapping' pin that affects boot. [General knowledge]
- RULE 3: wherever guide code uses 1024 or 1023 (the Uno's maximum reading), change it to 4095. By default the ESP32 reads roughly 0 to 3.1V, and its readings are a bit noisy and non-linear, so average several readings. analogReadMilliVolts(pin) returns a calibrated millivolt value. [General knowledge]
- RULE 4: pins to avoid for sensors. GPIO0, 3, 45 and 46 are strapping pins. GPIO19 and 20 are the USB data lines. GPIO43 and 44 carry Serial Monitor traffic. [all General knowledge]. GPIO35-37 are reserved on boards with octal flash/PSRAM. The built-in RGB LED sits on GPIO38 on DevKitC-1 v1.1 and GPIO48 on v1.0, and there is no 'pin 13' LED. [Espressif]. Safe for on/off (digital) sensors: GPIO4-18, 21, 39-42 and 47.
- RULE 5: wire by the letters printed on each board, not by pin position. Clone boards differ. Several guide commenters say the pins are mislabelled on many modules. [Guide comments + arduinomodules]. Three-pin boards are usually 'S' (signal to a GPIO), middle '+' (to 3V3) and '-' (to G/GND). Four-pin boards are 'G, +, DO, AO': DO is an on/off output and AO is a variable number. [arduinomodules]
- BOARD NAMES: Cytron's boards are probably printed with HW-xxx numbers rather than KY-xxx. A guide commenter (unverified) posted this mapping: HW-507 = temp & humidity (DHT11), HW-506 = 18B20 temp, HW-498 = analog temp (thermistor), HW-503 = digital temp, HW-486 = photoresistor, HW-485 = 'large sound microphone', HW-496 = 'high sensitive microphone', HW-491 = flame, HW-484 = 'magnet-ring reed switch', HW-497 = 'magnetic reed spring', HW-482 = relay, HW-489 = IR transmit, HW-490 = IR receive. [Guide comment]
- DHT11 TEMPERATURE + HUMIDITY (KY-015). [Guide step 29] 'can monitor the temperature and humidity. Since it's so small it's not very effective in larger area's'. The guide's code ('//KY015 DHT11') uses data pin 8 with hand-written timing code and no library, and a commenter says it 'just hangs up' on the first loop. [arduinomodules] Digital output (data sent as a coded signal on one wire). Pins: S = data, middle = + (3.3-5.5V), - = GND. A 1k pull-up resistor is already on the board. Range 0-50°C at ±2°C, 20-90% RH at ±5%, and at most one new reading per second. Library: Adafruit 'DHT sensor library' plus 'Adafruit Unified Sensor'. ESP32-S3: S to any normal GPIO (e.g. GPIO4), + to 3V3. Use the library example instead of the guide's code. This is the easiest 'room climate' sensor in the kit.
- DS18B20 TEMPERATURE (KY-001, '18B20 temp'). [Guide step 12, 'Temperature Sensor'] The text says it 'outputs a analog signal' and 'is accurate'. That is wrong: the step's code (Temp.ino) uses the OneWire library on pin 10 and checks for a 'DS18B20 family device', so the sensor is digital. [arduinomodules] Digital, 1-Wire protocol. Pins: S = data, + = 3.0-5.5V, - = GND. A 4.7k pull-up is on the board. Range -55 to +125°C, ±0.5°C between -10 and +85°C, 9-12-bit resolution. Libraries: 'OneWire' (PJRC) + 'DallasTemperature' (Miles Burton). ESP32-S3: S to any normal GPIO, + to 3V3, no level shifting needed. This is the most accurate temperature sensor in the kit. [General knowledge] Several DS18B20s can share one wire. [Community forum reports] Some ESP32 core versions have OneWire compile errors or 'finds 0 devices'. The 'OneWireNg' library is the usual workaround.
- ANALOG THERMISTOR (KY-013, 'analog temp'). [Guide step 18] 'acts as a variable resistor (NTC/PTC). As temperature increases, the sensor will decrease it's voltage output... we can calibrate the sensor'. Its code (Analog_Temp.ino) reads A5 and converts with a formula that has 10000.0 and 1024.0 hard-coded. [arduinomodules] Analog output: a 10k NTC thermistor plus a 10k fixed resistor. Pins: S = signal, middle = + (3.3-5V), - = GND. The S and - labels are sometimes swapped; if the reading falls when you warm the sensor, swap those two wires. No library needed. ESP32-S3: S to an ADC1 pin (GPIO1-10), + to 3V3, and change 1024.0 to 4095.0. arduinomodules' ESP32 example uses GPIO34, which only applies to the original ESP32, not the S3. [General knowledge] Expect only ±1-2°C without calibration. Use the DS18B20 when accuracy matters.
- DIGITAL THERMISTOR (KY-028, 'digital temp'). [Guide step 20] 'the same temperature sensor as stated in a previous step, but this one outputs a digital signal'. The guide's code (Digital_Temp.ino) is a OneWire sketch, which is wrong for this board and won't work with it. [arduinomodules] The board is a thermistor plus an LM393 comparator chip. Pins: G, +, A0, D0, at 3.3-5.5V. D0 flips HIGH/LOW when the temperature crosses a threshold you set with the small blue screw (trimmer potentiometer). A0 gives a relative, inverted number, and the screw does not change it. It does not use OneWire. ESP32-S3: + to 3V3, D0 to any GPIO (works as an 'over-temperature alarm'), and A0 to an ADC1 pin if you want a value.
- PHOTORESISTOR / LDR (KY-018). [Guide step 23] 'The resistance value depends on the amount of light... This could be used to switch on a light when it becomes dark.' Its code ('//KY018') reads A5. [arduinomodules] Analog output: an LDR plus a 10k resistor. Pins: S, middle = + (3.3-5V), - = GND. Brighter light gives a higher reading; if yours is reversed, swap S and -. No library needed. ESP32-S3: S to an ADC1 pin, + to 3V3, readings 0-4095. [General knowledge] It shows relative brightness, not calibrated lux. Good for 'lights on in daylight / empty room' waste detection.
- SOUND MODULES: BIG (KY-037) AND SMALL (KY-038). [Guide steps 13 and 19] Each 'outputs both a analog signal as well as a digital signal', for example for a clap on/clap off switch, and 'is very useful with the relay module'. The small one 'is exactly the same as his larger brother'. Code: analog on A0, digital on pin 3 (HIGH = sound detected). [arduinomodules] An electret microphone plus an LM393 comparator, 3.3-5.5V, about 0.5mA. Pins: AO, G, +, DO. The screw sets only the DO trigger level, not AO. There is no amplifier, so it mainly reacts to loud, sudden sounds close by, and it 'can't record sound or measure exact decibel (dB) levels'. KY-037 is the more sensitive one. No library needed. ESP32-S3: AO to an ADC1 pin, DO to any GPIO, + to 3V3. [General knowledge] For a loudness number, read AO quickly for about 50ms and use the difference between the highest and lowest values. That works as a rough 'is anyone in the room' signal.
- FLAME SENSOR (KY-026). [Guide step 2] 'used for short range fire detection... for safety or to monitor projects.' Its code reads A0 and splits 0-1024 into three bands: '** Close Fire **' (under about 1.5 ft), '** Distant Fire **' (about 1-3 ft) and 'No Fire'. [arduinomodules] An infrared phototransistor that responds to 760-1100nm, roughly a 60° view and 60-100cm range, 3.3-5.5V. Pins: G, +, D0, A0. D0 is usually active-LOW (goes LOW when it sees a flame), and A0 drops as the flame gets closer. Sunlight, incandescent bulbs and halogen lamps can falsely trigger it. ESP32-S3: + to 3V3, A0 to an ADC1 pin, and change 1024 to 4095 in the guide's map().
- REED SWITCH (KY-025) AND MINI REED (KY-021). [Guide steps 27 and 33] 'a switch that needs a magnet in front of it to switch on or off'. The mini version 'works the same way'. Code: digitalRead on pin 3. [arduinomodules] KY-025 has a comparator and four pins: G, +, D0, A0, at 3.3-5V. D0 goes HIGH when a magnet is near, and A0 only swings between two levels. KY-021 is a bare reed switch with three pins and digital output only. No library needed. ESP32-S3: signal to any normal GPIO, + to 3V3. [General knowledge] Good as a 'window or door left open while the aircon runs' detector.
- IR RECEIVER (KY-022) AND IR EMITTER (KY-005). [Guide step 30] The receiver 'can be used with the IR Emitter' or 'in combination with a TV remote'. Its code uses the IRremote library from 2009 (Ken Shirriff) with RECV_PIN 11 and the old IRrecv/decode_results commands. [Guide step 24] For the emitter, 'No code has been provided'. [arduinomodules] The receiver uses an 1838 chip (38kHz), 2.7-5.5V. Pins: S, unmarked middle = +, - = GND, and the order of the outer pins varies. Library: IRremote 4.x with '#include <IRremote.hpp>'. Old 2.x code 'no longer compiles', so use IrReceiver.begin() and IrReceiver.decode(). It supports ESP32. [General knowledge] Green idea: record your aircon remote's codes with the receiver, then have the ESP32 send them through the emitter so the AI can change the aircon setting. The 'IRremoteESP8266' library (it also runs on ESP32) knows many aircon protocols. The bare IR LED only reaches about 1m.
- RELAY (KY-019). [Guide step 7] Used 'to switch high voltage applications using a lower voltage... You apply a small voltage (5V) to one side of the relay and it will switch the other side on or off.' Its code ('//KY019 5V relay module') drives pin 10, 'active high', switching on and off every second. [arduinomodules] Relay part: Songle SRD-05VDC-SL-C. Pins: S, +, - on the input side, and NO/COM/NC on the switching side. It turns on when S is HIGH, and 'a 3.3V signal is enough to trigger' it, but the coil needs 5V on '+' (about 71mA). Rated 10A at 250VAC or 10A at 30VDC. No library needed. ESP32-S3: + to the board's 5V pin (fine when the board is powered by USB), - to G, S to any GPIO. This is the one module that goes on 5V. [arduinomodules + General knowledge] Don't wire mains (wall-socket) power at the hackathon. For the demo, switch a low-voltage load such as a USB fan or LED strip.
- WHAT'S MISSING FOR GREEN INTELLIGENCE [General knowledge]: nothing in the kit measures electricity use (no current sensor) or air quality/CO2. An energy project would have to estimate waste from proxies: temperature, humidity, light, sound (occupancy), reed (window open), relay (switching loads) and IR (aircon control). The AI part would then sit in software on top of those readings.


### Steps

- (Not in the guide; general knowledge plus Espressif docs.) 1. Identify each board: read the tiny print (HW-xxx or KY-xxx) and the pin letters, and compare with the guide's photos or the HW list in key_points.
- 2. Breadboard wiring for a 3-pin module: '-' to a G (GND) pin, middle '+' to a 3V3 pin, 'S' to a GPIO (an ADC1 pin from GPIO1-10 if the sensor is analog). For a 4-pin module: G to G, + to 3V3, DO to any GPIO, AO to an ADC1 pin. Unplug USB while you change wires.
- 3. Example pin plan (my suggestion, so you don't clash): DHT11 S to GPIO4; DS18B20 S to GPIO5; LDR S to GPIO1; sound AO to GPIO2 and DO to GPIO6; flame A0 to GPIO7; analog thermistor S to GPIO8; reed D0 to GPIO15; IR receiver S to GPIO16; relay S to GPIO17 (+ to 5V).
- 4. Plug the USB cable into the port marked 'UART' (Espressif calls it the USB-to-UART port). In Arduino IDE pick Tools > Board > esp32 > 'ESP32S3 Dev Module', then Tools > Port > the new COMx. If you use the other port, marked 'USB', also set Tools > 'USB CDC On Boot' > 'Enabled' or Serial Monitor will show nothing.
- 5. After kick-off, test one sensor with a library example. For instance, open File > Examples > DHT sensor library > DHTtester, set DHTPIN to your GPIO and DHTTYPE to DHT11, click Upload (the arrow), then open Tools > Serial Monitor and set the baud rate to match Serial.begin() in the code.
- 6. If the upload fails or hangs on 'Connecting...', hold the BOOT button, press and release RST, then release BOOT and upload again. [Espressif: 'Holding down Boot and then pressing Reset initiates Firmware Download mode.']
- 7. When you reuse the guide's code, change the pin numbers to GPIO numbers and 1024/1023 to 4095, remove the pin-13 LED lines, and use the libraries listed above in place of its hand-written DHT11 code and old IRremote code.


### Gotchas

- The guide mislabels two sensors. Step 12 'Temperature Sensor' says analog, but its code is the digital DS18B20 (OneWire). Step 20 'Digital Temperature Sensor' ships OneWire code, but that board (KY-028) is a thermistor with an on/off comparator, so the code won't work with it.
- Reed_Switch.ino from the guide won't compile as downloaded. It has a stray word 'SunFounder' just before loop()'s opening '{'. Delete that word.
- The guide's DHT11 code (Temp_and_Humidity.ino) uses hand-timed code, and a commenter reports it hangs. Use the Adafruit DHT library. The DHT11 also gives at most one reading per second and is only ±2°C / ±5% RH.
- The guide's IR_Receiver.ino uses the 2009 IRremote commands (IRrecv, decode_results), which 'no longer compile' on IRremote 4.x [arduinomodules].
- Pin labels vary between clone boards and are sometimes wrong (guide comments). On the analog thermistor the S and - pins are sometimes swapped: if the temperature goes down when you warm the sensor, swap them [arduinomodules].
- Powering a sensor from 5V can push 5V into an ESP32-S3 pin and damage it. Use 3V3 for every sensor; only the relay's '+' goes to 5V. [General knowledge]
- Analog sensors on GPIO11-20 (ADC2) give failed reads while Wi-Fi is on. Use GPIO1-10 (ADC1) [Espressif].
- Many online 'ESP32' tutorials, including arduinomodules' examples, use GPIO32-39 or GPIO34 for analog. Those numbers are for the original ESP32 and are wrong on the ESP32-S3.
- The sound modules are not decibel meters. They only react to loud, close, sudden sounds, and the screw changes only the DO trigger level [arduinomodules].
- The flame sensor is falsely triggered by sunlight, incandescent bulbs and halogen lamps [arduinomodules]. Check whether open flames (lighters) are allowed at the venue before testing it there.
- The relay coil needs 5V and about 71mA [arduinomodules]. Avoid mains wiring at the hackathon.
- There is no magnet in the Cytron kit list, so bring one for the reed switch and hall sensors.
- OneWire (DS18B20) has known compile or 'no devices found' problems with some ESP32 Arduino core versions [community forum reports]. If you hit them, try the 'OneWireNg' library.
- The guide's sketches use Serial.begin(9600). The Serial Monitor's baud setting must match or you'll see garbage. Most ESP32 examples use 115200.


### Links

- https://www.instructables.com/Arduino-37-in-1-Sensors-Kit-Explained/ : the guide (2016, one step per module plus .ino downloads; open it in a normal browser)
- https://sg.cytron.io/p-37-in-1-sensors-kit-for-arduino : Cytron kit page with the full 37-item list; gives no voltage and doesn't mention ESP32 or 3.3V
- https://images-eu.ssl-images-amazon.com/images/I/C1lrpIfADaS.pdf : extra reference PDF linked by Cytron (about 80 pages, Chinese-language; I couldn't read its text)
- Guide example code, most relevant files: DHT11 https://content.instructables.com/FUH/UAK5/IOSPBE8N/FUHUAK5IOSPBE8N.ino ; DS18B20 (Temp.ino) https://content.instructables.com/F4O/JY09/IOSPB5DU/F4OJY09IOSPB5DU.ino ; analog thermistor https://content.instructables.com/FVX/CEXL/IOSPB8NW/FVXCEXLIOSPB8NW.ino ; photoresistor https://content.instructables.com/FON/Z5R7/IOSPBB9K/FONZ5R7IOSPBB9K.ino ; big sound analog https://content.instructables.com/FN9/RFP1/IOSPB65A/FN9RFP1IOSPB65A.ino ; big sound digital https://content.instructables.com/FWI/S4RF/IOSPB659/FWIS4RFIOSPB659.ino ; flame https://content.instructables.com/FCL/IBMF/IOSPAXU6/FCLIBMFIOSPAXU6.ino ; relay https://content.instructables.com/FW0/1R3S/IOSPB09F/FW01R3SIOSPB09F.ino ; IR receiver https://content.instructables.com/FXI/QRTR/IOSPBEOD/FXIQRTRIOSPBEOD.ino ; reed https://content.instructables.com/FL9/L94M/IOSPBD5X/FL9L94MIOSPBD5X.ino
- https://arduinomodules.info/ky-015-temperature-humidity-sensor-module/ : DHT11 pinout, voltage, library, ESP32 notes
- https://arduinomodules.info/ky-001-temperature-sensor-module/ : DS18B20 pinout, libraries, works at 3.3V
- https://arduinomodules.info/ky-013-analog-temperature-sensor-module/ : thermistor pinout, swapped-pin warning, formula
- https://arduinomodules.info/ky-028-digital-temperature-sensor-module/ : digital thermistor (comparator, not OneWire)
- https://arduinomodules.info/ky-018-photoresistor-module/ : LDR pinout, ESP32 notes
- https://arduinomodules.info/ky-037-high-sensitivity-sound-detection-module/ : sound module limits, KY-037 vs KY-038
- https://arduinomodules.info/ky-026-flame-sensor-module/ : flame sensor wavelength, range, false triggers
- https://arduinomodules.info/ky-025-reed-switch-module/ : reed switch, KY-025 vs KY-021
- https://arduinomodules.info/ky-019-5v-relay-module/ : relay ratings, 3.3V trigger, 5V coil, safety
- https://arduinomodules.info/ky-022-infrared-receiver-module/ : IR receiver, IRremote 4.x API change
- https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html : official DevKitC-1 pin table (ADC1/ADC2 per GPIO), USB ports, BOOT/RST, RGB LED GPIO38
- https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/adc.html : Espressif FAQ: ADC2 reads can fail while Wi-Fi is on; use ADC1
- https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32s3/api-reference/peripherals/adc.html : ESP32-S3 ADC1 = GPIO1-10, ADC2 = GPIO11-20
- https://www.arduino.cc/en/software : Arduino IDE download
- https://espressif.github.io/arduino-esp32/package_esp32_index.json : boards manager URL for ESP32 support (from general knowledge, not from the guide)
- https://docs.keyestudio.com/projects/KT0193F/en/latest/KT0193F.html : another vendor's 37-in-1 kit tutorial site (similar modules; I didn't read it)
- https://tkkrlab.nl/wiki/Arduino_37_sensors : pinout wiki linked in the guide comments; now dead (redirects to tkkrlab.com, which returns 404)


**Gaps (what couldn't be read):** Plain WebFetch returned only the page title, so I loaded the page in a headless browser (Playwright) and got all of the text plus the relevant .ino files. I did not look at the guide's module photos, which are its only visual identification aid; the HW-number list comes from a reader comment and is unverified. I couldn't read the text of the Cytron-linked Amazon PDF (about 80 pages, Chinese-language, compressed binary). The tkkrlab pinout wiki from the comments is dead (404), and the Jaycar and LinkSprite links in the comments are cut off. I skipped the .ino files for modules not relevant here (joystick, LEDs, buzzers and so on). Nothing was tested on real hardware. (A temporary browser log folder this created has since been deleted.)


## Computer Vision workshop write-up (talks.s-anand.net)

**What it is:** This is a write-up, not a slide deck, of Anand S's 55-minute SUTD Computer Vision workshop on 21 Nov: a recording, a transcript and an annotated story. Students spent about an hour asking AI coding agents to build webcam gesture apps that run in the browser and are published as static web pages. It has nothing on ESP32, hardware or energy. What the team can use is a free way to get camera-based AI working (MediaPipe in the browser, no API key) and a set of design lessons.

**Relevance to us:** medium


### Key points

- What was taught: guess first, then test. A survey asked students to predict what AI can do with images, then showed the experiments. Next came a demo of an agent choosing the vision models itself. Then 1 hour of building, and a discussion of where your edge is when anyone can build this in an hour.
- Experiment 1: a text-only model can rebuild tiny 8x8 images written out as text. The best model, GPT-6 Sol, rebuilt all 7, but only with reasoning turned on, and it took about 45 s and 4-7 US cents per image. The source's verdict is that attaching a real image to a vision model is cheaper and more reliable. No use for the team.
- Experiment 2: vision models watching a rocket-launch video, one frame every 5 s. They read numbers shown on screen 100% correctly (260 of 261: clock, altitude, speed). They got only 72% on what the rocket was physically doing ('near guesswork'). Takeaway: AI is reliable at reading displays and numbers, weak at judging physical events.
- Experiment 3: counting objects in photos (stamps, books, bottle caps). The specialist model CountGD had 3.7% average error; the best general AI, Gemini 3.8 Flash, had 4.5%; the other 8 AIs had 9-62%. Of 12 answers where an AI said it was at least 90% sure, 8 were wrong. Specialist models still matter, and an AI's confidence is not a guide.
- Agent picks the model: Anand gave Claude Code a goal (score my push-ups, find the best library, output one HTML page with lines drawn to prove each score, compare the approaches). It tried RTMPose, ViTPose, a YOLO pose model, MediaPipe and two Gemini models, then used the median of several as an ensemble. Lesson: you don't need to know which vision library to use; ask the agent to compare options and show the evidence on screen.
- What students built (all in the browser): camera, then landmarks (21 points per hand, several hundred on a face), then a gesture (pinch, tilt, blink, smile), then an action. A pinch is just the distance between landmark 4 (thumb tip) and landmark 8 (index fingertip). The 10 apps included a spell game, a chemistry lab, a motorbike game, two musical instruments, face-controlled games, a gesture collector and an emotion tracker.
- Tools the apps used: HandSymphony loads MediaPipe Tasks Vision 0.10.14 from https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14 and the free model https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task (HandLandmarker, runningMode VIDEO, numHands 2, camera at 640x480). GestureLens uses MediaPipe hands; Emotion Tracker moved from face-api to MediaPipe Face Landmarker (478 landmarks plus 52 blendshapes, about 4 MB model and 14 MB runtime).
- API keys and payment: MediaPipe runs free on your own computer in the browser, with no API key or account. Hosting on GitHub Pages, Vercel or Netlify was free. Cloud vision AI models (GPT-6, Claude Sonnet 5.5, Gemini 3.8 Flash) need an API key and cost money; one experiment cost $2.41 for 218 calls. The source doesn't say which coding agent students used or whether it was paid.
- Six design lessons: (1) the meaning you give a gesture is the product, because the detector is free; (2) yes/no gestures need two thresholds and a hold time; (3) continuous signals need smoothing and calibration to the person; (4) sometimes speed matters, so measure camera delay; (5) a no-camera fallback (keyboard or mouse) is a feature; (6) say what the signal doesn't mean (a smile is not happiness).
- Example thresholds from the page's pinch demo (illustrative): pinch starts when the gap is below 25% of hand size and ends above 40%, with a 100 ms hold. A single 30% line fired many false pinches from one shaky hand.
- Closing message: an hour's demo is not your edge. What judges and employers value is what failed, how you fixed it (after testing on a stranger) and an unusual use nobody else thought of. The suggested workflow: predict, pick a surprising mapping, build and deploy with a no-camera fallback, hand it to a stranger, fix the hardest moment, record the evidence.
- Ways to add creative AI to a Green Intelligence ESP32 project (the source has no green or ESP32 ideas; these are applications of its findings): (a) point a phone or laptop camera at an electricity meter, aircon panel or appliance display and have a vision AI read the numbers and log usage, which fits experiment 2; (b) presence detection with MediaPipe face or hand tracking, so the ESP32 dims LEDs or turns off loads when nobody is at the desk; (c) gesture control of the ESP32 device, e.g. a pinch to toggle a relay or LED and a hand-height 'dimmer'; (d) camera counting (people in a room, or recyclables) to drive energy decisions, using a specialist model where accuracy matters; (e) the push-up approach: have the agent compare 2-3 AI models and show the evidence on a dashboard, which reads well as 'creative use of AI'.


### Steps

- These steps are for Saturday after the official 9am start. Before then, only install and explore.
- 1. Open your AI coding assistant and ask for one static HTML file with no build tools. For example: 'Make a single index.html that uses MediaPipe Tasks Vision from https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14 with the hand_landmarker.task model to track my hand on the laptop webcam. Draw the 21 landmarks. Detect a pinch (landmark 4 near landmark 8) using two thresholds (start below 25% of hand size, end above 40%, hold 100 ms). On pinch, do X. Add a keyboard or mouse fallback so it works without a camera.'
- 2. Save the file as index.html in a new empty folder. Open a terminal in that folder, run python -m http.server 8000, then open http://localhost:8000 in Chrome or Edge. Click start and allow the camera. (Not from the source: browsers only allow the camera on https pages or on localhost, so a local server is safer than double-clicking the file.)
- 3. Test it on someone who hasn't seen it, and watch where they hesitate. Ask the agent to adjust thresholds, add calibration (e.g. 'relax for 2.5 s' like Emotion Tracker) and add on-screen instructions.
- 4. To publish (the workshop's requirement; these GitHub menus are general knowledge, not from the source): create a new public repository on GitHub, upload index.html, go to Settings > Pages, set Source to 'Deploy from a branch', choose branch main and folder / (root), then Save. The link is https://<username>.github.io/<repo>/.
- 5. Connecting to the ESP32 is not covered by this workshop. Use the Electronics (ESP32 wireless) materials for that. Two common options, from general knowledge: the ESP32 runs a small Wi-Fi web server and the page sends it requests, or the page talks to the ESP32 over the USB cable using Web Serial in Chrome or Edge.


### Gotchas

- The workshop ran in a browser on laptops. There was no ESP32, no Python CV setup and no step-by-step code tutorial. The 'how' was 'describe it to an AI agent', and the build hour itself was not recorded.
- Several things Anand said in the room are wrong according to the published results, and the page flags them. He said YOLO-World counted well, but it actually detected nothing (100% error) and CountGD was best. He named older models than the ones actually tested. Rely on the linked results pages, not the transcript.
- An AI's confidence is not correctness. GPT-3.5 confidently invented a Friends episode, and in counting, 8 of 12 answers where an AI said it was at least 90% sure were wrong. Show evidence on screen rather than trusting a confident answer.
- Video AI reads numbers on a screen well but judges physical events poorly (72%). Design around reading displays, not interpreting messy real-world action.
- Camera measurements shift if the camera's height, distance, tilt, clothing or light changes. In the push-up project a reviewing agent flagged this. Fix the camera in one marked spot for the demo.
- A single on/off threshold fires repeatedly from a shaky hand. Use two thresholds plus a short hold. Lighting and hand angle also change recognition (GestureLens's own caveat).
- Running heavy pose models locally made Anand's computer overheat and crash twice. Lightweight MediaPipe in the browser is the safer choice for a laptop.
- Build a no-camera fallback (keyboard or mouse). 7 of the 10 apps had one, and it saves a live demo if the venue lighting or camera fails.
- Not from the source: a page served over https (e.g. GitHub Pages) is usually blocked from sending requests to a plain http:// ESP32 address on local Wi-Fi (the browser's 'mixed content' rule). For an ESP32 Wi-Fi link, run the page from localhost or use Web Serial over USB.


### Links

- https://talks.s-anand.net/2026-11-21-sutd-cv-workshop/ - the workshop page
- https://talks.s-anand.net/2026-11-21-sutd-cv-workshop/transcript.md - full transcript
- https://github.com/sanand0/talks/releases/download/talks/2026-11-21-sutd-cv-workshop.opus - 55 min audio
- https://github.com/sanand0/research/blob/main/push-ups/prompts.md - example prompts asking an agent to pick and compare vision models
- https://sanand0.github.io/research/push-ups/ - Push-up Form Lab, the result (pose models plus ensemble)
- https://handsymphony.vercel.app/ - student app; clean MediaPipe hand-tracking example with pointer fallback
- https://gesturelens-zeta.vercel.app/ - student app; 24 hand gestures, MediaPipe
- https://emotion-tracker-ashen.vercel.app/ - student app; MediaPipe Face Landmarker, calibration, good design notes
- https://airwave-gesture-studio.hazylotus16.chatgpt.site/ - student app; pinch-to-play instrument with keyboard fallback
- https://spatial-mirror.pages.dev/pottery - two-hand gesture demo (MediaPipe)
- https://spatial-mirror.pages.dev/proton-party - multiplayer phone-camera gesture demo (join by QR code)
- https://hrmiitm.github.io/llm-counting-benchmark/insights.html - counting benchmark: specialists vs AI models
- https://atharva-729.github.io/clef-video-probe/ - video AI experiment (reads on-screen numbers well)
- https://atharva-729.github.io/base64-image-probe/ - the image-as-text experiment (curiosity only)
- https://github.com/sanand0/lightwell - instructor's camera compositor (virtual camera), experimental
- https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14 - the MediaPipe library URL used by HandSymphony
- https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task - free hand-tracking model file


**Gaps (what couldn't be read):** I did not view the images or video clips (the comic summary, screenshots and post-workshop demo clips), and I did not listen to the audio; I read the full transcript instead. I saw the interactive parts (pinch slider, survey charts) only as text. The build hour was not recorded, so there is no record of what students typed to their agents. I did not open the live form at forms.s-anand.net, which the transcript calls the link for all of the day's material and which may hold extra content. I checked the code of only 3 of the 10 student apps; Air Chemistry Lab and Pottery load their code separately, so their libraries are unconfirmed.


## CAD workshop slides (REDESIGN FOR 3DP.pdf)

**What it is:** These are the slides from the 21 Nov CAD workshop, titled "All about CADing - Design for Manufacturing: Designing a Headphone Hook". It is a click-by-click Autodesk Fusion (Fusion 360) tutorial for designing a 3D-printable headphone hook, ending with how to export the model to Bambu Studio and print it on a Bambu Lab P1S. Nothing in it is about sign language, so the organisers' "for those doing the sign language app" message probably went with a different file or was pasted by mistake.

**Relevance to us:** medium


### Key points

- Software in the deck: Autodesk Fusion (also called Fusion 360) for designing, and Bambu Studio for turning the design into a print file. The SolidWorks link is only for practice drawings, which the slides say you can recreate in Fusion.
- Printer at the hackathon: Bambu Lab P1S. The photo shows it with the AMS, a 4-spool filament box on top. The slide reads: 'You will be using this printer during the hackathon, so remember to setup your slicer for this printer.'
- Path from design to printer: Fusion model -> export as STL (a standard 3D-model file format) -> open the STL in Bambu Studio -> Bambu Studio makes the print file -> send it to the P1S.
- Design rule 1, use Parameters: Modify > Change Parameters > '+'. Use them for dimensions you will change often, dimensions that depend on each other, and dimensions shared between parts. The slide's example is Name 'gap', Unit mm, Expression 56. For a case, this is where you would put the board size and wall thickness, so the whole case updates when you change one number.
- Design rule 2, fully constrain every sketch ('ONLY WINNERS CONSTRAINT SKETCHES'): lines turn from blue to black once fully constrained, and then the design doesn't fall apart when you change a dimension.
- Design rule 3, round off and soften edges: put a 7 mm Fillet on the bends of the hook and a 1 mm Chamfer on the outer faces ('Keep your prints comfortable to hold! Chamfer shaves down sharp edges').
- Wall thickness used in the example is 7 mm (sketch Offset = 7 mm). That suits a hook that has to carry weight. The deck gives no general minimum wall thickness.
- Keyboard shortcuts given in Fusion: O = Offset, E = Extrude, F = Fillet, P = Project. In the sketch Create menu, L = Line and D = Sketch Dimension.
- Practice drawings: https://www.solidworks.com/solution/education/practice-problems (recreate them in Fusion).


### Steps

- HEADPHONE HOOK TUTORIAL (Fusion, practice only):
- 1. Create Sketch, click 'Front Plane', and draw the S-shaped outline. The slide gives 32 mm across the top, 56 mm for the top hook height, and 112 mm for the main upright.
- 2. Add a parameter: Modify > Change Parameters > '+'. Set Name = gap, Unit = mm, Expression = 56.
- 3. Type in the dimensions (56 and 112 are linked to parameters, shown as 'fx:').
- 4. Modify > Offset (shortcut O) and enter 7 mm. This gives the hook its 7 mm thickness.
- 5. Add two short lines to close the two ends of the outline, then add a 25 mm dimension so the sketch is fully constrained (the lines turn black).
- 6. Click 'Finish Sketch'. Then Create > Extrude (shortcut E) with a width of 40 mm.
- 7. New sketch at the base: Create > Arc > '3-Point Arc'. Draw an arc meeting both sides of the hook. The slide gives R60 and 7 mm.
- 8. Extrude that arc area by 50 mm with Operation = Join (Start: Profile Plane, Direction: One Side, Extent: Distance, Taper Angle 0 deg).
- 9. Modify > Fillet (shortcut F): select the bend edges and set 7 mm, with Radius Type Constant, Tangent Chain ticked and Corner Type Rolling Ball.
- 10. Select the 2 outer faces, then Modify > Chamfer: set 1 mm, Type Equal Distance.
- 11. Construct > Offset Plane: about 80 mm, dragged out of the model.
- 12. Create > Project/Include > Project (shortcut P) and select the highlighted edges.
- 13. Draw a hexagon (Create > Polygon), copy it with Create > Rectangular Pattern (the screenshot shows 7 x 6 copies), then Emboss the pattern onto the face (Emboss dialog: Sketch Profiles, Faces, Tangent Chain).
- EXPORTING YOUR DESIGN FOR PRINTING:
- 14. In the Browser panel on the left, open 'Bodies', right-click the body (for example 'Body1') and choose 'Save As Mesh'.
- 15. In the Save As Mesh box, set Preparation Type = Export, Format = STL (Binary), Unit Type = Millimeter, then click OK. This saves an .stl file.
- 16. Open the .stl in Bambu Studio, with the Bambu Lab P1S selected as the printer, and send it to the printer as the organisers direct. The deck stops at 'export to Bambu Studio' and says nothing more about slicing settings or sending the job.


### Gotchas

- The deck doesn't match the organisers' message. It has nothing on sign language. Don't spend time looking for a sign-language reference in it.
- Typo on slide 8: it says "Press 'E' to Fillet". E is Extrude and F is Fillet, as slide 9 correctly says.
- The deck has no information on: print tolerances or clearances (how much gap to leave so a lid or board fits), print times, how to book the printer at SUTD, how many printers there are, or anything about laser-cutting the acrylic or plywood. Ask at the briefing.
- Not in the deck, general 3D-printing advice: prints of a small case usually take one to several hours, and one P1S is likely shared by many teams. If you print anything, finish the design by Saturday midday so it can print before Sunday's 1pm deadline. Measure your ESP32-S3-DevKitC board before designing, and leave roughly 0.3-0.5 mm of extra room around parts that have to fit inside.
- Export in Millimeter units (step 15). Using the wrong unit makes the part print 10x or 25x the wrong size.
- Building rule: learning Fusion and Bambu Studio and installing them today is fine, but don't design your real project enclosure before the official start.
- Value for your team: judges reward creative use of AI, and a printed case is only polish. With two non-hardware builders, plan for the project to work without a case. A simple cardboard or laser-cut box, or no case at all, is fine. Only do CAD if there is spare time on Saturday.


### Links

- https://bambulab.com/en/download/studio - official Bambu Studio download page (slicer for the P1S). It blocked automated fetching, which is normal, and should open fine in a browser.
- https://www.youtube.com/watch?v=rZhy0J0mXBE - 'Bambu Studio 101 | Beginners Guide to Bambu Slicer Software', the setup video the slides recommend. The title was confirmed; I couldn't see the length.
- https://www.solidworks.com/solution/education/practice-problems - SolidWorks CAD practice drawings to recreate in Fusion. Optional, and not needed for the hackathon. The page timed out when I tried it.
- https://github.com/bambulab/BambuStudio/releases/latest - not in the deck. This is the official Bambu Studio releases page, where I checked that the latest version is 2.9.2 (24 Nov).


**Gaps (what couldn't be read):** I read all 19 pages, both as images and as extracted text. Slides 21-23 (base pattern shape, rectangular pattern, emboss) are screenshots with only a caption and no written steps, and the hexagon's size in the screenshot is too small to read. The only pattern values I could make out are 7 and 6 (copies in each direction). The organisers' slides give no information about the sign-language reference they mentioned.


## Directions to Albert Hong Lecture Theatre (LT1)

**What it is:** An 11-page photo guide with two walking routes to SUTD's Albert Hong Lecture Theatre (LT1): one from Upper Changi MRT and one from the SUTD car drop-off point. It is all photos with yellow arrows and no written directions. The "(1)" file is an exact duplicate, so you only need one copy.

**Relevance to us:** high


### Key points

- FROM UPPER CHANGI MRT (pages 1-5):
- 1. Take the underground link from the station into SUTD. You will reach a white lobby with a big black 'SUTD - Singapore University of Technology and Design' logo wall straight ahead and hanging light tubes overhead. Follow the 'TO CAMPUS' sign on the left wall. Do NOT go toward 'THE STAGE', which is signed on the right wall.
- 2. You enter an indoor corridor. A glass door labelled 'THINK TANK 21' is on your left. On your right is a green-and-yellow wall with hanging posters ('Be empowered in a future reshaped by AI') and black benches. Keep walking straight.
- 3. You come out onto a covered outdoor walkway beside a glass building. Turn diagonally right across the open paved area toward the building with a pink/red stripe, glass upper floors and escalators. A pillar there is marked '1' (Building 1).
- 4. You have arrived when you see a white wall with large maroon letters 'ALBERT HONG LECTURE THEATRE'. The doorway is purple-grey with 'LECTURE THEATRE 1' written vertically in red beside it, and there is a TV screen on the wall.
- FROM THE SUTD DROP-OFF POINT (pages 6-11):
- 1. Start at the drop-off: a covered, curved driveway with a yellow kerb line, potted trees, round stone stools, and a red pillar with 'Singapore University of Technology and Design' written down it. A timber deck is on the right.
- 2. Walk to the large black-and-white square SUTD logo sign. Take the covered walkway on its LEFT side, which runs along the glass shopfronts.
- 3. Stay on that covered walkway. D'STAR BISTRO (glass front with a round black sign) is on your left and a garden is on your right. A red DBS ATM is visible ahead.
- 4. At the end of the walkway, pass the D'Star Bistro corner and walk straight in under the building. Albert Hong Lecture Theatre is ahead on your LEFT. Nearby are tables, escalators, lifts, the red DBS ATM and a white robot kiosk.
- 5. You have arrived at the white wall with 'ALBERT HONG LECTURE THEATRE' in maroon letters (the same as the end of the MRT route).
- BUILDING/LEVEL: The PDF never states the building or level in words. From the photos: a pillar on the MRT route is marked '1' (Building 1), and the entrance is at the same ground level as D'Star Bistro and the outdoor walkways. No stairs, lifts or escalators appear in either route.
- Both routes end at the same entrance, which is in an open-sided ground-floor area beside the escalators and lifts and near the red DBS ATM. If you get lost, ask for 'LT1' or look for D'Star Bistro or the DBS ATM.


### Gotchas

- In the MRT underground lobby there are two signs. Go 'TO CAMPUS' (left wall), not 'THE STAGE' (right wall).
- The directions are inferred from yellow arrows in the photos. There is no written text, so match landmarks instead of counting turns.
- The photos were taken in daylight at an earlier event (red-draped tables, a 'Special Dietary Bentos' sign). Tonight the setup and lighting will look different. Sunset in Singapore is around 7pm, so by 6pm it may already be getting darker.
- The PDF does not give the MRT exit letter, the building or level in words, walking time, or the event time. Those come from other organiser messages.
- Page 11 just repeats the arrival photo from page 5. Pages 1 and 6 are title slides only.


**Gaps (what couldn't be read):** There is no unreadable content that matters. The PDF has 11 pages: 2 title slides and 9 photos (1280x964 JPEGs). The only real text is the two titles. Text extraction picked up nothing but scrambled words read off the signs in the photos. I zoomed into the photos to read the signs: 'TO CAMPUS', 'THE STAGE', 'THINK TANK 21', 'D'STAR BISTRO', 'DBS', 'LECTURE THEATRE 1' and the pillar marked '1'. The room number under 'THINK TANK 21' (it looks like '2.8x2') and the small sign stands near the lecture theatre are too blurry to read with confidence. There are no URLs or clickable links in the file.

