# DM-32 RF Activity LED modification

This repository contains a small overlay patch for the DM-32UV RadioFoundry-based firmware.

## Intended LED behaviour

- **Undecoded digital RF activity:** alternate the red and green LEDs.
- **Decoded digital voice:** retain the firmware's normal solid-green receive indication.
- **No detectable digital RF activity:** retain the normal idle LED state.
- **Transmit, scan, hotspot, broadcast FM, and existing timed LED indications:** retain their existing priority/behaviour.

The activity detector uses the receiver's reported RSSI and the radio squelch setting. It uses the existing DM-32 digital scan RSSI calibration as its starting point (−112 dBm at squelch 1, increasing 3 dB per squelch step), 3 dB release hysteresis, and a 150 ms activity hold. The red/green alternation changes colour every 250 ms.

## Source and build

The firmware source is maintained separately by RadioFoundry and the DM32 NXDN/P25 integration project. This repository is an overlay; it does not copy or modify either upstream repository. The patch is written against RadioFoundry commit `e89121e97a314f0ddd0475f848713ba10710d7db` and is intended to be applied after the DM32 integration patch stack has been prepared.

See [RF activity LED patch](rf-activity-led.patch).

## Status

The patch is under development. A successful patch application, cross-compile, and on-radio test are required before treating a firmware image as ready to flash. No prebuilt firmware is supplied by this repository yet.
