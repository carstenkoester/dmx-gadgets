// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <DMXGadget.h>

/*
 * Compile-time configurables
 */
#define LED_CH1               32

#define PWM_FREQ              100
#define PWM_RESOLUTION_BITS   13    // the most that works on all ESP32 variants

BLEUIntConfigItem pwm_correction_gamma("Gamma", 22);  // Gamma multiplied by ten, as integer value. E.g. value "22" is a gamma of 2.2

/*
 * Runtime configurables and variables
 */
DMXGADGET(gadget, DMXNowGadget, "CandleNow", DMXGADGET_BOARD_SPARKLE_MOTION_MINI, 0);

DimmingCurve curve(2.2, PWM_RESOLUTION_BITS);   // setup() applies the "Gamma" setting

/*
 * Main functions
 */
void setup() { 
  gadget.setup(pwm_correction_gamma, gadget.signalLossBlackoutSeconds);

  ledcAttach(LED_CH1, PWM_FREQ, PWM_RESOLUTION_BITS);

  curve.setGamma(pwm_correction_gamma.value() / 10.0);
  Serial.printf("Using a gamma of %.1f\n", curve.gamma());
}

void loop() {
  gadget.loop();
  gadget.waitForNewValues();   // returns when a DMX value changes, or after 25 ms

  ledcWrite(LED_CH1, curve.convertValue(gadget.getValue(gadget.dmxAddress.value())));
}
