#!/usr/bin/env python3
"""Generate a catalog inventory, not a claim of hardware testing."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mcu_update_manager.dfu_flash import profile_catalog

catalog = profile_catalog([ROOT / "profiles"])
choices = [item for item in catalog if not item.get("alias_of")]
lines = ["# Hardware catalog", "",
         f"**{len(choices)} catalog choices / {len(catalog)} source IDs**, including USB/CAN/CPU variants and retained aliases.",
         "A complete configuration does not guarantee hardware validation. Check the exact",
         "revision, processor, pins and offsets before confirming. Vendor firmware is separate.", "",
         "| Vendor | Board / variant | Category | Build settings | Initial flash targets |",
         "| --- | --- | --- | --- | --- |"]
for item in sorted(choices, key=lambda x: (str(x["category"]), str(x["vendor"]), str(x["name"]))):
    readiness = "Separate firmware" if item["category"] != "mcu" else "Complete" if item["verification"]["ready"] else "Additional build settings required"
    targets = ", ".join(t["label"] for t in item["targets"]) or "Not offered"
    aliases = "; aliases: " + ", ".join(alias["id"] for alias in item.get("aliases", [])) if item.get("aliases") else ""
    lines.append(f"| {item['vendor']} | {item['name']}{aliases} | {item['category']} | {readiness} | {targets} |")
lines += ["", "Generated from the catalog by tools/hardware_list.py.",
          "See [CONTRIBUTING](../CONTRIBUTING.md) to request or add hardware.", ""]
(ROOT / "docs/hardware.md").write_text("\n".join(lines), encoding="utf-8")
