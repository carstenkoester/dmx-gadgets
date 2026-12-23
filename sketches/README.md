# Sketches

Show sketches built on [dmxGadget](https://github.com/carstenkoester/dmxGadget): each one drives
its outputs and leaves receiving DMX, configuration over Bluetooth and status indication to the
library.

| Sketch | What it drives | Written for |
|---|---|---|
| `candle` | one PWM LED (dimmer with gamma correction, set over Bluetooth) | Sparkle Motion Mini |
| `led` | one PWM LED | Seeed XIAO ESP32-S3 |
| `led-flame-bulb` | a flickering LED flame bulb (a matrix of LEDs, random flame pattern) | (pins of another board) |
| `neopixel` | a NeoPixel strip, one colour | Sparkle Motion Mini |
| `neopixel-multi` | a NeoPixel strip split into cells, one colour per cell | (pins of another board) |
| `neopixel-rr` | a NeoPixel strip in N groups, one RGB colour (3 channels) per group, repeated along the strip | Sparkle Motion Mini |
| `propmaker-rgb` | an RGB LED on the Adafruit PropMaker FeatherWing | HUZZAH32 + PropMaker |
| `rgb` | an RGB LED | Sparkle Motion Mini |
| `tinkerbell` | a NeoPixel strip: a dot of light flies from a start to an end position, or keeps bouncing around (start, end, bounce point, speed, colour) | HUZZAH32 + PropMaker |
| `strip-test` | a NeoPixel strip: red, green, blue, white, rainbow; no DMX, no gadget libraries (hardware check) | Sparkle Motion Mini (pin is a setting) |
| `capture` | nothing: captures raw nRF24L01 wireless-DMX packets for troubleshooting | any RF24 board |

Each `<name>/<name>.ino` opens in the Arduino IDE as it is. At the top of each sketch, `GADGET_CLASS`
names the protocol class (`DmxNowDmxGadget`, `sACNDmxGadget` or `rf24DmxGadget`) and `GADGET_BOARD` the
board: change them there. PlatformIO builds every sketch with every protocol through `../platformio.ini`
(envs `<sketch>-<dmxnow|sacn|rf24>`).

## License

The sketches in this folder are licensed under the BSD 2-Clause License, see [LICENSE](LICENSE).
The libraries they use have their own licenses (MPL-2.0 for the dmxGadget family).
