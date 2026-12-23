# dmx-gadgets

Small wireless or wired, DMX-controlled ESP32 props, costume and set pieces for theater: LED candles,
flame bulbs, wall sconces, chandeliers, NeoPixel strips and whatever else a show needs. The lighting console controls them
like any other fixture; the gadgets receive DMX over the air or over Ethernet, are configured
from a phone over Bluetooth, and need no WiFi network of their own.

## Start here

- **[Paula Propmaker and Carl Costumer](docs/getting-started/paula-propmaker.md)**: you want a
  working prop or costume piece. Which board to buy, how to put the firmware on it, how to test
  it, and how to set it up from your phone. No programming needed.
- **[Lou Lighting](docs/getting-started/lou-lighting.md)**: you design lighting and know your
  console and sACN. Which transmitter to build or buy, how to set it up, and the trade-offs
  between wired sACN, DMXNow, sACN over WiFi and RF24.
- **[Nancy Nerd](docs/getting-started/nancy-nerd.md)**: you know ESP32s, NeoPixels and sACN and
  want to write your own sketches or build your own hardware. Repository layout, build matrix,
  libraries, protocol specification.

## How DMX gets to a gadget

```mermaid
flowchart LR
    console["Lighting console<br/>(sACN / E1.31)"] -->|"Ethernet (sACN)"| tx["DMXNow transmitter<br/>(ESP32 with Ethernet)"]
    tx -.->|"DMXNow (ESP-NOW broadcast)"| g1["Gadget"]
    tx -.-> g2["Gadget"]
    console -->|"Ethernet (sACN)"| ap["WiFi access point"]
    ap -.->|"sACN over WiFi"| g3["Gadget"]
    console -->|DMX cable| rf["Commercial 2.4 GHz<br/>wireless DMX transmitter"]
    rf -.->|nRF24L01| g4["Gadget"]
    console -->|"Ethernet (sACN)"| g5["Gadget with Ethernet"]
```

Four ways to get DMX to a gadget, chosen when the firmware is built:

| | DMXNow | sACN over WiFi | RF24 | Wired sACN |
|---|---|---|---|---|
| Transmitter | an ESP32 board with Ethernet running this project's transmitter firmware | any WiFi access point | an inexpensive commercial 2.4 GHz wireless DMX transmitter | none: the gadget is on the lighting network |
| Delay (p95, measured) | ~19 ms | ~10-22 ms | ~46 ms (every slot refreshed every ~35 ms) | ~1 ms |
| Loss (measured) | 0-0.13% | 0 with a dedicated access point | a sequence gap per ~260 radio packets; short steps can be skipped | 0 |
| More gadgets | no extra airtime (one broadcast for all) | one copy per gadget | no extra airtime | one cable and switch port per gadget |
| Gadget hardware | any supported ESP32 board | any supported ESP32 board | ESP32 + nRF24L01 module | an ESP32 board with Ethernet (Olimex ESP32-POE-ISO, which can be powered over PoE; Waveshare ESP32-S3-ETH) |

Details and conditions: [docs/RESULTS.md](docs/RESULTS.md).

## What is in this repository

| Path | Content |
|---|---|
| [`sketches/`](sketches/) | ready-to-use sketches: candles, flame bulbs, NeoPixel strips, a hardware test |
| [`libs/`](libs/) | the libraries, as git submodules: [DMXGadget](https://github.com/carstenkoester/DMXGadget), [DMXNow](https://github.com/carstenkoester/DMXNow), [WirelessDMXReceiver](https://github.com/carstenkoester/WirelessDMXReceiver), [BLEConfig](https://github.com/carstenkoester/BLEConfig) |
| [`platformio.ini`](platformio.ini), [`tools/`](tools/) | PlatformIO build of every sketch with every protocol, the DMXNow transmitter and the library examples |
| [`docs/`](docs/) | getting-started guides and measurements |
| [`extras/`](extras/) | a raw RF24 packet capture and older notes |

## License

Sketches, tools and documentation in this repository: [BSD 2-Clause](LICENSE). The libraries
have their own licenses (MPL-2.0; their examples 0BSD; the DMXNow protocol specification
CC BY 4.0).
