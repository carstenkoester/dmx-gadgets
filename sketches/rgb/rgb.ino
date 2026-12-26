// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <DMXGadget.h>

/*
 * Compile-time configurables
 */
// const uint8_t            LED_PINS[3]         = {19, 22, 21};  // Sparkle Motion
const uint8_t            LED_PINS[2]         = {32, 33};      // Sparkle Motion Mini

#define                  PWM_FREQ              100
#define                  PWM_RESOLUTION_BITS   13    // the most that works on all ESP32 variants


BLEUIntConfigItem pwm_correction_gamma("Gamma", 22);  // Gamma multiplied by ten, as integer value. E.g. value "22" is a gamma of 2.2

/*
 * Runtime configurables and variables
 */
DMXGADGET(gadget, DMXNowGadget, "RGBNow", DMXGADGET_BOARD_SPARKLE_MOTION_MINI, 0);

DimmingCurve curve(2.2, PWM_RESOLUTION_BITS);   // setup() applies the "Gamma" setting
uint8_t dmx_data[sizeof(LED_PINS)/sizeof(LED_PINS[0])];

/*
 * Main functions
 */
void setup() {
  gadget.setup(pwm_correction_gamma, gadget.signalLossBlackoutSeconds);

  for (int i=0; i<(sizeof(LED_PINS)/sizeof(LED_PINS[0])); i++) {
    ledcAttach(LED_PINS[i], PWM_FREQ, PWM_RESOLUTION_BITS);
  }
  
  curve.setGamma(pwm_correction_gamma.value() / 10.0);
  Serial.printf("Using a gamma of %.1f\n", curve.gamma());
}

void loop() {
  gadget.loop();
  gadget.waitForNewValues();   // returns when a DMX value changes, or after 25 ms

  gadget.getValues(gadget.dmxAddress.value(), sizeof(dmx_data), &dmx_data);
  for (int i=0; i<(sizeof(LED_PINS)/sizeof(LED_PINS[0])); i++) {
    ledcWrite(LED_PINS[i], curve.convertValue(dmx_data[i]));
  }
}
