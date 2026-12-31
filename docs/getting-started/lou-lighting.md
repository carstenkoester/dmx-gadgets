# Getting started: Lou Lighting

You design the lighting, run (or program) the console, and know what sACN and a universe are.
This guide covers the transmitter side: which way to get DMX to the gadgets (wired or one of
three wireless paths), what to build or buy, and how to set it up, with the trade-offs measured
on real hardware.

## Which path?

```mermaid
flowchart TD
    q0{"Can the prop have<br/>a network cable?"}
    q0 -->|yes| wired["<b>Wired sACN</b>"]
    q0 -->|"no: wireless"| q1{"Does the venue already send sACN<br/>over a WiFi access point<br/>that is known to work?"}
    q1 -->|yes| sacn["<b>sACN over WiFi</b><br/>quickest"]
    q1 -->|no| q2{"Is a compatible commercial wireless DMX transmitter<br/>already in use, or should one transmitter<br/>feed both fixtures and props?"}
    q2 -->|yes| q3{"Can you build the receiver hardware,<br/>and do the props have room for it?"}
    q3 -->|yes| rf24["<b>RF24</b>"]
    q3 -->|no| dmxnow
    q2 -->|no| dmxnow["<b>DMXNow</b><br/>easiest new transmitter"]
```

- **Wired or wireless** comes first. A prop that can have a cable gets the fastest and most
  reliable path, with nothing on the air.
- **Use what the venue already has.** If its console already sends sACN over a WiFi access point
  and that path is known to work (multicast set up right, see below), the props only need to join
  it. If a compatible commercial 2.4 GHz wireless DMX system is in use, the props can listen to its
  transmitter. The same goes if you want one transmitter for both: a "one transmitter + several
  receivers" kit drives the regular DMX fixtures, and the props listen in on the same
  transmission.
- **If you add a new transmitter anyway,** DMXNow is the easiest: one ESP32 board with Ethernet
  between the console's network and the props, and nothing else to set up.
- **Hardware and size.** DMXNow and sACN over WiFi run on off-the-shelf ESP32 boards as they
  are; the only soldering is the LEDs -- or not even that, if using a board such as the Adafruit
  Sparkle Motion with screw terminals. RF24 needs an nRF24L01 radio module wired to the ESP32,
  or an adapter board that has to be made and soldered (for Feather boards, the FeatherWing PCB
  in the WirelessDMXReceiver repository), and the result is bulkier. The smallest supported board,
  the Seeed XIAO ESP32S3 (about 21 x 18 mm, plus the small antenna that comes with it; attach
  it), is small enough for, say, a taper candle with a cylindrical battery.

| | Wired sACN | DMXNow | sACN over WiFi | RF24 |
|---|---|---|---|---|
| Quickest when | the prop can have a cable | you add a new transmitter | the venue already sends sACN over WiFi, known to work | a compatible transmitter is already in use, or one transmitter feeds fixtures and props |
| Transmitter | none: the prop is on the lighting network | a Waveshare ESP32-S3-ETH with this project's firmware | a WiFi access point on the lighting network | an inexpensive 2.4 GHz wireless DMX transmitter on a DMX cable |
| Console output | sACN | sACN | sACN | DMX (or sACN through a node) |
| Prop hardware | an ESP32 board with Ethernet: Olimex ESP32-POE-ISO, Waveshare ESP32-S3-ETH | off-the-shelf ESP32 boards, as they are | off-the-shelf ESP32 boards, as they are | ESP32 board + nRF24L01 module: wiring or an adapter board to build |
| Smallest prop | a board with an Ethernet jack, plus the cable | XIAO ESP32S3, about 21 x 18 mm | XIAO ESP32S3, about 21 x 18 mm | bulkier: board, radio module and its antenna |
| Power | PoE on the Olimex (check its power budget for LEDs), or a supply | battery or USB | battery or USB | battery or USB |
| Delay, p95 | ~1 ms | ~19 ms | ~10 ms (one gadget) to ~22 ms (five) | ~46 ms |
| Loss | 0 | 0-0.13% per gadget (0 with "Repeat Changes") | 0 with a dedicated access point | a gap per ~260 radio packets; steps shorter than ~35 ms can be skipped |
| Airtime | none | one broadcast for all gadgets | one copy per gadget | continuous carrier on ~1 MHz |
| Gadget setup | universe, address | universe, address (the WiFi channel is found automatically) | WiFi name and passphrase, universe, address | radio ID colour, address |
| Watch out for | a cable to every prop; needs DHCP | pick a quiet WiFi channel; external antenna for range | the access point needs "multicast to unicast"; a shared venue access point is untested | the transmitter picks its RF channel at power-up |

