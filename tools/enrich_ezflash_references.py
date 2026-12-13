#!/usr/bin/env python3
"""Import traceable reference data, never authorize builds from name similarity."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.audit_ezflash_guides import key
from mcu_update_manager.dfu_flash import missing_build_settings
from mcu_update_manager.profiles import automatic_build_ready, load_profiles


def reference_settings(entry: dict) -> dict:
    mcu = entry.get("mcu", {})
    cpu = str(mcu.get("mcu", "")).upper()
    settings = {"processor": cpu}
    if "STM32" in str(mcu.get("architecture")):
        settings["architecture"] = "stm32"
    elif "RP2040" in str(mcu.get("architecture")):
        settings["architecture"] = "rp2040"
    if mcu.get("clock"):
        clock = str(mcu["clock"])
        settings["clock_reference"] = "Internal clock" if clock.upper() == "INTERNAL" else clock + " crystal"
    if isinstance(entry.get("usb"), str):
        settings["usb_pins"] = entry["usb"]
    if isinstance(entry.get("CAN_Bridge"), dict):
        for source, target in (("can_rx", "can_rx_pin"), ("can_tx", "can_tx_pin")):
            if entry["CAN_Bridge"].get(source):
                settings[target] = entry["CAN_Bridge"][source]
    return settings


def enrich(catalog: Path, revision: str, report: Path, apply: bool = False) -> None:
    data = json.loads(catalog.read_text(encoding="utf-8"))
    entries = [(vendor, variant, entry) for vendors in data.values() for vendor, boards in vendors.items()
               for variants in boards.values() for variant, entry in variants.items()]
    source = f"https://github.com/Klipper-EZFlash/klipper-ezflash/blob/{revision}/klipper_ezflash/boards/boards.json"
    profiles = load_profiles([ROOT / "profiles"])
    alias_count = sum(bool(profile.alias_of) for profile in profiles)
    retained_references = sum(bool(profile.reference) for profile in profiles)
    rows = []
    matched = 0
    for profile in profiles:
        matches = [(variant, entry) for vendor, variant, entry in entries
                   if vendor.casefold() == profile.vendor.casefold() and key(vendor + " " + variant) == key(profile.name)]
        reference = "-"
        if profile.category == "mcu" and not automatic_build_ready(profile.build) and len(matches) == 1:
            variant, entry = matches[0]
            matched += 1
            reference = variant
            evidence = {
                "source": source, "revision": revision, "variant": variant,
                "documentation": entry.get("documentation"), "settings": reference_settings(entry),
                "instructions": entry.get("instructions", {}),
                "notes": "Board-name reference. Confirm revision/CPU; bootloader offsets and complete build settings must be verified separately.",
            }
            if apply and not profile.reference:
                # Append structured evidence without rewriting hand-maintained settings/comments.
                with Path(profile.path).open("a", encoding="utf-8") as file:
                    file.write("\n" + reference_yaml({"reference": evidence}))
        missing = ", ".join(missing_build_settings(profile)) if profile.category == "mcu" else "Not applicable: separate firmware"
        rows.append(f"| {profile.id} | {profile.vendor} | {profile.category} | {missing or '-'} | {reference} |")
    report.write_text("\n".join([
        "# Hardware Catalog Review", "", f"Source records: {len(profiles)}. Catalog choices: {len(profiles) - alias_count}. EZFlash variants: {len(entries)}. Retained reference supplements: {retained_references}. Remaining name matches: {matched}.",
        f"Source revision: `{revision}`. [EZFlash catalog]({source}).", "",
        f"All profile data remain visible: {len(profiles)} source IDs, {len(profiles) - alias_count} catalog choices and {alias_count} retained compatibility aliases. See [duplicate audit](profile-duplicate-audit.md). Adapters and vendor firmware are excluded from Klipper/Kalico Update all.",
        "EZFlash reference values are separate from executable build configuration. Name matching does not prove a physical board revision.",
        "This EZFlash catalog does not specify complete bootloader/application offsets. Those are not inferred from CPU type.",
        "Existing verified configurations are not overwritten. Importing references never enables flashing.", "",
        "| Profile | Manufacturer | Category | Missing local build settings | EZFlash reference |",
        "| --- | --- | --- | --- | --- |", *rows, "",
        "## Manufacturer Corrections", "",
        "- AFC-Lite / AFC-Pro: [Isik's Tech](https://github.com/xbst/AFC-Lite), MMU controllers.",
        "- DragonDinghy: [Replimat Labs](https://drachenkaetzchen.github.io/DragonDinghy/), expansion board.",
        "- U2C / UCAN: [BTT](https://global.bttwiki.com/U2C.html) / [FYSETC](https://github.com/FYSETC/UCAN), CandleLight USB-CAN adapters.",
        "- Rodent: [BTT CNC / FluidNC controller](https://global.bttwiki.com/Rodent.html), not an adapter.",
        "- Esoterical is a guide author/source, not a hardware manufacturer.", "",
    ]), encoding="utf-8")
    print(f"Profiles: {len(profiles)}; EZFlash variants: {len(entries)}; reference supplements: {matched}")


def reference_yaml(data: dict, indent: int = 0) -> str:
    lines = []
    for key, value in data.items():
        if value is None:
            continue
        prefix = " " * indent + key + ":"
        if isinstance(value, dict):
            lines.append(prefix + "\n" + reference_yaml(value, indent + 2).rstrip())
        else:
            lines.append(prefix + " " + json.dumps(value, ensure_ascii=True))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--report", type=Path, default=ROOT / "docs/hardware-catalog-review.md")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    enrich(args.catalog, args.revision, args.report, args.apply)
