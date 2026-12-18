// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <dmxGadget.h>

/*
 * Compile-time configurables
 */
#define LED_PIN        1
#define BOARD_TYPE     DMXGADGET_BOARD_XIAO_ESP32S3

/*
 * Runtime configurables and variables
 */
// Build-matrix hook: the repository's platformio.ini selects protocol and board with
// -DGADGET_CLASS=... and -DGADGET_BOARD=... . Without them this sketch builds as before.
#ifndef GADGET_CLASS
#define GADGET_CLASS DmxNowDmxGadget
#endif
#ifndef GADGET_BOARD
#define GADGET_BOARD BOARD_TYPE
#endif
GADGET_CLASS gadget("Candle", GADGET_BOARD);

/*
 * Main functions
 */
void setup() { 
  gadget.setup();
}

void loop() {
  gadget.loop();

  analogWrite(LED_PIN, gadget.getValue(gadget.dmxAddress.value()));
  delay(25);
}