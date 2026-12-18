# Getting started: Lou Lighting

You design the lighting, run (or program) the console, and know what sACN and a universe are.
This guide covers the transmitter side: which way to get DMX to the gadgets, what to build or
buy, and how to set it up, with the trade-offs measured on real hardware.

## Which path?

```mermaid
flowchart TD
    q1{"Can you put an ESP32 board with<br/>Ethernet on the lighting network?"}
    q1 -->|yes| dmxnow["<b>DMXNow</b><br/>recommended"]
    q1 -->|no| q2{"Is there a WiFi access point<br/>you control, near the stage?"}
    q2 -->|yes| sacn["<b>sACN over WiFi</b>"]
    q2 -->|no| rf24["<b>RF24</b><br/>commercial wireless DMX transmitter"]
```

| | DMXNow | sACN over WiFi | RF24 |
|---|---|---|---|
| Transmitter | Olimex ESP32-POE-ISO or Waveshare ESP32-S3-ETH with this project's firmware | a WiFi access point on the lighting network | an inexpensive 2.4 GHz wireless DMX transmitter on a DMX cable |
| Console output | sACN | sACN | DMX (or sACN through a node) |
| Delay, p95 | ~19 ms | ~10 ms (one gadget) to ~22 ms (five) | not measured |
| Loss | 0-0.13% per gadget (0 with "Repeat Changes") | 0 with a dedicated access point | not measured |
| Airtime | one broadcast for all gadgets | one copy per gadget | continuous carrier on ~1 MHz |
| Gadget setup | universe, WiFi channel, address | WiFi name and passphrase, universe, address | radio ID colour, address |
| Watch out for | pick a quiet WiFi channel; external antenna for range | the access point needs "multicast to unicast"; a shared venue access point is untested | the transmitter picks its RF channel at power-up |

Measurements and conditions: [RESULTS.md](../RESULTS.md). In short: DMXNow needs no access
point and its airtime does not grow with the number of gadgets; sACN over a dedicated access
point was slightly faster with one to five gadgets.

## DMXNow

The DMXNow transmitter is an ESP32 board with Ethernet. It receives one sACN universe from the
console and sends it as ESP-NOW broadcasts (a WiFi frame type that needs no access point and no
connection) to every gadget in range. Every change goes out at once, and the whole universe is
repeated four times a second when nothing changes.

### Hardware

| Board | Notes |
|---|---|
| **Olimex ESP32-POE-ISO** (recommended) | Powered over Ethernet (PoE) or USB; Ethernet galvanically isolated. Get a version with a connector for an external antenna if you need range. |
| Waveshare ESP32-S3-ETH | W5500 Ethernet. The onboard PCB antenna has much less range: for shows, move its antenna resistor to the IPEX connector and fit an external antenna. |

