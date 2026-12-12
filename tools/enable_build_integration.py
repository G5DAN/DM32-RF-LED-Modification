#!/usr/bin/env python3
"""Install the personal RF-activity LED overlay into a local DM32 build checkout."""
from pathlib import Path
import argparse
import shutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dm32_repo", type=Path, help="path to a local DM32-nxdn-p25 checkout")
    args = parser.parse_args()
    target = args.dm32_repo.resolve()
    build_script = target / "tools" / "build_current.py"
    overlay_source = Path(__file__).resolve().parent / "apply_rf_led_patch.py"
    overlay_dest = target / "tools" / "apply_rf_led_patch.py"
    if not build_script.is_file() or not (target / "integration" / "current").is_dir():
        parser.error("the target must be a DM32-nxdn-p25 source checkout")
    if not overlay_source.is_file():
        parser.error(f"overlay script not found: {overlay_source}")

    source = build_script.read_text(encoding="utf-8")
    anchor = "\trun('python3', tree / 'tools/i18n.py', '--sync', cwd=tree)"
    hook = "\trun('python3', ROOT / 'tools/apply_rf_led_patch.py', tree, cwd=ROOT)"
    if hook not in source:
        if anchor not in source:
            parser.error("could not find the expected build_current.py integration point; no changes made")
        source = source.replace(anchor, hook + "\n" + anchor, 1)
        build_script.write_text(source, encoding="utf-8")
    shutil.copy2(overlay_source, overlay_dest)
    print("Installed RF activity LED overlay.")
    print("Next, run the normal build from the DM32 checkout:")
    print("  python3 tools/build_current.py")


if __name__ == "__main__":
    main()
