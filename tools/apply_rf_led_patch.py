#!/usr/bin/env python3
"""Apply the DM-32 RF activity LED change to a prepared RadioFoundry build tree."""
from pathlib import Path
import argparse
import sys


def replace_once(path: Path, old: str, new: str, marker: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    if marker in source:
        print(f"already applied: {label}")
        return
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one source match, found {count} in {path}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
    print(f"applied: {label}")


def replace_in_function(path: Path, signature: str, replacements: list[tuple[str, str, str, str]]) -> None:
    source = path.read_text(encoding="utf-8")
    start = source.find(signature)
    if start < 0:
        raise SystemExit(f"function not found: {signature} in {path}")
    next_function = source.find("\nstatic void ", start + len(signature))
    end = len(source) if next_function < 0 else next_function
    body = source[start:end]
    for old, new, marker, label in replacements:
        if marker in body:
            print(f"already applied: {label}")
            continue
        count = body.count(old)
        if count != 1:
            raise SystemExit(f"{label}: expected one source match, found {count} in {signature}")
        body = body.replace(old, new, 1)
        print(f"applied: {label}")
    path.write_text(source[:start] + body + source[end:], encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="prepared RadioFoundry firmware source tree")
    tree = parser.parse_args().tree.resolve()
    header = tree / "core/radio/radio_sm.h"
    radio = tree / "core/radio/radio_sm.c"
    test = tree / "tests/host/radioCoreTest.c"
    if not header.is_file() or not radio.is_file() or not test.is_file():
        parser.error("tree must be a prepared DM-32 RadioFoundry source tree")

    replace_once(
        header,
        "#define RADIO_LED_DENY_STEPS\t6",
        "#define RADIO_LED_DENY_STEPS\t6\n"
        "#define RADIO_LED_RF_ACTIVITY_STEP_MS\t250u\n"
        "#define RADIO_LED_RF_ACTIVITY_HOLD_MS\t150u",
        "RADIO_LED_RF_ACTIVITY_STEP_MS",
        "RF LED timing constants",
    )
    replace_once(
        header,
        "\tbool led_timed;\t\t\t// a timed signal was showing at the last outputs(): the tick keeps calling it",
        "\tbool led_timed;\t\t\t// a timed signal was showing at the last outputs(): the tick keeps calling it\n"
        "\tuint32_t rf_led_until_ms;\t// undecoded digital RF activity: brief hold after RSSI drops\n"
        "\tbool rf_led_active;",
        "rf_led_active;",
        "RF LED state",
    )
    replace_once(
        radio,
        "\tsm->led_timed = timed;",
        "\t// Undecoded RF has no call state to light the LED. Existing timed indications keep priority.\n"
        "\tif (sm->rf_led_active && !*red && !*green) {\n"
        "\t\t*red = ((now / RADIO_LED_RF_ACTIVITY_STEP_MS) & 1u) == 0;\n"
        "\t\t*green = !*red;\n"
        "\t\ttimed = true;\n"
        "\t}\n"
        "\tsm->led_timed = timed;",
        "if (sm->rf_led_active && !*red && !*green)",
        "red/green LED alternation",
    )

    outputs_logic = """\t// Restrict activity indication to digital voice modes that this build actually includes.
\tbool digital = false;
#if CONFIG_DMR
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_DMR;
#endif
#if CONFIG_P25
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_P25;
#endif
#if CONFIG_NXDN
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_NXDN;
#endif
#if CONFIG_YSF
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_YSF;
#endif
#if CONFIG_M17
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_M17;
#endif
#if CONFIG_DSTAR
\tdigital = digital || sm->view.ch.mode == RADIO_MODE_DSTAR;
#endif
\t// A valid call can be decoded but filtered (wrong talkgroup/NAC/RAN); it is not raw RF activity.
\tbool decoded = green;
#if CONFIG_DMR
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_DMR &&
\t\t(sm->view.dmr.state == RDMR_RX || sm->view.dmr.state == RDMR_RX_OTHER));
#endif
#if CONFIG_P25
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_P25 && (sm->view.p25.flags & RADIO_P25_RX) != 0);
#endif
#if CONFIG_NXDN
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_NXDN && (sm->view.nxdn.flags & RADIO_NXDN_RX) != 0);
#endif
#if CONFIG_YSF
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_YSF && (sm->view.ysf.flags & RADIO_YSF_RX) != 0);
#endif
#if CONFIG_M17
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_M17 && (sm->view.m17.flags & RADIO_M17_RX) != 0);
#endif
#if CONFIG_DSTAR
\tdecoded = decoded || (sm->view.ch.mode == RADIO_MODE_DSTAR && sm->view.dstar.rx);
#endif
\t// The published RSSI is peak-held; ignore the tail of a just-decoded call.
\tbool recent_rx = sm->view.last_rx_ms != 0 && sm->led_now - sm->view.last_rx_ms < RADIO_RSSI_HOLD_MS;
\tbool scanning = false;
#if CONFIG_SCAN
\tscanning = scan_on(&sm->scan);
#endif
\tif (decoded || recent_rx || tx || !digital || sm->hotspot || bcast || sm->view.am ||
\t    sm->view.rx_sleeping || scanning) {
\t\tsm->rf_led_active = false;
\t} else {
\t\t// Existing DMR scan calibration: SQL 1 is -112 dBm, +3 dB per squelch level.
\t\tint16_t threshold = RADIO_DMR_SQL_L1_DBM;
\t\tif (sm->view.squelch > 1) {
\t\t\tthreshold += (int16_t)(sm->view.squelch - 1u) * RADIO_SQL_DB_PER_STEP;
\t\t}
\t\tint16_t release = threshold - RADIO_SQL_HYST_DB;
\t\tif (sm->view.rssi_dbm != 0 && sm->view.rssi_dbm >= threshold) {
\t\t\tsm->rf_led_active = true;
\t\t\tsm->rf_led_until_ms = sm->led_now + RADIO_LED_RF_ACTIVITY_HOLD_MS;
\t\t} else if (sm->rf_led_active && sm->view.rssi_dbm != 0 && sm->view.rssi_dbm >= release) {
\t\t\tsm->rf_led_until_ms = sm->led_now + RADIO_LED_RF_ACTIVITY_HOLD_MS;
\t\t} else if (sm->rf_led_active && (int32_t)(sm->led_now - sm->rf_led_until_ms) >= 0) {
\t\t\tsm->rf_led_active = false;
\t\t}
\t}
"""
    replace_once(
        radio,
        "\tled_signals(sm, &red, &green);",
        outputs_logic + "\tled_signals(sm, &red, &green);",
        "bool digital = false;",
        "digital RF activity detection",
    )

    dmr_test = """\t// Undecoded RF flashes red/green, then clears after the RSSI peak-hold and LED hold expire.
\thw.st.rssi_dbm = -85;
\trun(2 * RADIO_POLL_MS);
\tCHECK(sm.view.state == RS_IDLE && hw.led[LED_RED] != hw.led[LED_GREEN]);
\tbool rf_red = hw.led[LED_RED], rf_green = hw.led[LED_GREEN];
\trun(250);
\tCHECK(hw.led[LED_RED] != rf_red && hw.led[LED_GREEN] != rf_green);
\thw.st.rssi_dbm = -125;
\trun(RADIO_RSSI_HOLD_MS + RADIO_LED_RF_ACTIVITY_HOLD_MS + 2 * RADIO_POLL_MS);
\tCHECK(!hw.led[LED_RED] && !hw.led[LED_GREEN]);
"""
    replace_in_function(
        test,
        "static void test_dmr_rx(void)",
        [
            ("\tdmr_start(false);\n", "\tdmr_start(false);\n\n" + dmr_test,
             "bool rf_red = hw.led[LED_RED]", "undecoded DMR carrier regression"),
            ("\tCHECK(hw.led[LED_GREEN] && !hw.audio);\t\t// FM speaker path stays off: DMR voice is PCM",
             "\tCHECK(hw.led[LED_GREEN] && !hw.led[LED_RED] && !hw.audio);\t// decoded DMR voice remains solid green",
             "!hw.led[LED_RED] && !hw.audio", "decoded DMR voice LED regression"),
            ("\tCHECK(sm.view.state == RS_IDLE && d->state == RDMR_IDLE && !hw.led[LED_GREEN]);",
             "\tCHECK(sm.view.state == RS_IDLE && d->state == RDMR_IDLE && !hw.led[LED_GREEN] && !hw.led[LED_RED]);",
             "d->state == RDMR_IDLE && !hw.led[LED_GREEN] && !hw.led[LED_RED]",
             "no false flash after decoded DMR call"),
            ("\tCHECK(sm.view.state == RS_RX && d->state == RDMR_RX_OTHER && d->call.dst == 3100 && !hw.led[LED_GREEN]);",
             "\tCHECK(sm.view.state == RS_RX && d->state == RDMR_RX_OTHER && d->call.dst == 3100 && !hw.led[LED_GREEN]);\n"
             "\tCHECK(!hw.led[LED_RED]);\t\t// decoded but filtered calls are not raw RF activity",
             "decoded but filtered calls are not raw RF activity",
             "filtered DMR call LED regression"),
        ],
    )


if __name__ == "__main__":
    main()
