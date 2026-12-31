# Sketches

Show sketches built on [DMXGadget](https://github.com/carstenkoester/DMXGadget): each one drives
its outputs and leaves receiving DMX, configuration over Bluetooth and status indication to the
library.

| Sketch | What it drives | Written for |
|---|---|---|
| `candle` | one PWM LED (dimmer with gamma correction, set over Bluetooth) | Sparkle Motion Mini |
| `led` | one PWM LED | Seeed XIAO ESP32-S3 |
| `led-flame-bulb` | a flickering LED flame bulb (a matrix of LEDs, random flame pattern) | (pins of another board) |
| `neopixel` | a NeoPixel strip, one colour | Sparkle Motion Mini |
| `neopixel-multi` | a NeoPixel strip split into cells, one colour per cell | Sparkle Motion Mini |
| `neopixel-rr` | a NeoPixel strip in N groups, one RGB colour (3 channels) per group, repeated along the strip | Sparkle Motion Mini |
| `propmaker-rgb` | an RGB LED on the Adafruit PropMaker FeatherWing | HUZZAH32 + PropMaker |
| `rgb` | an RGB LED | Sparkle Motion Mini |
| `tinkerbell` | a NeoPixel strip: a dot of light flies from a start to an end position, or keeps bouncing around (start, end, bounce point, speed, colour) | HUZZAH32 + PropMaker |
| `strip-test` | a NeoPixel strip: red, green, blue, white, rainbow; no DMX, no gadget libraries (hardware check) | Sparkle Motion Mini (pin is a setting) |
| `capture` | nothing: captures raw nRF24L01 wireless-DMX packets for troubleshooting | any RF24 board |

Each `<name>/<name>.ino` opens in the Arduino IDE as it is.

### The `DMXGADGET(...)` line

Near the top of every gadget sketch is a line like this:

```cpp
DMXGADGET(gadget, DMXNowGadget, "NeoNow", DMXGADGET_BOARD_DEFAULT, LED_COUNT);
```

It says what the gadget is: how it receives DMX, its Bluetooth name, the board, and for NeoPixel sketches the
number of LEDs. If you use another protocol or board, change it here; the rest of the sketch stays the same.

- **Protocol:** `DMXNowGadget` (DMXNow), `SACNGadget` (sACN over WiFi or Ethernet) or `RF24Gadget`
  (inexpensive 2.4 GHz wireless DMX).
- **Board:** `DMXGADGET_BOARD_DEFAULT` is the board selected under Tools > Board. A board that the IDE has no
  entry for, or one with a FeatherWing or radio module on top, is named here instead; see
  [DMXGadget's board list](https://github.com/carstenkoester/DMXGadget#boards).
- **NeoPixel pin:** the two Sparkle Motion boards have a connector for the strip. On other boards, say which GPIO
  the strip's data line is connected to: `DMXGADGET_BOARD_DEFAULT.withNeoPixel(5)`.

For advanced users: the line also lets a build tool choose another protocol or board without editing the
sketch (`-DGADGET_CLASS=...`, `-DGADGET_BOARD=...`). PlatformIO uses that to build every sketch with every
protocol through `../platformio.ini` (envs `<sketch>-<dmxnow|sacn|rf24>`).

## License

The sketches in this folder are licensed under the BSD 2-Clause License, see [LICENSE](LICENSE).
The libraries they use have their own licenses (MPL-2.0 for the DMXGadget family).
