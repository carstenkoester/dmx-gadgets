// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

/*
 * capture: RF24 wireless-DMX troubleshooting tool. Captures raw nRF24L01 packets
 * (WirelessDMXReceiver capture buffer) and prints them once the buffer is full.
 * The capture API is only compiled when WDMX_CAPTURE is defined for the library too
 * (env capture-rf24 sets it in build_flags).
 */
#include <dmxGadget.h>

#ifndef GADGET_BOARD
#define GADGET_BOARD DMXGADGET_BOARD_SPARKLE_MOTION_MINI
#endif

rf24DmxGadget gadget("Capture", GADGET_BOARD);

void setup() {
  gadget.setup();
  gadget.receiver.startCapture();
}

void loop() {
  gadget.loop();

  if (gadget.receiver.isCaptureBufferFull()) {
    gadget.receiver.stopCapture();
    gadget.receiver.printCapture();
  }
}
