// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

// - compare sACN with output on laptop (maybe run Capture on laptop or some sACN analyzer on laptop). Just to find out if the issue is receive side or WiFi side.
//   May want to create separate class with receive thread on CPU 0.

#include <dmxGadget.h>

/*
 * Compile-time configurables
 */
#define LED_COUNT   250

/*
 * Runtime configurables and variables
 */
// rf24DmxGadget gadget("NeoRR24", DMXGADGET_BOARD_HUZZAH32_PROPMAKER_RF24, LED_COUNT);
// sACNDmxGadget gadget("NeoRRSACN", DMXGADGET_BOARD_HUZZAH32_PROPMAKER_RF24, LED_COUNT);

// Build-matrix hook: the repository's platformio.ini selects protocol and board with
// -DGADGET_CLASS=... and -DGADGET_BOARD=... . Without them this sketch builds as before.
#ifndef GADGET_CLASS
#define GADGET_CLASS DmxNowDmxGadget
#endif
#ifndef GADGET_BOARD
#define GADGET_BOARD DMXGADGET_BOARD_SPARKLE_MOTION_MINI
#endif
GADGET_CLASS gadget("NeoRRNow", GADGET_BOARD, LED_COUNT);
// DmxNowDmxGadget gadget("NeoRRNow", DMXGADGET_BOARD_SPARKLE_MOTION, LED_COUNT);

struct dmxData {
  uint8_t red;
  uint8_t green;
  uint8_t blue;
};
// One RGB group per 3 DMX channels: at most 170 groups fit in a universe.
#define MAX_GROUPS  170
BLEUIntConfigItem numGroups("LED Groups", 4, 1, MAX_GROUPS);

void setup() {
  gadget.setup({&numGroups});
}

void loop() {
  static dmxData dmx_data[MAX_GROUPS];
  unsigned int address = gadget.dmxAddress.value();
  // Groups that fit in the universe from this address on (BLEConfig keeps both in range)
  unsigned int num_groups = numGroups.value();
  unsigned int fit = (address <= 512) ? (513 - address) / sizeof(dmxData) : 0;
  if (num_groups > fit) num_groups = fit;
  if (num_groups == 0) num_groups = 1;

  gadget.loop();
  gadget.getValues(address, num_groups * sizeof(dmxData), &dmx_data);

  for(unsigned int i=0; i<gadget.strip.numPixels(); i++) {   // "LED Count" setting
    gadget.strip.setPixelColor(i, dmx_data[i % num_groups].red, dmx_data[i % num_groups].green, dmx_data[i % num_groups].blue);
  }
  gadget.strip.show();

  delay(25);
}