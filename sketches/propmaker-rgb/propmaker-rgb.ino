// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <DMXGadget.h>

/*
 * Compile-time configurables
 */
#define LED_R 19
#define LED_G 22
#define LED_B 21
#define PWM_BITS 13    // the most that works on all ESP32 variants

/*
 * Runtime configurables and variables
 */
DMXGADGET(gadget, RF24Gadget, "RGB", DMXGADGET_BOARD_HUZZAH32_RF24, 0);

DimmingCurve curve(2.2, PWM_BITS);   // gamma 2.2

struct dmxData {
  uint8_t red;
  uint8_t green;
  uint8_t blue;
} dmx_data;

/*
 * Main functions
 */
void setup() { 
  gadget.setup(gadget.signalLossBlackoutSeconds);

  analogWriteResolution(LED_R, PWM_BITS);
  analogWriteResolution(LED_G, PWM_BITS);
  analogWriteResolution(LED_B, PWM_BITS);
}

void loop() {
  gadget.loop();
  gadget.waitForNewValues();   // returns when a DMX value changes, or after 25 ms

  gadget.getValues(gadget.dmxAddress.value(), sizeof(dmx_data), &dmx_data);
  analogWrite(LED_R, curve.convertValue(dmx_data.red));
  analogWrite(LED_G, curve.convertValue(dmx_data.green));
  analogWrite(LED_B, curve.convertValue(dmx_data.blue));
}
