# Getting started: Paula Propmaker and Carl Costumer

You want a prop or costume piece that lights up on cue: a candle, a glowing hem, a lantern.
Somebody else runs the lighting console. This guide gets one gadget working: buy the parts,
test them, put the gadget firmware on, and set it up from your phone.

No programming is needed. You will install one program (the Arduino IDE), click through a few
menus and change one or two numbers in a file.

## 1. What to buy

For a NeoPixel (addressable LED) prop:

| Part | Notes |
|---|---|
| **Adafruit Sparkle Motion Mini** | The recommended board: an ESP32 with a USB-C socket, a terminal block for a NeoPixel strip, a status LED and a button. Sold by Adafruit and its distributors (DigiKey, Mouser, Pimoroni, ...). |
| A 5 V NeoPixel strip (WS2812B / "NeoPixel" / "WS2812") | Any length; up to ~170 LEDs can be set to separate colours from one DMX universe. |
| A USB-C cable, and a USB power bank or 5 V supply | For the show, a power bank that can deliver what your strip needs: roughly 60 mA per LED at full white. |

Other supported boards: Adafruit Sparkle Motion, Adafruit Feather ESP32 V2, Adafruit HUZZAH32
Feather (with the PropMaker FeatherWing), Seeed XIAO ESP32-S3. The steps are the same; pick the
matching board in step 2.

Ask your lighting designer which kind of transmitter the show uses (see the
[Lou Lighting guide](lou-lighting.md)): **DMXNow** (the usual choice), **sACN over WiFi**, or
an **RF24** wireless DMX transmitter. For RF24 your gadget also needs an nRF24L01 radio module;
this guide assumes DMXNow.

## 2. Install the Arduino IDE

