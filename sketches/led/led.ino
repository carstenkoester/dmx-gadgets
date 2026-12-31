// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <DMXGadget.h>

/*
 * Compile-time configurables
 */
#define LED_PIN        1     // D0 on the Seeed XIAO ESP32-S3; set it to match your board
#define PWM_BITS       13    // the most that works on all ESP32 variants

/*
 * Runtime configurables and variables
 */
DMXGADGET(gadget, DMXNowGadget, "Candle", DMXGADGET_BOARD_DEFAULT);

DimmingCurve curve(2.2, PWM_BITS);   // gamma 2.2

/*
 * Main functions
 */
void setup() { 
  gadget.setup(gadget.signalLossBlackoutSeconds);
  analogWriteResolution(LED_PIN, PWM_BITS);
}

void loop() {
  gadget.loop();
  gadget.waitForNewValues();   // returns when a DMX value changes, or after 25 ms

  analogWrite(LED_PIN, curve.convertValue(gadget.getValue(gadget.dmxAddress.value())));
}
