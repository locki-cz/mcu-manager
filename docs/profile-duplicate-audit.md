# Profile Duplicate Audit

183 unique IDs; 164 catalog choices; 19 retained compatibility aliases.

Exact duplicate check: manufacturer + normalized board name + transport + complete build and bootloader settings.
CPU/revision, USB, CAN and USB-CAN bridge variants are not interchangeable. Name similarity alone never merges profiles.

## Merged Catalog Entries

- `esoterical_can_mainboard_bigtreetech_kraken` → `esoterical_bigtreetech_kraken_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_manta_e3ez` → `esoterical_bigtreetech_manta_e3ez_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_manta_m5p_v10` → `esoterical_bigtreetech_manta_m5p_v10_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_manta_m8p_v1_1` → `esoterical_bigtreetech_manta_m8p_v1_1_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_manta_m8p_v20` → `esoterical_bigtreetech_manta_m8p_v20_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_octopus_max_ez` → `esoterical_bigtreetech_octopus_max_ez_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_octopus_pro_v1_1` → `esoterical_bigtreetech_octopus_pro_v1_1_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_octopus_x7_troodon` → `esoterical_bigtreetech_octopus_x7_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_skr_pico` → `esoterical_bigtreetech_skr_pico_usb_can_bridge`
- `esoterical_can_mainboard_bigtreetech_skrat_v10` → `esoterical_bigtreetech_skrat_v10_usb_can_bridge`
- `esoterical_can_mainboard_fysetc_spider_pro` → `esoterical_fysetc_spider_pro_usb_can_bridge`
- `esoterical_can_mainboard_mellow_fly_super8` → `mellow_fly_super8_usb_can_bridge`
- `esoterical_can_mainboard_mellow_fly_super8_pro_h723` → `mellow_fly_super8_pro_h723_usb_can_bridge`
- `esoterical_can_toolhead_bigtreetech_mmb_v10` → `btt_mmb_can_v10`
- `esoterical_can_toolhead_bigtreetech_mmb_v20` → `btt_mmb_can_v20`
- `btt_ebb36_gen2_catalog` → `btt_ebb36_gen2_can`
- `btt_ebb42_gen2_catalog` → `btt_ebb42_gen2_can`
- `btt_ebb_sb2209_can_rp2040` → `esoterical_can_toolhead_bigtreetech_sb2209_rp2040`
- `esoterical_usb_toolhead_bigtreetech_sb2209_usb` → `btt_ebb_sb2209_usb_v10`

Reviewed source imports and their exact existing profiles share one catalog choice. Their source links and original IDs remain available. USB, native CAN and USB-CAN bridge modes are not merged with each other.
Incomplete references are labelled separately from executable profiles; a reference without a confirmed CPU/communication cannot be assumed equivalent to a ready profile.

## Remaining Exact Duplicates

None.
