# Getting started: Nancy Nerd

You know ESP32s, NeoPixels and sACN, and want to write your own sketches or build your own
hardware. Here is the map.

## Clone and build

```sh
git clone --recursive https://github.com/carstenkoester/dmx-gadgets.git
cd dmx-gadgets
pio run -e neopixel-dmxnow                  # one sketch, one protocol
pio run -e neopixel-dmxnow -t upload        # flash it (port auto-detected)
tools/build_matrix.py -j 2                  # everything, with a pass/fail table
tools/native_tests.py                       # the libraries' unit tests (host, ASan/UBSan)
tools/arduino_cli_build.py --setup          # the same sketches with the Arduino CLI (see below)
```

- Platform: [pioarduino](https://github.com/pioarduino/platform-espressif32), pinned to the
  Arduino ESP32 core 4.0.0 (ESP-IDF 6.1.1). Core 3.3 or later is required (ESP-NOW v2 frames),
  and core 3.3 stays supported: `pio run -c platformio-core3.ini ...` and
  `tools/build_matrix.py -c platformio-core3.ini` build the same envs on core 3.3.13 (into
  `.pio/build-core3`).
- Envs are `<sketch>-<dmxnow|sacn|rf24>`: every sketch builds with every protocol. The matrix
  targets the Sparkle Motion Mini; sketches written for other boards are compile-only there.
- Serial ports, your own boards and upload guards go in `platformio_local.ini` (not in git;
  start from `platformio_local.ini.example`). An env there with `custom_matrix = yes` joins the
  matrix; `custom_sketch` can point at a sketch folder outside this repository.
- Every sketch folder still opens in the Arduino IDE. `tools/arduino_cli_build.py` checks that:
  it builds the sketches and library examples with the Arduino CLI on the Arduino board entries,
  with the libraries installed as the IDE does it. Profile `pinned` uses the core and library
  versions above, `--profile core3` core 3.3.13 with the same libraries, `--profile latest` the
  newest ones. It runs in GitHub Actions on every pull
  request; locally it needs [`arduino-cli`](https://arduino.github.io/arduino-cli/latest/installation/)
  on the PATH and keeps its cores and libraries in `~/.cache/dmx-gadgets/arduino-cli` (or
  `$DMX_ARDUINO_CLI_DIR`), apart from any Arduino IDE installation.

- GitHub Actions checks every pull request, here and in the library repositories: `arduino-lint` and
  native tests for the libraries, and Arduino CLI builds. A library's pull request builds against `main` of
  the other repositories, or against their branch of the same name if there is one
  (`.github/workflows/library-checks.yml`).

## The libraries

```mermaid
flowchart TD
    sketch["Sketch<br/>(drives the outputs)"] --> gadget["DMXGadget<br/>board table, status LED, watchdog, battery"]
    gadget --> dmxnow["DMXNow<br/>ESP-NOW receiver + transmitter"]
    gadget --> sacn["sACN library<br/>WiFi or Ethernet"]
    gadget --> wdmx["WirelessDMXReceiver<br/>nRF24L01"]
    gadget --> ble["BLEConfig<br/>settings over Bluetooth LE, stored in NVS"]
```

| Library | What it does |
|---|---|
| [DMXGadget](https://github.com/carstenkoester/DMXGadget) | The gadget framework: one class per protocol (`DMXNowGadget`, `SACNGadget`, `RF24Gadget`) with the same `getValue()`/`getValues()` interface; board table; status LED; watchdog; battery; NeoPixel strip; BLE settings for address and protocol |
| [DMXNow](https://github.com/carstenkoester/DMXNow) | DMX over ESP-NOW: a whole universe per broadcast frame. Receiver, transmitter, and a ready-made sACN-to-DMXNow transmitter sketch. [PROTOCOL.md](https://github.com/carstenkoester/DMXNow/blob/main/PROTOCOL.md) specifies the packet format (CC BY 4.0, free to implement elsewhere) |
| [WirelessDMXReceiver](https://github.com/carstenkoester/WirelessDMXReceiver) | Receiver for the nRF24L01-based commercial wireless DMX transmitters; the protocol is summarised in its README |
| [BLEConfig](https://github.com/carstenkoester/BLEConfig) | Generic runtime configuration over BLE (NimBLE): one characteristic per setting, persisted in NVS, ranges checked |

Each library stands alone: in the Arduino Library Manager, with a `library.json` for PlatformIO, its
own examples, MPL-2.0.

## A sketch of your own

```cpp
#include <DMXNowGadget.h>      // or SACNGadget.h / RF24Gadget.h

DMXNowGadget gadget("Lantern", DMXGADGET_BOARD_DEFAULT, 30);   // name, board, LEDs
BLEUIntConfigItem speed("Flicker Speed", 50, 1, 100);   // your own setting, next to the built-in ones

void setup() { gadget.setup(speed); }

void loop() {
  gadget.loop();
  uint8_t level = gadget.getValue(gadget.dmxAddress.value());   // DMX addresses 1..512
  gadget.strip.fill(gadget.strip.Color(level, level / 2, 0));
  gadget.strip.show();
  delay(10);
}
```

- Include only the header of the protocol you use: then only that protocol's libraries are
  needed. `DMXGadget.h` includes all three.
- `gadget.loop()` runs the status LED, closes the Bluetooth window and prints a status line every
  5 s; call it every loop. It also feeds the watchdog: a sketch that does not call it for 20 s is
  restarted (`gadget.watchdogSeconds`; 0 leaves the watchdog to you).
- `DMXGADGET_BOARD_DEFAULT` is the board selected in the Arduino IDE or in PlatformIO. PlatformIO has no
  entry for the Sparkle Motion boards: name them there, e.g. `DMXGADGET_BOARD_SPARKLE_MOTION_MINI`.
- When the signal is gone, the last values stay, and the gadget searches in the background while your
  `loop()` goes on. `setup(gadget.signalLossBlackoutSeconds)` offers a Bluetooth setting that reads
  all channels as 0 after that time. For anything else, look at `gadget.hasSignal()`.
- Reads outside the universe return 0. The DMX buffer is written from the receive callback on
  the other core.

## Hardware

- Board table: `libs/DMXGadget/src/DMXGadget-boards.h`. Each entry is a struct of pins (status LED
  or status NeoPixel, NeoPixel data and power, button, battery voltage) and, for wired sACN, an
  Ethernet block. A new board is a new entry; pass it to the gadget's constructor. For
  small differences, change an entry on the spot: `DMXGADGET_BOARD_XIAO_ESP32S3.withNeoPixel(5)`,
  `.withoutStatusLed()`, `.withStatusLed(pin)`.
- Wired sACN: the Waveshare ESP32-S3-ETH (W5500) and Olimex ESP32-POE-ISO (LAN8720) entries
  bring up Ethernet; with `.withoutEthernet()` they use WiFi on the same hardware.
- nRF24L01: CE GPIO 25, CSN GPIO 4, default SPI. A FeatherWing adapter PCB is in
  WirelessDMXReceiver's `pcb/`.
- Flash: a gadget is ~1.1-1.3 MB. The 4 MB boards use the Minimal SPIFFS table (2 x 1.9 MB app,
  OTA kept; Arduino IDE: Tools > Partition Scheme, as the guides say; `board_build.partitions` in
  `platformio.ini`). The default table (2 x 1.25 MB) still fits every sketch here, with little
  room. A `partitions.csv` in a sketch folder would not help Arduino IDE users: the IDE's size
  limit comes from the menu, not from the file.

## Numbers

Delay, loss, PHY rates, channel effects, range and Bluetooth coexistence, with the method:
[RESULTS.md](../RESULTS.md).

## Contributing

Issues and pull requests are welcome in the repository they concern: a library's own
repository for library changes, this one for sketches, tools and documentation.
