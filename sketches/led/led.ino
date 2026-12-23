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
DMXGADGET(gadget, DmxNowDmxGadget, "Candle", BOARD_TYPE);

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