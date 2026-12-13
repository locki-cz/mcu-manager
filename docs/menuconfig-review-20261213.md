# Menuconfig Review - 2026-12-13

57 specific profiles reviewed in this pass. 181 source IDs / 164 catalog choices; 98 unique complete MCU build configurations; 61 unique MCU records remain incomplete or require exact-profile selection.

Settings were transcribed from separate USB/CAN screenshots and manufacturer instructions. This is source/configuration review, not a physical-board flash test. Hardware revision and MCU confirmation remain mandatory.

CAN-labelled mainboard guides often describe USB-CAN bridge firmware with a USB Katapult bootloader. They are not native CAN bootloader configurations.

## Source Conflicts and Special Methods

- ERB V2 supports USB and CAN. Manufacturer screenshots specify CAN RX GPIO0 / TX GPIO1, Katapult, 16KiB.
- ERB V1 is direct USB with no bootloader. PITB V1 uses the manufacturer no-bootloader layout; its CAN pins are RX14/TX13. Direct-CAN updates require physical BOOTSEL/USB access.
- Esoterical PITB V1 USB page reuses V2 screenshots. Those screenshots are not used to select the V1 offset.
- PITB V2 CAN is RX9/TX8; SB2040 V1/V2 is RX4/TX5 with startup GPIO24, while V3 is RX1/TX0 with startup !GPIO5.
- Leviathan V1.3: USB and CAN/bridge images both show 25MHz, unlike the 12MHz EZFlash reference. Active build uses 25MHz and the discrepancy is retained in profile notes.
- Octopus MAX EZ: Esoterical USB Klipper screenshot shows 16KiB but its bootloader image shows 128KiB. [Official board configuration](https://raw.githubusercontent.com/Klipper3d/klipper/master/config/generic-bigtreetech-octopus-max-ez.cfg) confirms 128KiB; the generator now rejects 16KiB for STM32H723.
- CDY V2/V3 use SD-card firmware.bin. Gemini V3 uses the manufacturer geminiv3-flash tool and BOOT1 procedure. These are not silently replaced with a DFU/Katapult workflow or included in Update All.
- Generic Octopus and SKR-3 EZ family entries remain non-flashable until an exact CPU variant is selected. A screenshot showing one CPU is not proof that all revisions use it.

## Reviewed Settings

| Profile | MCU / clock | Klipper offset | Application mode / CAN RX-TX | Katapult mode / LED | Method |
| --- | --- | --- | --- | --- | --- |
| `esoterical_can_mainboard_mellow_fly_micro4` | RP2040 / internal RP2040 reference | 16KiB | usb_to_canbus_bridge gpio4/gpio5 | usb / disabled | usb_katapult_or_make_flash |
| `esoterical_can_toolhead_bigtreetech_ebb42_v1_2` | STM32G0B1 / 8MHz crystal | 8KiB | canbus PB0/PB1 | canbus / PA13 | can_katapult |
| `esoterical_can_toolhead_bigtreetech_sb2209_rp2040` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio4/gpio5 | canbus / gpio26 | can_katapult |
| `esoterical_can_toolhead_bigtreetech_eddy_duo` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio4/gpio5 | canbus / disabled | can_katapult |
| `esoterical_usb_toolhead_bigtreetech_eddy` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `btt_ebb_sb2209_usb_v10` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / gpio24 | klipper_make_flash_usb |
| `esoterical_usb_toolhead_bigtreetech_sb2209_usb` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / gpio24 | klipper_make_flash_usb |
| `fysetc_erb_v10_usb` | RP2040 / internal RP2040 reference | No bootloader | usb  | none / disabled | klipper_make_flash_usb |
| `fysetc_erb_v20_usb` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / gpio20 | klipper_make_flash_usb |
| `fysetc_erb_v20_can` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio0/gpio1 | canbus / gpio20 | can_katapult |
| `esoterical_can_toolhead_fysetc_pitb_v10` | RP2040 / internal RP2040 reference | No bootloader | canbus gpio14/gpio13 | none / disabled | rp2040_bootsel_only |
| `esoterical_usb_toolhead_fysetc_pitb_v10` | RP2040 / internal RP2040 reference | No bootloader | usb  | none / disabled | klipper_make_flash_usb |
| `esoterical_can_toolhead_fysetc_pitb_v20` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio9/gpio8 | canbus / gpio15 | can_katapult |
| `esoterical_usb_toolhead_fysetc_pitb_v20` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / gpio15 | klipper_make_flash_usb |
| `fysetc_sb_combo_v2` | STM32F072 / 12MHz crystal | 8KiB | canbus PB8/PB9 | canbus / !PC13 | can_katapult |
| `esoterical_usb_toolhead_fysetc_sb_combo_v2` | STM32F072 / 12MHz crystal | 8KiB | usb  | usb / !PC13 | klipper_make_flash_usb |
| `esoterical_can_toolhead_mks_thr36_v10` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio8/gpio9 | canbus / disabled | can_katapult |
| `esoterical_usb_toolhead_ldo_nitehawk36` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / !gpio8 | klipper_make_flash_usb |
| `mellow_fly_sb2040_v1_can` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio4/gpio5 | canbus / gpio24 | can_katapult |
| `mellow_fly_sb2040_v2_can` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio4/gpio5 | canbus / gpio24 | can_katapult |
| `mellow_fly_407zg_usb` | STM32F407 / 8MHz crystal | 32KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `mellow_fly_cdy_v2_usb` | STM32F407 / 8MHz crystal | 32KiB | usb  | none / disabled | sdcard |
| `mellow_fly_cdy_v3_usb` | STM32F407 / 8MHz crystal | 32KiB | usb  | none / disabled | sdcard |
| `mellow_fly_gemini_v2_usb` | STM32F405 / 8MHz crystal | 32KiB | usb  | none / disabled | klipper_make_flash_usb |
| `mellow_fly_gemini_v3_usb` | STM32F405 / 8MHz crystal | 32KiB | usb  | none / disabled | vendor_tool |
| `mellow_fly_rrf_e3_pro_v3_usb` | STM32F407 / 8MHz crystal | 32KiB | usb  | none / disabled | klipper_make_flash_usb |
| `esoterical_can_toolhead_dragondinghy` | STM32F072 / 12MHz crystal | 8KiB | canbus PB8/PB9 | canbus / PA14 | can_katapult |
| `esoterical_can_toolhead_afc_lite_for_boxturtle` | STM32H723 / 25MHz crystal | 128KiB | canbus PB8/PB9 | canbus / PA13 | can_katapult |
| `esoterical_usb_toolhead_dragondinghy` | STM32F072 / 12MHz crystal | 8KiB | usb  | usb / PA14 | klipper_make_flash_usb |
| `esoterical_usb_toolhead_afc_lite_for_boxturtle` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / PA13 | klipper_make_flash_usb |
| `esoterical_can_toolhead_afc_pro` | STM32H723 / 25MHz crystal | 128KiB | canbus PB8/PB9 | canbus / PC10 | can_katapult |
| `esoterical_can_mainboard_ldo_leviathan_v1_2` | STM32F446 / 12MHz crystal | 32KiB | usb_to_canbus_bridge PB5/PB6 | usb / PE1 | usb_katapult_or_make_flash |
| `esoterical_usb_mainboard_ldo_leviathan_v1_2` | STM32F446 / 12MHz crystal | 32KiB | usb  | usb / PE1 | klipper_make_flash_usb |
| `esoterical_can_mainboard_ldo_leviathan_v1_3` | STM32H743 / 25MHz crystal | 128KiB | usb_to_canbus_bridge PB5/PB6 | usb / PE1 | usb_katapult_or_make_flash |
| `esoterical_usb_mainboard_ldo_leviathan_v1_3` | STM32H743 / 25MHz crystal | 128KiB | usb  | usb / PE1 | klipper_make_flash_usb |
| `esoterical_can_mainboard_mellow_fly_d5p` | STM32F072 / 8MHz crystal | 8KiB | usb_to_canbus_bridge PB8/PB9 | usb / disabled | usb_katapult_or_make_flash |
| `esoterical_can_mainboard_mks_monster8_v2` | STM32F407 / 8MHz crystal | 32KiB | usb_to_canbus_bridge PB8/PB9 | usb / disabled | usb_katapult_or_make_flash |
| `esoterical_usb_mainboard_mellow_fly_d5p` | STM32F072 / 8MHz crystal | 8KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `esoterical_usb_mainboard_mks_monster8_v2` | STM32F407 / 8MHz crystal | 32KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `esoterical_usb_toolhead_ldo_nitehawk_sb` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / !gpio8 | klipper_make_flash_usb |
| `esoterical_can_toolhead_mellow_fly_sb2040v3` | RP2040 / internal RP2040 reference | 16KiB | canbus gpio1/gpio0 | canbus / !gpio5 | can_katapult |
| `esoterical_usb_mainboard_bigtreetech_kraken` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / PA14 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_manta_e3ez` | STM32G0B1 / 8MHz crystal | 8KiB | usb  | usb / PC7 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_manta_m5p_v10` | STM32G0B1 / 8MHz crystal | 8KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_manta_m8p_v1_1` | STM32G0B1 / 8MHz crystal | 8KiB | usb  | usb / PA13 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_manta_m8p_v20` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / PC3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_octopus_max_ez` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / PA14 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_octopus_x7_troodon` | STM32F407 / 8MHz crystal | 32KiB | usb  | usb / PA13 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_skr_3` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_skrat_v10` | STM32G0B1 / 8MHz crystal | 8KiB | usb  | usb / PE2 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_fysetc_spider_v10` | STM32F446 / 12MHz crystal | 32KiB | usb  | usb / PD3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_fysetc_spider_v2_2` | STM32F446 / 12MHz crystal | 32KiB | usb  | usb / PD3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_fysetc_spider_v2_3` | STM32F446 / 12MHz crystal | 32KiB | usb  | usb / PD3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_fysetc_spider_v30` | STM32F446 / 12MHz crystal | 32KiB | usb  | usb / PD3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_fysetc_spider_v30_h7` | STM32H723 / 25MHz crystal | 128KiB | usb  | usb / PD3 | klipper_make_flash_usb |
| `esoterical_usb_mainboard_mellow_fly_super8` | STM32F407 / 8MHz crystal | 32KiB | usb  | usb / disabled | klipper_make_flash_usb |
| `esoterical_usb_mainboard_bigtreetech_skr_pico` | RP2040 / internal RP2040 reference | 16KiB | usb  | usb / disabled | klipper_make_flash_usb |

## Evidence

- [USB / CAN guide index, pinned revisions](esoterical-usb-can-review.md)
- [Reviewed screenshot URLs and SHA256](reviewed-menuconfig-images.json)
- [USB mainboard screenshot URLs and SHA256](reviewed-usb-mainboard-images.json)
- Full per-profile source links are retained in each profile file.
- [Remaining incomplete records](incomplete-hardware-profiles.md)
