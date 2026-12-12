# DM-32 RF Activity LED modification

This is a personal overlay for the DM-32UV firmware project. It is maintained in this repository and does not modify the original developer's GitHub repository.

## LED behaviour

- **Undecoded digital RF activity:** alternate red and green, changing colour every 250 ms.
- **Decoded digital voice:** retain the firmware's normal solid-green receive indication.
- **No detectable digital RF activity:** retain the normal idle LED state.
- **Transmit, TX-deny, repeater-wake, stuck-PTT, LEDs Off, and scan indications:** retain their existing priority.
- The activity detector applies to supported digital modes, not FM or broadcast FM. It is suppressed while scanning, transmitting, in hotspot mode, or while the receiver is in battery-save sleep.

The detector uses the DM-32 DMR scan RSSI calibration as its starting point: −112 dBm at squelch 1, increasing by 3 dB per squelch level. It uses 3 dB release hysteresis and a 150 ms hold to bridge gaps between bursts. Actual RF threshold behaviour needs checking on the radio, as receiver RSSI calibration can vary.

## Install into a local DM32 build checkout

1. Clone the DM32 integration project locally: [donttellmeimcute/DM32-nxdn-p25](https://github.com/donttellmeimcute/DM32-nxdn-p25).
2. From this repository, run the installer and pass the path to that local checkout:

   ```sh
   python3 tools/enable_build_integration.py /path/to/DM32-nxdn-p25
   ```

3. In the DM32 checkout, run its normal build:

   ```sh
   python3 tools/build_current.py
   ```

The installer copies `rf-activity-led.patch` into the local checkout and adds one patch-application step at the end of its build preparation, before compilation. It does not commit or push changes to the original project.

## Files

- [`rf-activity-led.patch`](rf-activity-led.patch) — source overlay.
- [`tools/enable_build_integration.py`](tools/enable_build_integration.py) — local, idempotent build-hook installer.

## Validation status

The overlay has been authored against the RadioFoundry source used by the DM32 integration project. It has **not yet been confirmed by a complete C-SKY firmware build or an on-radio RF test**. Do not flash a build until compilation succeeds and the LED behaviour has been tested on the radio.
