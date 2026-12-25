# Measurements

What the DMXGadget libraries achieve on real hardware: delay, packet loss and range of the
wireless paths, and what affects them. Measured in December 2026 on a test bench with
several ESP32 receivers (Adafruit Sparkle Motion Mini and Sparkle Motion, Feather ESP32 V2, Seeed
XIAO ESP32-S3), an Olimex ESP32-POE-ISO as the DMXNow transmitter, and a Waveshare ESP32-S3-ETH
for wired sACN. Firmware: Arduino ESP32 core 3.3.13 (ESP-IDF 5.5.6), the libraries as on `main`.

Treat the numbers as relative: a bench is quieter than a show (no wireless mics, crew headsets
or an audience full of phones), and every venue's 2.4 GHz band is different.

## Contents

1. [Summary: the three wireless paths compared](#1-summary-the-three-wireless-paths-compared)
2. [DMXNow: WiFi channel](#2-dmxnow-wifi-channel)
3. [DMXNow: PHY rate](#3-dmxnow-phy-rate)
4. [DMXNow: range, antennas and placement](#4-dmxnow-range-antennas-and-placement)
5. [DMXNow: several receivers, and repeating changes](#5-dmxnow-several-receivers-and-repeating-changes)
6. [Bluetooth configuration window](#6-bluetooth-configuration-window)
7. [sACN over WiFi](#7-sacn-over-wifi)
8. [Delay inside the sketch](#8-delay-inside-the-sketch)
9. [Firmware size](#9-firmware-size)
10. [Arduino ESP32 core 4.0](#10-arduino-esp32-core-40)
11. [PWM resolution for LEDs](#11-pwm-resolution-for-leds)
12. [Olimex ESP32-POE-ISO: Ethernet and WiFi at the same time](#12-olimex-esp32-poe-iso-ethernet-and-wifi-at-the-same-time)
13. [Method](#13-method)

## 1. Summary: the three wireless paths compared

sACN from a computer at 40 packets/s, one universe. "Delay" is the delay above the fastest
packets of a run (see [Method](#13-method)); the fastest packets themselves take about 1 ms.

| Path | Receivers | Lost | Delay p95 | Delay max |
|---|---|---|---|---|
| Wired sACN (Ethernet, Waveshare ESP32-S3-ETH) | 1 | 0 / 9,848 | 1.0 ms | 3 ms |
| sACN over WiFi, dedicated access point, WiFi power save off | 1 | 0 / ~14,800 | ~10 ms | 27-135 ms |
| sACN over WiFi, dedicated access point, WiFi power save off | 5 | 0 / ~36,900 | 11-22 ms | 25-57 ms |
| sACN over WiFi, WiFi power save on (Arduino's default) | 1-5 | 0-0.57% | 10-54 ms | ~190-270 ms |
| DMXNow (sACN over Ethernet to the transmitter, ESP-NOW to the receivers) | 1-5 | 0-0.13% | ~19 ms | 26-48 ms |
| RF24 (wired DMX into an inexpensive commercial nRF24L01 transmitter) | 1 | gaps: 390 / 102,400 radio packets | 46 ms | 55 ms |

- **Wired** is the floor: the sender and the ESP32's receive path add at most ~3 ms.
- **sACN over WiFi** works very well with a dedicated access point close by, power save off
  (DMXGadget turns it off), and "multicast to unicast" on the access point (section 7). The
  access point sends one copy per receiver, so its airtime grows with every gadget; a shared
  venue access point, distance and more receivers were not measured.
- **DMXNow** needs no access point and costs the same airtime for any number of receivers (one
  broadcast per change). Its delay includes a hop through the transmitter (Ethernet, sACN
  library). ESP-NOW broadcasts are not acknowledged or retried, so a little loss remains; the
  transmitter can repeat each change (section 5).
- **RF24** (inexpensive commercial nRF24L01 wireless DMX): the transmitter sends the whole
  universe over and over (19 radio packets, about 28 times a second), changed or not. So every
  slot is refreshed about every 35 ms, and the delay is mostly the wait for the next refresh:
  median 26 ms, p95 46 ms above the fastest values, which took ~6 ms from the computer through
  an sACN-to-DMX node and the transmitter to the gadget. A value that lasts less than one refresh can
  be skipped: in 10 s fades at 40 packets/s, 22% of the steps that lasted 25 ms never showed,
  1.3% of those that lasted 50 ms. Fades arrive as steps about 35 ms apart; chases or strobes
  faster than ~15 Hz can drop steps. Measured with one transmitter model, 4 runs of 3 fades
  (section 13).

## 2. DMXNow: WiFi channel

The channel matters more than anything in the firmware. A channel survey before the show is
worth it.

On the busiest channel of the first bench location (channel 11), a nearby device reserved the
channel with a 31 ms "CTS-to-self" every 102.4 ms, the pattern of a WiFi/Bluetooth combo chip
protecting its Bluetooth time slots. Every station on the channel, the DMXNow transmitter
included, has to wait while such a reservation runs: about 35-40% of the packets went out up to
31 ms late, on a 100 ms rhythm. Neither the ESP-IDF driver, nor WiFi modem sleep, nor task
scheduling played a part.

Same transmitter, same rate (802.11b 11 Mbps), 3 x 400 packets per channel:

| Channel | Loss | Delay p95 | Packets later than 3 ms |
|---|---|---|---|
| 1 (busy) | 1.1% | 44-65 ms | 80% |
| 4 (quiet) | 0.25% | 10-12 ms | 21% |
| 6 (busy) | 2.7% | 23-35 ms | 55% |
| 7 (quiet) | 0.9% | 9-12 ms | 23% |
| 9 (quiet) | 0.08% | 9-12 ms | 18-25% |
| 11 (reservations) | 0.6% | 26-30 ms | 38% |

The transmitter's channel is a Bluetooth setting and changes immediately. Receivers find it by
themselves when they start (their default), or can be set to a fixed channel over Bluetooth.

## 3. DMXNow: PHY rate

The PHY rate decides most of the remaining loss. Every OFDM rate (802.11g and 802.11n, whatever
the modulation) lost about the same, 2-3%, while the 802.11b rates lost far less:

| Rate | Loss (channel 11, 1 m) | Airtime per full-universe packet |
|---|---|---|
| 802.11b 1 Mbps | 0.00% | 4.8 ms |
| 802.11b 2 Mbps | 0.25% | 2.4 ms |
| 802.11b 5.5 Mbps | 0.25% | 0.93 ms |
| **802.11b 11 Mbps (default)** | **0.67%** | **0.51 ms** |
| 802.11g 6 / 12 / 24 Mbps | 2.2-2.8% | 0.79 / 0.40 / 0.21 ms |
| HT20 MCS0 / MCS1 / MCS3 | 2.1-2.2% | 0.74 / 0.39 / 0.22 ms |
| HT20 MCS1 short GI (the default before) | 2.3% | 0.36 ms |
| 802.11g 54 Mbps | ESP32 receiver decoded nothing | 0.11 ms |

End to end, from sACN fades through the real transmitter: changing from channel 11 + MCS1 SGI to
channel 9 + 11 Mbps took the fade delay p95 from 34-38 ms to 15-18 ms and the loss from 1.5-4.5%
to 0. At the current bench location (channel 9, 11 Mbps) one receiver loses 0.13-0.14%, all of
it single packets. The full rate table, with airtime per rate, is in the
[DMXNow README](https://github.com/carstenkoester/DMXNow#phy-rate).

Near the edge of range the order changes (section 4): there, 2 and 5.5 Mbps get through where
11 Mbps and OFDM do not.

## 4. DMXNow: range, antennas and placement

A test transmitter stepped through seven PHY rates, 60 s each, with a diagnostic block in every
packet; a receiver logged every packet. Indoors, through drywall:

| Rate | ~10-12 m, onboard antenna | same, external antenna | same, external, receiver away from phones and laptops | ~20-25 m, 4 walls, external antenna |
|---|---|---|---|---|
| 802.11b 1 Mbps | 60% lost | 51% | **8%** | 73-74% |
| 802.11b 2 Mbps | 52% | 50% | **8%** | 67-69% |
| 802.11b 5.5 Mbps | 53% | 50% | **10%** | 85-97% |
| 802.11b 11 Mbps | 90% | 59% | **12%** | 96% |
| 802.11g 6 Mbps | 58% | 55% | 56% | 77-79% |
| HT20 MCS0 | 67% | 53% | 46% | 75-81% |
| HT20 MCS1 short GI | 95% | 58% | 50% | 98-100% |
| RSSI of the packets received | -88 dBm | -82 dBm | -74..-78 dBm | -87..-92 dBm |

- **External antenna on the transmitter:** about 6 dB more signal than the onboard PCB antenna
  of the same board. At the far spot the onboard antenna got nothing through at all.
- **Receiver placement:** moving the receiver 2-3 m away from phones, laptops and WiFi gear (and
  ~1 m closer) cut 802.11b loss from ~50% to 8-12% in one 7-minute cycle; a 35-minute run at
  the same spot later gave 19-22% for 802.11b and 31-42% for OFDM. Keep receivers and the
  transmitter away from other 2.4 GHz devices where possible.
- **At the edge of range** the slow 802.11b rates (1, 2, 5.5 Mbps) are the most robust; 11 Mbps
  and OFDM fail first. 1 Mbps was not better than 2 Mbps, probably because its 4.8 ms frames are
  more likely to be hit by bursts of interference.
- Loss near the edge comes as many short gaps (longest ~0.5 s at 2/5.5 Mbps), except at 11 Mbps
  and MCS1 SGI (outages of 7-20 s).
- The Olimex ESP32-POE-ISO and the Waveshare ESP32-S3-ETH, both with external antennas,
  performed the same.
- A board without an antenna on its antenna connector (XIAO ESP32-S3 without its antenna,
  1-2 m away) received at -90 dBm and lost ~35%; with the supplied flexible antenna: -30 dBm.

Recommendation: 802.11b rates, 11 Mbps normally and 2 or 5.5 Mbps for range; an external
antenna on the transmitter; a quiet channel; receivers away from phones and laptops.

## 5. DMXNow: several receivers, and repeating changes

**Five receivers at once** (three runs of 60 s idle + three fades each, channel 9, 11 Mbps):
of the four with a good signal, three lost nothing and one lost 0.13%, and no packet was lost by
more than one receiver (the fifth had no antenna attached at the time, see section 4).
The losses are independent per receiver, at the receiving end, not on the air.

**Repeating changes.** ESP-NOW broadcasts are neither acknowledged nor retried. With the
transmitter's "Repeat Changes" setting on, every change goes out a second time 5 ms later.
Five receivers, three runs each, interleaved:

| Repeat | Packets sent per run | Changes lost, all 5 receivers |
|---|---|---|
| off | ~1,880 | 2 / 23,040 |
| on | ~3,410 | **0** / 23,040 |

Every packet lost with repeat on was made good by its repeat. The cost: during fades every
packet goes out twice. Off by default; worth turning on in a noisy venue when airtime is not
scarce.

## 6. Bluetooth configuration window

Gadgets and the transmitter are configured over Bluetooth LE for a short window after power-up
(60 s). WiFi/ESP-NOW and Bluetooth share one radio, so advertising costs packets:

| Bluetooth state (DMXNow receiver, quiet channel, 11 Mbps) | Loss, idle | Loss, fades |
|---|---|---|
| window closed | 0.0% | 0.0% |
| window open, advertising every 20-40 ms (the BLE stack's usual default) | 9.4% | 8.1% |
| window open, advertising every 500-1000 ms (BLEConfig's default) | 0.0% | 0.3% |

BLEConfig therefore advertises every 500-1000 ms. A computer or phone that scans actively near
a receiver while the window is open can make loss worse. After the window closes, Bluetooth is off.

## 7. sACN over WiFi

**The access point must turn multicast into unicast.** sACN is multicast. Many access points
send multicast only after a DTIM beacon (in the test, one packet per beacon, ~9 per second
instead of 40), and the sender stalls. With "multicast to unicast" (also called "multicast
enhancement") the access point sends each receiver its own unicast copy: all 40 packets per
second arrived on time, with 802.11 acknowledgements and retries, which is why loss was so low.
The cost is airtime per receiver: five receivers, five copies.

**WiFi power save off.** With the Arduino default (modem sleep) the access point holds packets
for a sleeping receiver: rare stalls of ~200-270 ms, and 0.1-0.57% loss. DMXGadget turns power
save off; then: no loss, delay p95 ~10 ms with one receiver and 11-22 ms with five. With five
receivers, each keeps its rank from run to run (the access point serves its copies in a fixed
order).

Multicast (through multicast to unicast) and plain unicast to one receiver performed the same.

## 8. Delay inside the sketch

The figures above end in the receiver's packet callback. The sketch adds the time until `loop()`
looks at the values again. Measured with new values 40 times a second:

| | Average delay | Longest | Changes seen, of about 400 per 10 s |
|---|---|---|---|
| DMXNow, `delay(25)` | 7 to 19 ms | 27 ms | 284 to 362 |
| DMXNow, `waitForNewValues()` | under 0.2 ms | 3 ms | all |
| Wired sACN, `delay(25)` | 4 to 15 ms | 25 ms | 321 to 400 |
| Wired sACN, `waitForNewValues()` | under 0.1 ms | 2 ms | all |

The sketches here use `waitForNewValues()`. The time that `strip.show()` takes comes on top.

## 9. Firmware size

Built with core 3.3.13 and BLEConfig on NimBLE:

| Firmware | Size | Share of a Minimal SPIFFS app partition (1,920 KiB) |
|---|---|---|
| Gadget with RF24 | ~775 KiB | 40% |
| Gadget with DMXNow | ~1,120 KiB | 58% |
| Gadget with sACN over WiFi | ~1,220 KiB | 63-64% |
| DMXNow transmitter (Olimex ESP32-POE-ISO) | ~1,240 KiB | 65% |

Core 4.0 adds about 25-50 KiB.

**Partition table.** The 4 MB boards use "Minimal SPIFFS": two 1,920 KiB app partitions (two,
so that over-the-air updates remain possible) and 128 KiB of SPIFFS, which nothing here uses.
The getting-started guides have Arduino IDE users select it (Tools > Partition Scheme), and
`platformio.ini` does the same. The default table of these boards has two 1,280 KiB app
partitions: everything still fits, but an sACN gadget or the transmitter fills 95-98% of it,
with no room to grow. Boards with 8 or 16 MB of flash have larger app partitions in their
default tables.

**BLE stack.** With the Arduino core's Bluedroid stack instead of NimBLE, a gadget was about
1.75 MB, too large for the default table:

| Firmware | Bluedroid | NimBLE |
|---|---|---|
| DMXNow receiver (diagnostic build) | ~1,760 KiB | 1,218 KiB |
| DMXNow transmitter (Olimex) | 1,747 KiB | 1,236 KiB |

## 10. Arduino ESP32 core 4.0

Core 4.0.0 compared with 3.3.13 on the same hardware (issue #15). The 4.0 firmware was built
and uploaded with the Arduino CLI, the way the Arduino IDE does it (Adafruit NeoPixel 1.16.0,
RF24 1.6.2, the other libraries as pinned). The 3.3.13 firmware was built with PlatformIO from
the same sources. The runs alternated between the cores, or swapped them between receivers, so
the changing radio conditions affect both alike.

**Result: no functional or measurable difference.**

| Test | 3.3.13 | 4.0 |
|---|---|---|
| DMXNow, 4 receivers, cores swapped between runs (4 runs) | delay median 12.1 ms, p95 31.8 ms; 2 of 6,433 packets lost | 12.1 ms, 31.6 ms; 2 of 6,432 |
| DMXNow transmitter on 3.3.13 or 4.0 (8 runs, alternating) | delay p95 27.6-29.7 ms per run; 1 of 12,865 lost | p95 25.9-32.5 ms per run; 0 of 12,864 |
| Wired sACN (4 runs, alternating) | 0 lost; delay p95 1.9 ms | 0 lost; p95 1.8 ms |
| sACN over WiFi, 5 receivers (1 run each, built with PlatformIO) | 0 lost; delay p95 15-27 ms per receiver | 0 lost; p95 15-29 ms |
| RF24 (pair of runs without false data, see below) | delay median 32.7 ms, p95 52.9 ms | 32.6 ms, 52.5 ms |

The transmitter's spread from run to run is larger than the difference between the cores.

Also checked on 4.0:
- **Stored settings:** every board kept them (address, universe, WiFi channel, transmitter
  settings).
- **Bluetooth:** configuration works as on 3.3.13.
- **Watchdog:** a wired sACN gadget without a source restarted after 20 s, as on 3.3.13. (Since
  then, DMXGadget restarts only once after losing a source, and keeps searching without a restart.)
- **Soak:** one hour on 8 boards (PlatformIO build) without a restart or crash. Five DMXNow
  receivers lost 0.006-0.043% of 143,901 packets each; wired sACN lost none of 144,000.
- **Size:** the firmware is about 25-50 KiB larger (2-4% of the image).

**RF24 false data (fixed):** on both cores, the RF24 receiver sometimes started reading the same
payloads several times, and the output could flicker. The cause was the priority of its receive
task, not the core version
([WirelessDMXReceiver#18](https://github.com/carstenkoester/WirelessDMXReceiver/issues/18)); with
the fix, a one-hour run showed none.

**Moving a board from 3.x to 4.0:** core 4.0 may print `E esp_core_dump_flash: Core dump data
check failed` at boot, if the board's core dump partition holds old data. It is harmless. To
clear it, erase the flash once ("Erase All Flash Before Sketch Upload" in the Arduino IDE).
That also erases the stored settings.

**Uploading with the Arduino CLI:** `arduino-cli upload -p` needs the device name
(`/dev/ttyACM0`, `/dev/ttyUSB0`, `COM3`). With a `/dev/serial/by-id/...` link the upload waits
for that port and never finishes.

Not tested on 4.0 yet: outputs (NeoPixel strips, PropMaker), battery reading, and soaks longer
than one hour.

## 11. PWM resolution for LEDs

Measured at the output pin with `analogWrite()` at full level (core 4.0):

| | 8 to 13 bits | 14 bits |
|---|---|---|
| ESP32 | 100% | 100% |
| ESP32-S3 | 100% | **0%: the LED goes dark** |

14 bits is the highest resolution of the ESP32-S3 (and -C3, not measured), and there the PWM hardware
cannot stay on all the time. The sketches use 13 bits. With a gamma of 2.2:

| Output bits | First DMX value with light | Distinct steps |
|---|---|---|
| 8 | 15 | 183 |
| 13 | 4 | 251 |
| 14 | 3 | 253 |

## 12. Olimex ESP32-POE-ISO: Ethernet and WiFi at the same time

As a DMXNow transmitter this board's Ethernet link sometimes dropped by itself: for under two seconds, but a network
switch with classic spanning tree then keeps the port closed for another ~35 s, without sACN. It happened in
21 of 80 test runs of 5.5 minutes. A Waveshare ESP32-S3-ETH on the same switch had none in that time, but it
was a wired sACN gadget with its radio off.

While the radio sends, the board's Ethernet chip (LAN8720) counts signal errors, and packets from the board go missing:

| Radio | Signal errors per second | Packets from the board that went missing |
|---|---|---|
| off | 0 | 0.001% |
| on, sending nothing | 0 | not measured |
| 10 packets/s | ~20-40 | not measured |
| 40 packets/s (a transmitter during a fade) | ~85-175 | 0.1% |

It depends on how often the radio sends, much less on the transmit power (on average 116 errors per second at 2 dBm
and 142 at 20 dBm, both with 40 packets/s) or on the packet length (530 or 50 bytes).

The likely cause: on this board the ESP32 generates the clock of the Ethernet chip, and Espressif
[warns](https://github.com/espressif/esp-idf/blob/master/examples/ethernet/README.md) that this clock is unstable when WiFi or
Bluetooth is used at the same time. That the link drops come from the same clock is an assumption: they are rare,
and none was seen in two hours with the radio off. The Waveshare's Ethernet chip (W5500) does not need a clock from the ESP32.

## 13. Method

- **Sender:** sACN from a Linux computer at 40 packets/s, universe 15, either constant values
  or 10-12 s fades. Most runs put a 16-bit counter into the last two slots, so that every packet
  is a change.
- **Receivers:** diagnostic sketches that print one line per packet with the device's
  microsecond clock: for DMXNow from the ESP-NOW receive callback, for sACN from the sACN
  library's callback in the real DMXGadget receive path.
- **Loss:** from DMXNow sequence numbers or the counter in the sACN data. "Changes lost" counts
  fade values the sender produced that a receiver never showed.
- **Delay:** sender time to receive callback. The two clocks are not synchronised, so delay is
  measured above a lower envelope of (receive - send) with the clock drift fitted out: it is the
  delay relative to the fastest packets of a run, which is what a viewer notices.
- **Conditions** were interleaved (A, B, A, B, ...): run-to-run differences on a 2.4 GHz channel
  are large, so only conditions measured side by side are compared.
- **Channel survey:** a WiFi card in monitor mode, 8-20 s per channel: frames, beacons, airtime,
  and the share of time under long reservations (NAV).
- **RF24:** sACN into a wired sACN-to-DMX node, into the RF24 transmitter; the receiver
  polls its DMX buffer every 1 ms and prints each change of the faded slot with its millisecond
  clock. "Gaps" counts breaks in the radio packets' sequence (a gap can span more than one packet);
  "never shown" counts fade values.
- **Range tests:** a test transmitter that steps through PHY rates on its own, carrying send
  time, rate and sequence in every packet, so the receiver can attribute every packet and every
  gap to a rate without a shared schedule.
