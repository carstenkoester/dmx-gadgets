// SPDX-License-Identifier: BSD-2-Clause
// Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.

// "Tinkerbell": a single dot of light flies along a NeoPixel strip, from a start to an end
// position, and either stops there or keeps bouncing around between the end (or start) and a
// bounce position, pausing briefly at each turn.

#include <dmxGadget.h>

/*
 * Compile-time configurables
 */
#define LED_COUNT                     100   // How many LED pixels are attached?

#define BOUNCE_DWELL_MIN               25   // Pause at each turn while bouncing (random, ms)
#define BOUNCE_DWELL_MAX              200

/*
 * Runtime configurables and variables
 */
// Build-matrix hook: the repository's platformio.ini selects protocol and board with
// -DGADGET_CLASS=... and -DGADGET_BOARD=... . Without them this sketch builds as before.
#ifndef GADGET_CLASS
#define GADGET_CLASS rf24DmxGadget
#endif
#ifndef GADGET_BOARD
#define GADGET_BOARD DMXGADGET_BOARD_HUZZAH32_PROPMAKER_RF24
#endif
GADGET_CLASS gadget("Tinkerbell", GADGET_BOARD, LED_COUNT);

// DMX channels, from the gadget's DMX address on
struct dmxData {
  uint8_t intensity;
  uint8_t mode;        // 0-63 forward, 64-127 forward + bounce, 128-191 reverse, 192-255 reverse + bounce
  uint8_t start;       // start position (0-255 = first to last pixel)
  uint8_t end;         // end position
  uint8_t bounce;      // bounce position: the dot bounces between it and the end (forward) or start (reverse)
  uint8_t speed;       // 0 = one step per second, 255 = as fast as possible
  uint8_t red;
  uint8_t green;
  uint8_t blue;
} dmx_data;

enum dmxMode {
  MODE_FORWARD,
  MODE_FORWARD_BOUNCE,
  MODE_REVERSE,
  MODE_REVERSE_BOUNCE,
  MODE_UNINITIALIZED
};

enum State {
  RUNNING,
  BOUNCING,
  OFF
};

State state = RUNNING;
dmxMode previous_mode = MODE_UNINITIALIZED;
uint8_t previous_intensity = 0;
int current_position = 0;
int target_position = 0;
unsigned long next_step_millis = 0;

dmxMode modeOf(uint8_t value)
{
  switch (value >> 6) {
    case 0:  return MODE_FORWARD;
    case 1:  return MODE_FORWARD_BOUNCE;
    case 2:  return MODE_REVERSE;
    default: return MODE_REVERSE_BOUNCE;
  }
}

// DMX value 0-255 -> pixel 0..LED_COUNT-1
int pixelOf(uint8_t value)
{
  return ((gadget.strip.numPixels() - 1) * value) / 255;
}

// Random position between a and b (inclusive, either order)
int randomBetween(int a, int b)
{
  int lo = min(a, b);
  int hi = max(a, b);
  return lo + (rand() % (hi - lo + 1));
}

void setup() {
  gadget.setup();
}

void loop() {
  gadget.loop();

  gadget.getValues(gadget.dmxAddress.value(), sizeof(dmx_data), &dmx_data);
  dmxMode current_mode = modeOf(dmx_data.mode);
  int start = pixelOf(dmx_data.start);
  int end = pixelOf(dmx_data.end);
  int bounce = pixelOf(dmx_data.bounce);

  // Intensity went from zero to non-zero, or the mode changed: start over
  if (((previous_intensity == 0) && (dmx_data.intensity != 0)) || (previous_mode != current_mode)) {
    if ((current_mode == MODE_FORWARD) || (current_mode == MODE_FORWARD_BOUNCE)) {
      current_position = start;
      target_position = end;
    } else {
      current_position = end;
      target_position = start;
    }
    state = RUNNING;
    next_step_millis = millis();
  }
  previous_intensity = dmx_data.intensity;
  previous_mode = current_mode;

  if ((long)(millis() - next_step_millis) < 0) {
    delay(5);
    return;
  }

  // Draw the dot
  gadget.strip.clear();
  if ((state == RUNNING) || (state == BOUNCING)) {
    gadget.strip.setPixelColor(current_position,
                               (dmx_data.intensity * dmx_data.red) / 255,
                               (dmx_data.intensity * dmx_data.green) / 255,
                               (dmx_data.intensity * dmx_data.blue) / 255);
  }
  gadget.strip.show();

  // Move it one step, or turn around
  unsigned long step_millis = 1000 - (dmx_data.speed * 1000 / 255);
  if (current_position == target_position) {
    if ((current_mode == MODE_FORWARD) || (current_mode == MODE_REVERSE)) {
      state = OFF;
    } else {
      state = BOUNCING;
      step_millis += randomBetween(BOUNCE_DWELL_MIN, BOUNCE_DWELL_MAX);
      if (current_mode == MODE_FORWARD_BOUNCE) {
        target_position = randomBetween(bounce, end);
      } else {
        target_position = randomBetween(start, bounce);
      }
    }
  } else if (current_position < target_position) {
    current_position++;
  } else {
    current_position--;
  }
  next_step_millis = millis() + step_millis;
}
