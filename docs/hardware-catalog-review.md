# Hardware Catalog Review

Profiles: 181. EZFlash variants: 108. Reference matches imported: 58.
Source revision: `5bb333a4b4c6d896ec8e2ca7bf21d262eb688d0c`. [EZFlash catalog](https://github.com/Klipper-EZFlash/klipper-ezflash/blob/5bb333a4b4c6d896ec8e2ca7bf21d262eb688d0c/klipper_ezflash/boards/boards.json).

All profile data remain visible: 181 source IDs, 179 catalog choices and two retained MMB compatibility aliases. See [duplicate audit](profile-duplicate-audit.md). Adapters and vendor firmware are excluded from Klipper/Kalico Update all.
EZFlash reference values are separate from executable build configuration. Name matching does not prove a physical board revision.
This EZFlash catalog does not specify complete bootloader/application offsets. Those are not inferred from CPU type.
Existing verified configurations are not overwritten. Importing references never enables flashing.

| Profile | Manufacturer | Category | Missing local build settings | EZFlash reference |
| --- | --- | --- | --- | --- |
| btt_u2c | BigTreeTech | adapter | Not applicable: separate firmware | - |
| fysetc_ucan | FYSETC | adapter | Not applicable: separate firmware | - |
| cartographer_can | Cartographer | vendor | Not applicable: separate firmware | - |
| cartographer_usb | Cartographer | vendor | Not applicable: separate firmware | - |
| esoterical_can_toolhead_dragondinghy | Replimat Labs | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_toolhead_dragondinghy | Replimat Labs | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_kraken | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_kraken_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_kraken | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Kraken |
| esoterical_usb_mainboard_bigtreetech_kraken | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Kraken |
| esoterical_bigtreetech_manta_e3ez_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_manta_e3ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta E3EZ |
| esoterical_usb_mainboard_bigtreetech_manta_e3ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta E3EZ |
| btt_manta_m4p | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M4P |
| btt_manta_m5p | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_manta_m5p_v10_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_manta_m5p_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M5P v1.0 |
| esoterical_usb_mainboard_bigtreetech_manta_m5p_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M5P v1.0 |
| btt_manta_m8p | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_manta_m8p_v1_1_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_manta_m8p_v1_1 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M8P v1.1 |
| esoterical_usb_mainboard_bigtreetech_manta_m8p_v1_1 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M8P v1.1 |
| btt_manta_m8p_v20 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M8P v2.0 |
| esoterical_bigtreetech_manta_m8p_v20_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_manta_m8p_v20 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M8P v2.0 |
| esoterical_usb_mainboard_bigtreetech_manta_m8p_v20 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Manta M8P v2.0 |
| btt_octopus | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_mainboard_bigtreetech_octopus | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_mainboard_bigtreetech_octopus | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_octopus_max_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus Max EZ |
| esoterical_bigtreetech_octopus_max_ez_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_octopus_max_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus Max EZ |
| esoterical_usb_mainboard_bigtreetech_octopus_max_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus Max EZ |
| btt_octopus_pro | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_octopus_pro_v1_1_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_octopus_pro_v1_1 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus Pro v1.1 |
| esoterical_bigtreetech_octopus_stm32f407_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_bigtreetech_octopus_stm32f429_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_bigtreetech_octopus_stm32f446_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_bigtreetech_octopus_stm32h723_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_bigtreetech_octopus_x7_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_octopus_x7_troodon | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus X7 (Troodon) |
| esoterical_usb_mainboard_bigtreetech_octopus_x7_troodon | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Octopus X7 (Troodon) |
| btt_skr_3 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR-3 |
| esoterical_bigtreetech_skr_3_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_skr_3 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR-3 |
| esoterical_usb_mainboard_bigtreetech_skr_3 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR-3 |
| btt_skr_3_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_mainboard_bigtreetech_skr_3_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_mainboard_bigtreetech_skr_3_ez | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_skr_3_ez_stm32h723_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_bigtreetech_skr_3_ez_stm32h743_usb_can_bridge | BigTreeTech | mcu | - | - |
| btt_skr_mini_e3 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_skr_pico | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR Pico |
| esoterical_bigtreetech_skr_pico_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_skr_pico | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR Pico |
| esoterical_usb_mainboard_bigtreetech_skr_pico | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKR Pico |
| btt_skr_pro_v12 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_skr_v14 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_skrat | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_bigtreetech_skrat_v10_usb_can_bridge | BigTreeTech | mcu | - | - |
| esoterical_can_mainboard_bigtreetech_skrat_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKRat v1.0 |
| esoterical_usb_mainboard_bigtreetech_skrat_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SKRat v1.0 |
| custom_stm32h723_can | Custom | mcu | - | - |
| custom_stm32h723_usb | Custom | mcu | architecture, processor, clock_reference, bootloader_offset | - |
| fysetc_aio_ii | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_big_dipper | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_catalyst_k | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_chameleon_x5 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Chameleon X5 |
| fysetc_cheetah | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_cheetah_v20 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_cheetah_v30 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_e4 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_f6_v13 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_fysetc_hexa_distro_fusion_usb_can_bridge | FYSETC | mcu | - | - |
| fysetc_s6 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_spider | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_fysetc_spider_king_usb_can_bridge | FYSETC | mcu | - | - |
| fysetc_spider_king | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_mainboard_fysetc_spider_pro | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_fysetc_spider_pro_usb_can_bridge | FYSETC | mcu | - | - |
| esoterical_fysetc_spider_v10_usb_can_bridge | FYSETC | mcu | - | - |
| esoterical_usb_mainboard_fysetc_spider_v10 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Spider v1.0 |
| esoterical_fysetc_spider_v2_2_usb_can_bridge | FYSETC | mcu | - | - |
| esoterical_usb_mainboard_fysetc_spider_v2_2 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Spider v2.2 |
| esoterical_fysetc_spider_v2_3_usb_can_bridge | FYSETC | mcu | - | - |
| esoterical_usb_mainboard_fysetc_spider_v2_3 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Spider v2.3 |
| esoterical_fysetc_spider_v30_usb_can_bridge | FYSETC | mcu | - | - |
| esoterical_usb_mainboard_fysetc_spider_v30 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Spider v3.0 |
| esoterical_usb_mainboard_fysetc_spider_v30_h7 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_spider_v3_h7 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_stridemax_dual_fd_v2 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| isik_ouroboros_usb | Isik's Tech | mcu | - | - |
| esoterical_can_mainboard_ldo_leviathan_v1_2 | LDO | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Leviathan v1.2 |
| esoterical_usb_mainboard_ldo_leviathan_v1_2 | LDO | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Leviathan v1.2 |
| esoterical_can_mainboard_ldo_leviathan_v1_3 | LDO | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Leviathan v1.3 |
| esoterical_usb_mainboard_ldo_leviathan_v1_3 | LDO | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Leviathan v1.3 |
| mellow_fly_407zg_usb | Mellow | mcu | - | - |
| mellow_fly_cdy_v2_usb | Mellow | mcu | - | - |
| mellow_fly_cdy_v3_usb | Mellow | mcu | - | - |
| mellow_fly_d5_can | Mellow | mcu | - | - |
| mellow_fly_d5_usb | Mellow | mcu | - | - |
| esoterical_can_mainboard_mellow_fly_d5p | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_mainboard_mellow_fly_d5p | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_dp5_can | Mellow | mcu | - | - |
| mellow_fly_e3_v2_can | Mellow | mcu | - | - |
| mellow_fly_e3_v2_usb_can_bridge | Mellow | mcu | - | - |
| mellow_fly_gemini_v2_usb | Mellow | mcu | - | - |
| mellow_fly_gemini_v3_usb | Mellow | mcu | - | - |
| esoterical_can_mainboard_mellow_fly_micro4 | Mellow | mcu | bootloader_offset | FLY Micro4 |
| mellow_fly_rrf_e3_pro_v3_usb | Mellow | mcu | - | - |
| esoterical_can_mainboard_mellow_fly_super8 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | FLY Super8 |
| esoterical_usb_mainboard_mellow_fly_super8 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | FLY Super8 |
| mellow_fly_super8_can | Mellow | mcu | - | - |
| mellow_fly_super8_usb_can_bridge | Mellow | mcu | - | - |
| esoterical_can_mainboard_mellow_fly_super8_pro_h723 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_super8_pro_h723_usb_can_bridge | Mellow | mcu | - | - |
| esoterical_can_mainboard_mks_monster8_v2 | MKS | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Monster8 v2 |
| esoterical_usb_mainboard_mks_monster8_v2 | MKS | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Monster8 v2 |
| btt_mmb_can_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_bigtreetech_mmb_v10 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_mmb_can_v20 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | MMB CAN v2.0 |
| esoterical_can_toolhead_bigtreetech_mmb_v20 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | MMB CAN v2.0 |
| esoterical_can_toolhead_afc_lite_for_boxturtle | Isik's Tech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_toolhead_afc_lite_for_boxturtle | Isik's Tech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_afc_pro | Isik's Tech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_ebb2240_2209_can | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_ebb36_can_catalog | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_ebb36_gen2_can | BigTreeTech | mcu | - | - |
| btt_ebb36_gen2_catalog | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | EBB36 Gen2 v1.0 |
| btt_ebb36_gen2_usb | BigTreeTech | mcu | - | - |
| btt_ebb36_v12_can | BigTreeTech | mcu | - | - |
| btt_ebb42_can_catalog | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_ebb42_gen2_can | BigTreeTech | mcu | - | - |
| btt_ebb42_gen2_catalog | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | EBB42 Gen2 v1.0 |
| btt_ebb42_gen2_usb | BigTreeTech | mcu | - | - |
| esoterical_can_toolhead_bigtreetech_ebb42_v1_2 | BigTreeTech | mcu | bootloader_offset | EBB42 v1.2 |
| btt_ebb_sb2209_can_rp2040 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| btt_ebb_sb2209_usb_v10 | BigTreeTech | mcu | bootloader_offset | - |
| esoterical_usb_toolhead_bigtreetech_eddy | BigTreeTech | mcu | bootloader_offset | Eddy USB |
| esoterical_can_toolhead_bigtreetech_eddy_duo | BigTreeTech | mcu | bootloader_offset | Eddy Duo |
| esoterical_usb_toolhead_bigtreetech_mmb | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_toolhead_bigtreetech_sb2209_usb | BigTreeTech | mcu | bootloader_offset | - |
| esoterical_can_toolhead_bigtreetech_sb2209_and_sb2240 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_bigtreetech_sb2209_rp2040 | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | SB2209 (RP2040) |
| btt_vivid | BigTreeTech | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_catalyst_k_toolhead | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_erb_v10_usb | FYSETC | mcu | bootloader_offset | - |
| fysetc_erb_v20_can | FYSETC | mcu | bootloader_offset, can_rx_pin, can_tx_pin | - |
| fysetc_erb_v20_usb | FYSETC | mcu | bootloader_offset | - |
| esoterical_usb_toolhead_fysetc_h36 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_h36_combo | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_h36_combo_v2 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_toolhead_fysetc_h36_v2 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_fysetc_h36_v20 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| fysetc_hexa_distro_fusion | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Hexa Distro Fusion |
| fysetc_m36_hub_v1 | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_fysetc_pitb_v10 | FYSETC | mcu | bootloader_offset | PITB v1.0 |
| esoterical_usb_toolhead_fysetc_pitb_v10 | FYSETC | mcu | bootloader_offset | PITB v1.0 |
| esoterical_can_toolhead_fysetc_pitb_v20 | FYSETC | mcu | bootloader_offset | PITB v2.0 |
| esoterical_usb_toolhead_fysetc_pitb_v20 | FYSETC | mcu | bootloader_offset | PITB v2.0 |
| fysetc_sb_can_toolhead | FYSETC | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_usb_toolhead_fysetc_sb_combo_v2 | FYSETC | mcu | bootloader_offset | SB Combo v2 |
| fysetc_sb_combo_v2 | FYSETC | mcu | bootloader_offset | SB Combo v2 |
| esoterical_usb_toolhead_ldo_nitehawk36 | LDO | mcu | - | Nitehawk36 |
| esoterical_usb_toolhead_ldo_nitehawk_sb | LDO | mcu | architecture, processor, clock_reference, communication, bootloader_offset | Nitehawk-SB |
| esoterical_can_toolhead_mellow_fly_ercf | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_sb2040_v1_can | Mellow | mcu | - | - |
| mellow_fly_sb2040_v2_can | Mellow | mcu | - | - |
| mellow_fly_sb2040_v2_usb | Mellow | mcu | - | - |
| esoterical_can_toolhead_mellow_fly_sb2040v1_v2 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_mellow_fly_sb2040v3 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_sht36_can | Mellow | mcu | - | - |
| esoterical_can_toolhead_mellow_fly_sht36_and_sht42 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_sht36_v2_gd32f103_can | Mellow | mcu | - | - |
| mellow_fly_sht36_v2_stm32f072_can | Mellow | mcu | - | - |
| esoterical_can_toolhead_mellow_fly_sht36v2 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| esoterical_can_toolhead_mellow_fly_sht36v3 | Mellow | mcu | architecture, processor, clock_reference, communication, bootloader_offset | - |
| mellow_fly_sht42_can | Mellow | mcu | - | - |
| esoterical_can_toolhead_mks_thr36_v10 | MKS | mcu | bootloader_offset | THR36 v1.0 |
| btt_rodent | BigTreeTech | vendor | Not applicable: separate firmware | - |

## Manufacturer Corrections

- AFC-Lite / AFC-Pro: [Isik's Tech](https://github.com/xbst/AFC-Lite), MMU controllers.
- DragonDinghy: [Replimat Labs](https://drachenkaetzchen.github.io/DragonDinghy/), expansion board.
- U2C / UCAN: [BTT](https://global.bttwiki.com/U2C.html) / [FYSETC](https://github.com/FYSETC/UCAN), CandleLight USB-CAN adapters.
- Rodent: [BTT CNC / FluidNC controller](https://global.bttwiki.com/Rodent.html), not an adapter.
- Esoterical is a guide author/source, not a hardware manufacturer.