An external antenna on the transmitter made the difference between nothing and ~30% of the
packets through four walls in the range tests ([RESULTS.md, section 4](../RESULTS.md#4-dmxnow-range-antennas-and-placement)).

### Firmware

The transmitter firmware is part of the DMXNow library: `transmitter/DMXNow-Transmitter.ino`.

- **Arduino IDE:** install the libraries as in the [Paula Propmaker guide](paula-propmaker.md#4-install-the-libraries-for-the-gadget-firmware)
  (DMXNow, BLEConfig, sACN and NimBLE-Arduino are the ones it needs; for the Waveshare also
  **Ethernet**). Open `DMXNow-Transmitter.ino` from the DMXNow library folder. Board:
  **OLIMEX ESP32-PoE-ISO**, or for the Waveshare **ESP32S3 Dev Module** with USB CDC on boot
  enabled, 16 MB flash and OPI PSRAM. Upload.
- **PlatformIO** (from this repository): `pio run -e dmxnow-transmitter-olimex -t upload`, or
  `-e dmxnow-transmitter` for the Waveshare.

The transmitter listens to sACN **universe 15** and sends DMXNow universe 15. (The universe is
a setting in the firmware source, `UNIVERSE`; a Bluetooth setting for it is planned:
[DMXNow#22](https://github.com/carstenkoester/DMXNow/issues/22).)

### Network

Plug the transmitter into the lighting network. It gets its address by **DHCP** (it waits up to
a minute); many consoles can act as the DHCP server (a static address is
[planned](https://github.com/carstenkoester/DMXNow/issues/23)). sACN arrives as multicast, so the console
only needs to output universe 15 on that network. A switch with spanning tree may take ~30 s
after the link comes up before traffic flows.

### Transmitter settings (Bluetooth)

For a minute after power-up the transmitter can be configured from a phone app (nRF Connect or
LightBlue) as **DMXNow-TX-xxxxxx**:

| Setting | Values | Default | Notes |
|---|---|---|---|
| Wifi Channel | 1-13 | 11 | Pick a quiet channel (below); every gadget must use the same one |
| PHY Rate Index | 0-27 | 3 | 3 = 802.11b 11 Mbps, the recommended rate. 0-2 (1, 2, 5.5 Mbps) for range. Avoid the OFDM rates (4 and up). |
| Repeat Changes | 0/1 | 0 | 1 sends every change twice, 5 ms apart: recovers occasional lost packets, doubles the airtime during fades |

A change applies immediately and is kept across power cycles.

### Choosing the WiFi channel

The venue's WiFi and every phone, laptop and wireless intercom share the 2.4 GHz band. Look at
the band with a WiFi analyzer app before the show, and pick a channel with little traffic,
usually not 1, 6 or 11, which most access points use. One busy neighbour on the same channel
can delay a third of the packets by up to 30 ms ([RESULTS.md, section 2](../RESULTS.md#2-dmxnow-wifi-channel)).

### The gadgets

Each gadget needs three settings, made from a phone in the minute after it is switched on (see
the [Paula Propmaker guide, step 6](paula-propmaker.md#6-set-it-up-from-your-phone)): **DMX
Address**, **DMX Universe** (15) and **Wifi Channel** (the transmitter's). A gadget locks onto
the first DMXNow transmitter it hears; with two transmitters on the same channel, switch the
gadgets on after the right one is running.

If a gadget hears nothing for 20 s, it goes dark and restarts, and searches again. The
transmitter's keepalives (four a second) keep it locked while the console sends nothing new.

## sACN over WiFi

Each gadget joins a WiFi network and receives sACN like any other node.

- Use an access point you control, on the lighting network, close to the stage, on a quiet
  channel.
- Turn on **multicast to unicast** (sometimes "multicast enhancement" or "IGMP snooping with
  multicast-to-unicast conversion"). Without it, many access points deliver multicast only a few
  times a second ([RESULTS.md, section 7](../RESULTS.md#7-sacn-over-wifi)).
- Gadget settings (Bluetooth): **Wifi SSID**, **Wifi Passphrase**, **DMX Universe** (any),
  **DMX Address**.
- The access point sends each gadget its own copy, so airtime grows with the number of gadgets.
  Five gadgets on a dedicated access point lost nothing; a busy venue access point was not
  tested.

## RF24 (commercial wireless DMX)

Inexpensive 2.4 GHz wireless DMX transmitters built around the nRF24L01 radio. The gadget needs
an nRF24L01 module (for Feather boards there is an adapter FeatherWing in the
[WirelessDMXReceiver](https://github.com/carstenkoester/WirelessDMXReceiver) repository).

- Set the transmitter's ID colour (red, green, yellow, blue, magenta, cyan or white) and set the
  gadget's **Radio ID** to the same colour (1-7 in that order; 0 = any).
- The transmitter picks its radio channel by itself at power-up; the gadget scans for it, which
  can take a while.
- Delay and loss have not been measured for this path.

## On the console

Patch each gadget like a generic fixture at its DMX address in its universe. The channel
layout depends on the gadget's sketch; [sketches/README.md](../../sketches/README.md) lists what
each drives. The NeoPixel strip sketch, for example, uses five channels: intensity, red, green,
blue, and an effect channel.
