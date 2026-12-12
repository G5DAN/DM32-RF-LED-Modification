# DM-32 RF Activity LED modification

This is a personal overlay for the DM-32UV firmware project. It is maintained in this repository and does not modify the original developer's GitHub repository.

## LED behaviour

- **Undecoded digital RF activity:** alternate red and green, changing colour every 250 ms.
- **Decoded digital voice:** retain the firmware's normal solid-green receive indication.
- **Decoded but filtered calls:** do not get mistaken for undecoded RF activity.
- **No detectable digital RF activity:** retain the normal idle LED state.
- **Transmit, TX-deny, repeater-wake, stuck-PTT, LEDs Off, and scan indications:** retain their existing priority.
- The activity detector applies to supported digital modes, not FM or broadcast FM. It is suppressed while scanning, transmitting, in hotspot mode, or while the receiver is in battery-save sleep.

The detector uses the DM-32 DMR scan RSSI calibration as its starting point: −112 dBm at squelch 1, increasing by 3 dB per squelch level. It uses 3 dB release hysteresis, ignores the RSSI tail after a decoded call, and uses a 150 ms hold to bridge gaps between bursts. Actual RF threshold behaviour needs checking on the radio, as receiver RSSI calibration can vary.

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

The installer copies `tools/apply_rf_led_patch.py` into the local checkout and adds one step to the build preparation. The overlay script applies the changes using unique source anchors and stops if the expected source does not match. It does not commit or push changes to the original project.

## Files

- [`tools/apply_rf_led_patch.py`](tools/apply_rf_led_patch.py) — source overlay and host regression test changes.
- [`tools/enable_build_integration.py`](tools/enable_build_integration.py) — local, idempotent build-hook installer.
- [`.github/workflows/firmware-checks.yml`](.github/workflows/firmware-checks.yml) — host regression tests and C-SKY firmware build.

## Validation status

The host tests and full C-SKY build are being run against the pinned DM32 integration source. A successful build and host test run are still required before a firmware image is considered ready. A physical-radio RF test is also required before flashing it as a working release.