1. Download and install the [Arduino IDE](https://www.arduino.cc/en/software) (version 2).
2. In the IDE: **Tools > Board > Boards Manager**, search for **esp32**, and install
   **esp32 by Espressif Systems**, version **3.3** or later.
3. Download this project: on its GitHub page, **Code > Download ZIP**, and unpack it anywhere.

## 3. Test the hardware (no transmitter needed)

Before anything DMX, check that the board and the strip work.

1. Connect the strip to the board (Sparkle Motion Mini: the terminal block; 5 V, data, ground).
2. In the IDE: **Sketch > Include Library > Manage Libraries**, search for **Adafruit NeoPixel**
   and install it.
3. **File > Open** and pick `sketches/strip-test/strip-test.ino` from the unpacked project.
4. Near the top of the file, set `STRIP_LEDS` to the number of LEDs on your strip. For a board
   other than the Sparkle Motion Mini, also set `STRIP_PIN` (the file lists the pins).
5. Plug the board into your computer. **Tools > Board > esp32 > Adafruit Sparkle Motion Mini
   (ESP32)**, and **Tools > Port**: the port that appeared when you plugged it in.
6. Click **Upload** (the arrow button).

The strip should light up red, green, blue and white, a second each, then show a running
rainbow. If it does not, check the wiring and the two numbers before going further.

## 4. Install the libraries for the gadget firmware

1. **Sketch > Include Library > Manage Libraries**, search for **DMXGadget** and click **Install**.
2. The IDE asks whether to install the other libraries DMXGadget needs as well: choose
   **Install all**.

## 5. Put the gadget firmware on the board

1. **File > Open**: `sketches/neopixel/neopixel.ino`.
2. Near the top, set `LED_COUNT` to the number of LEDs on your strip. (It can also be changed
   later from your phone, setting **LED Count**, without uploading again.)
3. The gadget uses the board you chose under **Tools > Board**. Only a board without a connector for
   the strip needs a change, in the line that starts with `DMXGADGET(`. (The Sparkle Motion and
   Sparkle Motion Mini have one.)
   - Feather ESP32 V2, XIAO ESP32-S3: replace `DMXGADGET_BOARD_DEFAULT` with
     `DMXGADGET_BOARD_DEFAULT.withNeoPixel(5)`. Instead of 5, write the number of the pin (GPIO) that
     your strip's data wire is connected to. It is the same number as `STRIP_PIN` in the hardware test (step 3).
   - HUZZAH32 with the PropMaker FeatherWing: replace it with
     `DMXGADGET_BOARD_HUZZAH32_PROPMAKER_RF24` (this works without an RF24 radio module, too).
4. **Tools > Partition Scheme > Minimal SPIFFS (1.9MB APP with OTA)**. This gives the firmware
   room to grow (the default leaves 1.2 MB, and a gadget is about that size). If your board's
   menu does not offer it (Feather ESP32 V2, XIAO ESP32S3), keep the default.
5. Click **Upload**.

This sketch uses five DMX channels, starting at the gadget's DMX address:

| Channel | Meaning |
|---|---|
| address + 0 | intensity (dimmer) |
| address + 1, + 2, + 3 | red, green, blue |
| address + 4 | 0-127: plain colour; 128-255: rainbow effect, faster towards 255 |

The other sketches in `sketches/` (candles, flame bulbs, LED groups, ...) are put on the board
the same way; [sketches/README.md](../../sketches/README.md) says what each one drives.

## 6. Set it up from your phone

The gadget is configured over Bluetooth for **one minute after it is switched on** (longer while
your phone stays connected). Then Bluetooth switches off for the show.

You need from your lighting designer: the **DMX address** and the **universe** the DMXNow
transmitter sends. A new gadget and a new transmitter both start with universe 1, and the gadget
finds the transmitter's WiFi channel by itself (its **Wifi Channel** setting is 0, "search").

1. Install a Bluetooth LE app: **nRF Connect** or **LightBlue** (iPhone and Android).
2. Switch the gadget on (or press its reset button), and within a minute scan in the app. It
   shows up as **NeoNow-xxxxxx** (the sketch's name plus six characters that are different on
   every board).
3. Connect. You will see one entry per setting, labelled **DMX Address**, **DMX Universe**,
   **Wifi Channel**, **LED Count**, **Status LED Brightness** and **Signal Loss Blackout Seconds**.
   Usually only the address and the universe need changing. **Wifi Channel**: 0 searches all
   channels at every start-up (a few seconds); 1-13 fixes it, if your lighting designer asks for
   that. **Status LED Brightness**: 0-100 %; 0 keeps the board's status LED dark, e.g. for a prop
   on a dark stage. **Signal Loss Blackout Seconds**: when the prop loses the signal, its
   lights go off after this many seconds. 0 keeps them as they are. Ask your lighting designer
   what suits the show.
4. Write the new value into each. The values are unsigned 32-bit numbers, lowest byte first:
   in nRF Connect choose the format **UINT32** and type the number. In an app that only takes
   bytes, send them lowest first (300 is `2C 01`). A value outside the allowed range is refused,
   and reading the entry back shows what was stored.
5. Disconnect and switch the gadget off and on again. It keeps the settings, also when you put
   new firmware on later.

## 7. What the status LED says

| Status LED | Meaning |
|---|---|
| steady blinking | searching for the transmitter (check universe and channel) |
| slow "breathing" | receiving DMX |
| fast blinking | was receiving, but nothing for more than 3.5 s; the gadget keeps searching and goes on when the signal is back |
| 2 blinks, pause, 2 blinks, then a restart | (RF24 gadgets) the nRF24L01 radio module does not respond: check its wiring |
| dark | "Status LED Brightness" is 0 (or the board has no status LED) |

With the board connected to the computer, **Tools > Serial Monitor** at 115200 baud shows a
status line every five seconds: the settings in use, packets received, battery voltage.

## When something does not work

- **Upload fails / no port:** try another USB cable (some are charge-only) and another USB port.
- **"Sketch too big":** choose **Tools > Partition Scheme > Minimal SPIFFS (1.9MB APP with OTA)**
  (step 5).
- **The strip stays dark in step 3:** wiring, `STRIP_PIN`, `STRIP_LEDS`, and the strip's power.
- **The gadget keeps searching:** the universe must match the transmitter's (and the WiFi channel
  too, if it is not 0); ask your lighting designer which universe the transmitter sends, and
  whether it is switched on.
- **The phone app does not find the gadget:** the window is one minute after power-up; switch it
  off and on, and scan right away.
