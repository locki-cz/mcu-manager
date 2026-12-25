from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from mcu_manager.dfu_flash import profile_catalog, firmware_targets
from mcu_manager.profiles import HardwareProfile, best_profile_matches, load_profiles
from mcu_manager.status import device_actions
from mcu_manager.moonraker_component import MCUManagerComponent
from tools.enrich_ezflash_references import reference_settings
from tools.audit_profile_duplicates import signature

ROOT = Path(__file__).resolve().parents[1]


class ProfileClassificationTest(unittest.TestCase):
    def test_entire_catalog_has_correct_roles_and_manufacturers(self):
        profiles = load_profiles([ROOT / 'profiles'])
        self.assertEqual(len(profiles), 183)
        self.assertFalse(any(p.vendor == 'Esoterical' for p in profiles))
        signatures = [signature(p) for p in profiles if not p.alias_of]
        self.assertEqual(len(signatures), len(set(signatures)))
        catalog = {p['id']: p for p in profile_catalog([ROOT / 'profiles'])}
        self.assertEqual(len(catalog), len(profiles))
        self.assertEqual(sum(not p.get('alias_of') for p in catalog.values()), 164)
        for board in ('ebb36', 'ebb42'):
            prefix = f'btt_{board}_gen2_'
            visible = {key for key, row in catalog.items() if key.startswith(prefix) and not row.get('alias_of')}
            self.assertEqual(visible, {prefix + 'can', prefix + 'usb'})
            self.assertEqual(catalog[prefix + 'catalog']['alias_of'], prefix + 'can')
        self.assertEqual(catalog['esoterical_can_toolhead_bigtreetech_mmb_v20']['alias_of'], 'btt_mmb_can_v20')
        self.assertIn('esoterical', ' '.join(catalog['btt_mmb_can_v20']['settings']['sources']))
        self.assertEqual({p.id for p in profiles if p.category == 'adapter'}, {'btt_u2c', 'fysetc_ucan'})
        self.assertEqual(catalog['btt_rodent']['category'], 'vendor')
        self.assertEqual(catalog['cartographer_can']['category'], 'vendor')
        self.assertEqual(catalog['esoterical_can_toolhead_afc_pro']['vendor'], "Isik's Tech")
        self.assertEqual(catalog['esoterical_usb_toolhead_dragondinghy']['vendor'], 'Replimat Labs')
        self.assertEqual(sum(bool(p.reference) for p in profiles), 58)
        reference = catalog['esoterical_can_mainboard_mks_monster8_v2']
        self.assertEqual(reference['reference']['settings']['processor'], 'STM32F407')
        self.assertEqual(reference['settings']['klipper']['bootloader_offset'], '32KiB')
        self.assertTrue(reference['supports_klipper'])
        self.assertIn('5bb333a4', ' '.join(reference['settings']['sources']))

    def test_adapter_cannot_become_klipper_target_even_with_build_settings(self):
        profile = HardwareProfile('u2c', 'U2C', family='adapter', match={'chips': ['stm32g0b1xx']},
            build={'architecture': 'stm32', 'processor': 'STM32G0B1', 'communication': 'canbus', 'bootloader_offset': '8KiB'},
            flash={'method': 'can_katapult'}, initial_flash={'method': 'dfu_util'})
        actions = device_actions({'confirmed_profile': 'u2c', 'transport': 'can', 'canbus_uuid': 'abc'}, {}, profile)
        self.assertFalse(actions['can_build'])
        self.assertFalse(actions['can_flash'])
        self.assertTrue(actions['separate_firmware'])
        self.assertEqual(firmware_targets(profile), [])
        self.assertEqual(best_profile_matches([profile], 'stm32g0b1xx', 'can', 'u2c'), [])

    def test_ezflash_does_not_invent_application_offset_or_communication(self):
        settings = reference_settings({'mcu': {'mcu': 'stm32g0b1', 'architecture': 'STMicroelectronics STM32', 'clock': '8MHz'}})
        self.assertEqual(settings['processor'], 'STM32G0B1')
        self.assertNotIn('bootloader_offset', settings)
        self.assertNotIn('communication', settings)

    def test_unconfigured_can_bootloader_requires_explicit_hardware_confirmation(self):
        profile = next(p for p in load_profiles([ROOT / 'profiles']) if p.id == 'fysetc_erb_v20_can')
        device = {'transport': 'can', 'canbus_uuid': 'abcdef123456', 'runtime_app': 'Katapult',
                  'discovery_source': 'can_query_unconfigured'}
        confirmed = {'confirmed_profile': profile.id, 'confirmed_by_user': True}
        self.assertFalse(device_actions(device, {'confirmed_profile': profile.id}, profile)['can_flash'])
        self.assertTrue(device_actions(device, confirmed, profile)['can_flash'])
        self.assertFalse(device_actions({**device, 'runtime_app': 'Klipper'}, confirmed, profile)['can_flash'])


class AdapterBulkValidationTest(unittest.IsolatedAsyncioTestCase):
    async def test_server_rejects_adapter_before_aldis_or_profile_update(self):
        component = MCUManagerComponent.__new__(MCUManagerComponent)
        component.repo_path = ROOT
        component.devices_path = 'devices.yaml'
        component._run_json = AsyncMock(return_value={'devices': [{'id': 'u2c'}]})
        component._discover_command = Mock(return_value=[])
        component._profile_paths = Mock(return_value=[])
        profile = HardwareProfile('u2c', 'U2C', family='adapter')
        with patch('mcu_manager.moonraker_component.load_devices', return_value={'devices': [
            {'id': 'u2c', 'confirmed_profile': 'u2c', 'confirmed_by_user': True}]}), patch(
            'mcu_manager.moonraker_component.load_profiles', return_value=[profile]):
            with self.assertRaisesRegex(RuntimeError, 'Adapters'):
                await component._validate_legacy_device('u2c', True)