Measurements and conditions: [RESULTS.md](../RESULTS.md). In short: wired is the floor; DMXNow
needs no access point and its airtime does not grow with the number of gadgets; sACN over a
dedicated access point was slightly faster with one to five gadgets.

## Wired sACN

The gadget itself is an ESP32 board with Ethernet, plugged into the lighting network like any
other sACN node. No radio is involved.

- **Boards:** Olimex ESP32-POE-ISO (LAN8720; can be powered over PoE, so one cable carries data
  and power; check the board's PoE power budget before running LEDs from it) or Waveshare
  ESP32-S3-ETH (W5500).
- **Firmware:** any gadget sketch, put on the board as in the
  [Paula Propmaker guide, step 5](paula-propmaker.md#5-put-the-gadget-firmware-on-the-board),
  with two changes near the top of the sketch, in the line that starts with `DMXGADGET(`:
  `DMXNowGadget` becomes `SACNGadget`, and `DMXGADGET_BOARD_DEFAULT` becomes
  `DMXGADGET_BOARD_DEFAULT.withNeoPixel(5)` for the Olimex, or
  `DMXGADGET_BOARD_WAVESHARE_ESP32_S3_ETH.withNeoPixel(5)` for the Waveshare. Instead of 5, write the
  number of the pin (GPIO) that the strip's data wire is connected to (a sketch without a NeoPixel strip
  does not need `.withNeoPixel(...)`). Arduino IDE board: **OLIMEX ESP32-PoE-ISO**, or for
  the Waveshare **ESP32S3 Dev Module** with USB CDC on boot enabled, 16 MB flash and OPI PSRAM.
  On both boards choose **Tools > Partition Scheme > Minimal SPIFFS (1.9MB APP with OTA)**: with
  the Olimex's default scheme the NeoPixel sketch fills 99% of the app partition, and the
  Waveshare's default is a 4 MB layout (1.2 MB app) despite its 16 MB flash.
- **Network:** the gadget gets its address by DHCP and waits until it has one. As with the
  DMXNow transmitter, a switch with spanning tree may take ~30 s after the link comes up.
- **Gadget settings** (Bluetooth): **DMX Universe** (any) and **DMX Address**. The WiFi settings
  are not offered on boards with Ethernet.

## DMXNow

The DMXNow transmitter is an ESP32 board with Ethernet. It receives one sACN universe from the
console and sends it as ESP-NOW broadcasts (a WiFi frame type that needs no access point and no
connection) to every gadget in range. Every change goes out at once, and the whole universe is
repeated four times a second when nothing changes.

### Hardware

| Board | Notes |
|---|---|
| **Waveshare ESP32-S3-ETH** (recommended) | Powered over USB, or over Ethernet (PoE) with Waveshare's PoE module: buy the version that comes with it. For range it needs an external antenna, see below. |
| Olimex ESP32-POE-ISO | **Not suitable as a DMXNow transmitter**, although the firmware runs on it. Its Ethernet and its radio disturb each other: now and then the network connection drops, and the gadgets can be without new values for half a minute or more. We know of no way to fix that in the firmware ([why](../RESULTS.md#12-olimex-esp32-poe-iso-ethernet-and-wifi-at-the-same-time)). Use it for [wired sACN](#wired-sacn), where WiFi is off. |

**External antenna:** the Waveshare board has a connector (IPEX) for one, but leaves the factory with its
small onboard antenna selected. Plugging an antenna in is not enough: a tiny resistor next to the
connector has to be moved as well
([Waveshare's instructions](https://docs.waveshare.com/ESP32-S3-ETH/FAQ)). That is a job for someone used to
fine soldering. With the transmitter in the same room as the props you may not need it: try it first.

An external antenna on the transmitter made the difference between nothing and ~30% of the
packets through four walls in the range tests ([RESULTS.md, section 4](../RESULTS.md#4-dmxnow-range-antennas-and-placement)).

### Firmware

The transmitter firmware is part of the DMXNow library: `examples/DMXNow-Transmitter/DMXNow-Transmitter.ino`.

- **Arduino IDE:** set the IDE up as in the [Paula Propmaker guide](paula-propmaker.md#2-install-the-arduino-ide).
  In **Sketch > Include Library > Manage Libraries**, install **DMXNow**, **BLEConfig**, **sACN**
  (by sstaub) and **Ethernet**; if the IDE asks to install more libraries, choose
  **Install all**. Then **File > Examples > DMXNow > DMXNow-Transmitter**. Board: **ESP32S3
  Dev Module** with USB CDC on boot enabled, 16 MB flash and OPI PSRAM. Choose **Tools > Partition
  Scheme > Minimal SPIFFS (1.9MB APP with OTA)**. Upload.
- **PlatformIO** (from this repository): `pio run -e dmxnow-transmitter -t upload`.

The transmitter listens to one sACN universe and sends it as the same DMXNow universe: the
**DMX Universe** setting below (default 1).

### Network

Plug the transmitter into the lighting network. By default it gets its address by **DHCP** (it
waits up to a minute); many consoles can act as the DHCP server. On a network without one, give
it a static address with the **IP Address** and **Netmask** settings below. sACN arrives as
multicast, so the console only needs to output the transmitter's universe on that network. A switch with spanning tree may take ~30 s
after the link comes up before traffic flows.

### Transmitter settings (Bluetooth)

For a minute after power-up the transmitter can be configured from a phone app (nRF Connect or
LightBlue) as **DMXNow-TX-xxxxxx**:

| Setting | Values | Default | Notes |
|---|---|---|---|
| DMX Universe | 1-63999 | 1 | The sACN universe it listens to, and the DMXNow universe it sends. Used from the next power-up |
| Wifi Channel | 1-13 | 1 | Pick a quiet channel (below); gadgets find it by themselves (their Wifi Channel 0) |
| PHY Rate Index | 0-27 | 3 | 3 = 802.11b 11 Mbps, the recommended rate. 0-2 (1, 2, 5.5 Mbps) for range. Avoid the OFDM rates (4 and up). |
| Repeat Changes | 0/1 | 0 | 1 sends every change twice, 5 ms apart: recovers occasional lost packets, doubles the airtime during fades |
| IP Address | text | empty | Empty: DHCP. Otherwise a static address such as `2.0.0.50`. Used from the next power-up |
| Netmask | text | empty | With a static address, e.g. `255.0.0.0`; empty: the usual one for the address (255.0.0.0 for 10.x and 2.x) |

Channel, rate and Repeat Changes apply immediately; all settings are kept across power cycles.

### Choosing the WiFi channel

The venue's WiFi and every phone, laptop and wireless intercom share the 2.4 GHz band. Look at
the band with a WiFi analyzer app before the show, and pick a channel with little traffic,
usually not 1, 6 or 11, which most access points use. One busy neighbour on the same channel
can delay a third of the packets by up to 30 ms ([RESULTS.md, section 2](../RESULTS.md#2-dmxnow-wifi-channel)).

### The gadgets

Each gadget needs two settings, made from a phone in the minute after it is switched on (see
the [Paula Propmaker guide, step 6](paula-propmaker.md#6-set-it-up-from-your-phone)): **DMX
Address** and **DMX Universe** (the transmitter's). Its **Wifi Channel** is 0 by default: at
every start-up it searches channels 1-13 (a few seconds) and locks onto the first transmitter
that sends its universe. **If a prop has to react as fast as possible, set the transmitter's
channel (1-13) instead:** it then skips the search, which can take about 5 seconds the first time a
costume comes into range after it was switched on. The price: if you move the transmitter to
another channel, you have to change these gadgets too. Either way a gadget ignores transmitters for
other universes, so two transmitters can share a channel if each sends its own universe.

**When a gadget loses the signal**, it keeps its last look by default, and goes on as soon as the signal
is back. After 15 s it also searches the channels again, in case the transmitter has moved. The setting
**Signal Loss Blackout Seconds** turns the lights off after that many seconds without a signal; 0 = never,
hold the last look. Decide per show: holding hides a short dropout, but a prop that misses the final
blackout stays lit. Use 1 or 2 only where reception is good, otherwise it may flicker.
**For costumes that leave the stage, 15 is a good start:** wings and dressing rooms often have no
reception, and with 0 the costume would stay lit there. It lights up again within about a second when it is
back in range.

This is about the radio link. The transmitter repeats its last values four times a second, also when
the console stops sending, so a gadget holds the last look then, whatever this setting is. After a
restart the transmitter sends nothing until sACN arrives, and the gadgets treat that as a lost signal.

## sACN over WiFi

Each gadget joins a WiFi network and receives sACN like any other node.

- Use an access point you control, on the lighting network, close to the stage, on a quiet
  channel.
- Turn on **multicast to unicast** (sometimes "multicast enhancement" or "IGMP snooping with
  multicast-to-unicast conversion"). Without it, many access points deliver multicast only a few
  times a second ([RESULTS.md, section 7](../RESULTS.md#7-sacn-over-wifi)).
- Gadget settings (Bluetooth): **Wifi SSID**, **Wifi Passphrase** (it can be written, not read
  back), **DMX Universe** (any), **DMX Address**.
- The access point sends each gadget its own copy, so airtime grows with the number of gadgets.
  Five gadgets on a dedicated access point lost nothing; a busy venue access point was not
  tested.

## RF24 (commercial wireless DMX)

Inexpensive 2.4 GHz wireless DMX transmitters built around the nRF24L01 radio, often sold as a
kit of one transmitter and several receivers for regular DMX fixtures. A gadget listens to the
same transmitter, so one transmitter can feed both the fixtures and the props.

Only these nRF24L01-based systems are compatible (see the
[protocol description](https://github.com/carstenkoester/WirelessDMXReceiver#protocol) in
WirelessDMXReceiver).
Professional wireless DMX systems such as City Theatrical Multiverse use their own radios and
protocols: a gadget cannot receive them.

The gadget needs an nRF24L01 module next to the ESP32, and no off-the-shelf ESP32 board has one:
either wire a module to the board, or build an adapter. For Feather boards (e.g. the HUZZAH32)
there is an adapter FeatherWing in the
[WirelessDMXReceiver](https://github.com/carstenkoester/WirelessDMXReceiver) repository: the
PCB has to be ordered from a board maker and soldered. Either way the prop gets bulkier than
with DMXNow or sACN over WiFi.

- Set the transmitter's ID colour (red, green, yellow, blue, magenta, cyan or white) and set the
  gadget's **Radio ID** to the same colour (1-7 in that order; 0 = any).
- The transmitter picks its radio channel by itself at power-up; the gadget scans for it, which
  can take a while.
- The transmitter repeats the whole universe about 28 times a second, so a change arrives within
  ~46 ms (p95), and fades arrive in steps about 35 ms apart. Chases or strobes faster than ~15 Hz can
  drop steps ([RESULTS.md, section 1](../RESULTS.md#1-summary-the-three-wireless-paths-compared)).

## On the console

Patch each gadget like a generic fixture at its DMX address in its universe. The channel
layout depends on the gadget's sketch; [sketches/README.md](../../sketches/README.md) lists what
each drives. The NeoPixel strip sketch, for example, uses five channels: intensity, red, green,
blue, and an effect channel.
