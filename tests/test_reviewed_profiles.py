from pathlib import Path
import unittest

from mcu_update_manager.dfu_flash import firmware_targets, generate_katapult_dot_config
from mcu_update_manager.prepare_build import generate_klipper_dot_config
from mcu_update_manager.profiles import load_profiles
from mcu_update_manager.status import device_actions
from tools.apply_reviewed_profiles import records, ALIASES

ROOT = Path(__file__).resolve().parents[1]


class ReviewedProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = {p.id: p for p in load_profiles([ROOT / 'profiles'])}

    def test_every_reviewed_build_and_bootloader_matches_transcribed_values(self):
        for record in records():
            with self.subTest(profile=record['id']):
                profile = self.profiles[record['id']]
                self.assertEqual(profile.build, record['build'])
                self.assertEqual(profile.bootloader, record['bootloader'])
                generate_klipper_dot_config(profile.build)
                if profile.bootloader:
                    generate_katapult_dot_config(profile.bootloader)
                self.assertTrue(profile.source)

    def test_can_direction_and_startup_pins_are_revision_specific(self):
        expected = {'fysetc_erb_v20_can': ('gpio0', 'gpio1'),
                    'esoterical_can_toolhead_fysetc_pitb_v10': ('gpio14', 'gpio13'),
                    'esoterical_can_toolhead_fysetc_pitb_v20': ('gpio9', 'gpio8'),
                    'esoterical_can_toolhead_mellow_fly_sb2040v3': ('gpio1', 'gpio0')}
        for identifier, pair in expected.items():
            config = self.profiles[identifier].build
            self.assertEqual((config['can_rx_gpio'], config['can_tx_gpio']), pair)
        self.assertEqual(self.profiles['mellow_fly_sb2040_v1_can'].build['gpio_pins_on_startup'], 'gpio24')
        self.assertEqual(self.profiles['esoterical_can_toolhead_mellow_fly_sb2040v3'].build['gpio_pins_on_startup'], '!gpio5')

    def test_direct_bootsel_boards_never_offer_katapult_or_can_bulk_flash(self):
        for identifier in ('fysetc_erb_v10_usb', 'esoterical_can_toolhead_fysetc_pitb_v10', 'esoterical_usb_toolhead_fysetc_pitb_v10'):
            profile = self.profiles[identifier]
            self.assertEqual(profile.build['bootloader_offset'], 'No bootloader')
            self.assertFalse(profile.bootloader)
            self.assertTrue(all(target['kind'] == 'klipper' for target in firmware_targets(profile)))
        profile = self.profiles['esoterical_can_toolhead_fysetc_pitb_v10']
        self.assertFalse(device_actions({'transport': 'can', 'canbus_uuid': 'abc'}, {'confirmed_profile': profile.id}, profile)['can_flash'])
        self.assertTrue(device_actions({'transport': 'can', 'canbus_uuid': 'abc'}, {'confirmed_profile': profile.id}, profile)['manual_flash_only'])

    def test_leviathan_clock_conflict_is_recorded_not_silently_overwritten(self):
        for mode in ('can', 'usb'):
            profile = self.profiles[f'esoterical_{mode}_mainboard_ldo_leviathan_v1_3']
            self.assertEqual(profile.build['clock_reference'], '25MHz crystal')
            self.assertEqual(profile.bootloader['clock_reference'], '25MHz crystal')

    def test_compatibility_aliases_have_the_same_executable_settings(self):
        for identifier, canonical in ALIASES.items():
            with self.subTest(alias=identifier):
                alias, active = self.profiles[identifier], self.profiles[canonical]
                self.assertEqual(alias.build, active.build)
                self.assertEqual(alias.bootloader, active.bootloader)
                self.assertEqual(alias.flash, active.flash)

    def test_sdcard_and_vendor_tools_are_not_advertised_as_dfu(self):
        for identifier in ('mellow_fly_cdy_v2_usb', 'mellow_fly_cdy_v3_usb', 'mellow_fly_gemini_v3_usb'):
            profile = self.profiles[identifier]
            self.assertEqual(firmware_targets(profile), [])
            self.assertNotIn(profile.flash['method'], ('can_katapult', 'klipper_make_flash_usb'))

    def test_octopus_max_usb_offset_conflict_does_not_produce_an_invalid_image(self):
        profile = self.profiles['esoterical_usb_mainboard_bigtreetech_octopus_max_ez']
        self.assertEqual(profile.build['bootloader_offset'], '128KiB')
        with self.assertRaisesRegex(ValueError, 'Unsupported bootloader offset for STM32H723'):
            generate_klipper_dot_config({**profile.build, 'bootloader_offset': '16KiB'})

    def test_usb_variants_do_not_inherit_can_or_bridge_pins(self):
        for record in records():
            if record['build']['communication'] != 'usb':
                continue
            profile = self.profiles[record['id']]
            for key in ('can_rx_pin', 'can_tx_pin', 'can_rx_gpio', 'can_tx_gpio', 'can_bitrate'):
                self.assertNotIn(key, profile.build)
            if profile.bootloader:
                self.assertEqual(profile.bootloader['communication'], 'usb')
