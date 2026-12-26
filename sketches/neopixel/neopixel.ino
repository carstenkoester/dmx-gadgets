// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

#include <DMXGadget.h>

/*
 * Compile-time configurables
 */
#define LED_COUNT                     100  // How many LED pixels are attached to the Arduino?

/*
 * Runtime configurables and variables
 */
DMXGADGET(gadget, DMXNowGadget, "NeoNow", DMXGADGET_BOARD_SPARKLE_MOTION_MINI, LED_COUNT);

struct dmxData {
  uint8_t intensity;
  uint8_t red;
  uint8_t green;
  uint8_t blue;
  uint8_t macro;
} dmx_data;

uint16_t firstPixelHue = 0;

void setup() {
  gadget.setup(gadget.signalLossBlackoutSeconds);
}

inline uint8_t pixelIntensity(uint8_t value)
{
  return ((value * dmx_data.intensity)/255);
}

void loop() {
  gadget.loop();

  gadget.getValues(gadget.dmxAddress.value(), sizeof(dmx_data), &dmx_data);
  if (dmx_data.macro < 128) {
    for(unsigned int i=0; i<gadget.strip.numPixels(); i++) {
      gadget.strip.setPixelColor(i, pixelIntensity(dmx_data.red), pixelIntensity(dmx_data.green), pixelIntensity(dmx_data.blue));
    }
    gadget.strip.show();
    gadget.waitForNewValues();   // returns when a DMX value changes, or after 25 ms
  } else {
    gadget.strip.rainbow(firstPixelHue, 1, 255, dmx_data.intensity, false);
    gadget.strip.show();
    firstPixelHue += 256; // This is a 16-bit unsigned integer so will wrap at 65535
    delay(255-dmx_data.macro);
  }
}
