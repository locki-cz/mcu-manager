import unittest
from unittest.mock import AsyncMock, Mock, patch
from io import BytesIO
from mcu_update_manager.moonraker_component import refresh_klipper_updater
from mcu_update_manager.confirmed_plans import ConfirmedPlans
from mcu_update_manager.moonraker_component import MCUUpdateManagerComponent


class Request:
    def __init__(self, **values):
        self.values = values
    def get_str(self, key, default=None):
        return self.values.get(key, default)


class HostReviewTest(unittest.IsolatedAsyncioTestCase):
    def test_updater_refresh_is_targeted_and_nonfatal(self):
        with patch('mcu_update_manager.moonraker_component.urlopen', return_value=BytesIO(b'{"result":{}}')) as send:
            self.assertTrue(refresh_klipper_updater('http://localhost/'))
            request = send.call_args.args[0]
            self.assertEqual(request.get_method(), 'POST')
            self.assertEqual(request.full_url, 'http://localhost/machine/update/refresh?name=klipper')
        with patch('mcu_update_manager.moonraker_component.urlopen', side_effect=TimeoutError()):
            self.assertFalse(refresh_klipper_updater('http://localhost'))

    async def asyncSetUp(self):
        self.component = MCUUpdateManagerComponent.__new__(MCUUpdateManagerComponent)
        self.component.klipper_path = '~/klipper'
        self.component.kalico_path = '~/kalico'
        self.component.moonraker_url = 'http://localhost'
        self.component.confirmed_plans = ConfirmedPlans()
        self.component._base_command = Mock(return_value=['python', '-m', 'mcu_update_manager.cli'])
        self.component._ensure_host_not_printing = AsyncMock()
        self.component._start_operation = AsyncMock(return_value={'status': 'queued'})
        self.component._run_json = AsyncMock(return_value={'status': 'planned', 'comparison': {'current': 'a' * 40, 'selected': 'b' * 40}})

    async def test_host_token_binds_project_even_when_commit_matches(self):
        preview = await self.component._handle_compare_firmware_ref(Request(firmware_ref='channel:kalico'))
        with self.assertRaisesRegex(ValueError, 'expired or changed'):
            await self.component._handle_switch_firmware_ref(Request(firmware_ref='channel:klipper',
                expected_current='a' * 40, expected_selected='b' * 40, confirmation_token=preview['confirmation_token']))
        self.component._start_operation.assert_not_awaited()

    async def test_host_token_is_single_use_and_no_source_plan_can_replay(self):
        preview = await self.component._handle_compare_firmware_ref(Request(firmware_ref='latest'))
        request = Request(firmware_ref='latest', expected_current='a' * 40, expected_selected='b' * 40,
                          confirmation_token=preview['confirmation_token'])
        result = await self.component._handle_switch_firmware_ref(request)
        self.assertEqual(result['status'], 'queued')
        with self.assertRaisesRegex(ValueError, 'expired or changed'):
            await self.component._handle_switch_firmware_ref(request)
        self.component._start_operation.assert_awaited_once()
