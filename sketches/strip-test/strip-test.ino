// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2026 Carsten Koester. See sketches/LICENSE.

// strip-test: checks a board and its NeoPixel strip without any DMX, transmitter or
// configuration. Needs only the Adafruit NeoPixel library.
//
// What you should see: the strip lights up red, green, blue and white in turn (one second
// each), then a rainbow runs along the strip. The serial monitor (115200 baud) prints the
// colour of each step.
//
// Set the two values below for your hardware. Data pins of the boards in dmxGadget's board
// table: Sparkle Motion Mini 32, Sparkle Motion 19, HUZZAH32 with PropMaker FeatherWing 14.

#include <Adafruit_NeoPixel.h>

#ifndef STRIP_PIN
#define STRIP_PIN     32    // NeoPixel data pin (Sparkle Motion Mini)
#endif
#ifndef STRIP_LEDS
#define STRIP_LEDS    30    // number of LEDs on the strip
#endif
#define BRIGHTNESS    64    // 0-255; keep it low when the strip is powered over USB

Adafruit_NeoPixel strip(STRIP_LEDS, STRIP_PIN, NEO_GRB + NEO_KHZ800);

static void fill(uint32_t colour, const char* name) {
  Serial.printf("strip-test: %s\n", name);
  strip.fill(colour);
  strip.show();
  delay(1000);
}

void setup() {
  Serial.begin(115200);
  strip.begin();
  strip.setBrightness(BRIGHTNESS);
  Serial.printf("strip-test: %d LEDs on pin %d\n", STRIP_LEDS, STRIP_PIN);
}

void loop() {
  fill(strip.Color(255, 0, 0), "red");
  fill(strip.Color(0, 255, 0), "green");
  fill(strip.Color(0, 0, 255), "blue");
  fill(strip.Color(255, 255, 255), "white");
  Serial.printf("strip-test: rainbow\n");
  for (uint32_t first = 0; first < 5 * 65536; first += 256) {
    strip.rainbow(first);
    strip.show();
    delay(10);
  }
}
