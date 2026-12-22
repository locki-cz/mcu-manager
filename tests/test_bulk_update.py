import json
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from mcu_manager.bulk_update import bulk_snapshot, run_bulk, update_with_aldis


def target(name, bridge=False):
    return {'id': name, 'identity': name, 'profile': 'board', 'chip': 'stm32g0b1xx',
            'version': 'old', 'bridge': bridge, 'settings_digest': 'digest'}


class BulkUpdateTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.component = SimpleNamespace(repo_path=self.root, devices_path='devices.yaml', moonraker_url='http://localhost',
            _flash_plan_snapshot=Mock(return_value={'instance': {'commit': 'a' * 40}}),
            _validate_legacy_device=AsyncMock(side_effect=lambda name, _: target(name, name == 'mcu')))

    async def asyncTearDown(self):
        self.directory.cleanup()

    async def test_linux_host_uses_only_aldis_and_rechecks_included_config(self):
        cfg = self.root / 'printer.cfg'
        cfg.write_text('[include pi.cfg]\n')
        include = self.root / 'pi.cfg'
        include.write_text('[mcu rpi]\nserial: /tmp/klipper_host_mcu\n')
        self.component.printer_cfg = str(cfg)
        row = {'name': 'mcu rpi', 'state': 'update_available', 'actions': ['update'],
               'running_version': 'old', 'transport': {'type': 'serial', 'device': '/tmp/klipper_host_mcu'}}
        status = {'api_version': 1, 'mcus': [row]}
        command = ['bulk-update', '["rpi"]']
        with patch('mcu_manager.bulk_update.aldis_request', return_value=status) as request, patch(
                'mcu_manager.moonraker_component.query_running_host_version', return_value='new'):
            plan = await bulk_snapshot(self.component, command)
            host, = plan['targets']
            self.assertEqual(host['engine'], 'aldis')
            self.assertEqual(host['aldis_name'], 'mcu rpi')
            row['actions'] = []
            with self.assertRaisesRegex(ValueError, 'requires an eligible'):
                await bulk_snapshot(self.component, command)
            row['actions'] = ['update']
            include.write_text('[mcu rpi]\nserial: /dev/ttyACM0\n')
            request.reset_mock()
            with self.assertRaisesRegex(ValueError, 'identity'):
                await update_with_aldis(self.component, host, {})
            request.assert_called_once_with(self.component, 'status')
            self.component._validate_legacy_device.assert_not_awaited()

    async def test_without_aldis_uses_confirmed_profiles_and_bridge_last(self):
        saved = {'devices': [{'id': name, 'confirmed_by_user': True} for name in ['mcu', 'ebb']]}
        with patch('mcu_manager.bulk_update.load_devices', return_value=saved), patch(
            'mcu_manager.bulk_update.aldis_request', side_effect=OSError('not installed')), patch(
            'mcu_manager.moonraker_component.query_running_host_version', return_value='new'):
            snapshot = await bulk_snapshot(self.component, ['bulk-update', json.dumps(['mcu', 'ebb'])])
        self.assertEqual([row['id'] for row in snapshot['targets']], ['ebb', 'mcu'])
        self.assertTrue(all(row['engine'] == 'profile' for row in snapshot['targets']))

    async def test_prefers_aldis_and_never_ignores_its_safety_blocker(self):
        status = {'api_version': 1, 'mcus': [{'name': 'mcu ebb', 'state': 'update_available', 'actions': ['update']}]}
        with patch('mcu_manager.bulk_update.load_devices', return_value={'devices': [{'id': 'ebb', 'confirmed_by_user': True}]}), patch(
            'mcu_manager.bulk_update.aldis_request', return_value=status), patch(
            'mcu_manager.moonraker_component.query_running_host_version', return_value='new'):
            result = await bulk_snapshot(self.component, ['bulk-update', '["ebb"]'])
            self.assertEqual(result['targets'][0]['engine'], 'aldis')
            status['blocker'] = {'message': 'busy'}
            with self.assertRaisesRegex(ValueError, 'safety blocker'):
                await bulk_snapshot(self.component, ['bulk-update', '["ebb"]'])

    async def test_stops_on_first_failure_and_does_not_retry_other_engine(self):
        rows = [{**target(name), 'engine': 'profile', 'target_version': 'new'} for name in ['ebb', 'mcu']]
        component = SimpleNamespace(repo_path=self.root, build_root='builds', cache_path=self.root/'job.json',
            _ensure_not_printing=AsyncMock(), _validate_legacy_device=AsyncMock(return_value=target('ebb')),
            _profile_update_command=Mock(return_value=['build']),
            _run_legacy_update=AsyncMock(return_value={'flash': {'status': 'failed', 'error': 'write failed'}}))
        operation = {'job_id': 'a' * 32, 'action': 'bulk_update'}
        with patch('mcu_manager.bulk_update.aldis_operation_lock', return_value=nullcontext()), patch(
            'mcu_manager.bulk_update.snapshot_operation_output', return_value=[]):
            result = await run_bulk(component, operation, {'targets': rows})
        self.assertEqual(result['status'], 'failed')
        self.assertEqual([row['status'] for row in result['mcus']], ['failed', 'skipped'])
        component._run_legacy_update.assert_awaited_once()
        self.assertIsNone(operation['device_id'])

    async def test_aldis_completion_must_belong_to_new_run(self):
        row = {**target('ebb'), 'aldis_name': 'mcu ebb'}
        before = {'mcus': [{'name': 'mcu ebb', 'state': 'update_available', 'actions': ['update']}], 'run': {'run_id': 'old', 'state': 'finished'}}
        after = {'run': {'run_id': 'new', 'state': 'finished', 'messages': [], 'result': {'outcome': 'success', 'mcus': [{'name': 'mcu ebb', 'outcome': 'updated'}]}}}
        component = SimpleNamespace(cache_path=self.root/'job.json')
        with patch('mcu_manager.bulk_update.aldis_request', side_effect=[before, {}, after]):
            result = await update_with_aldis(component, row, {'job_id': 'a' * 32})
        self.assertEqual(result['status'], 'ok')

    async def test_unconfirmed_or_vendor_device_cannot_enter_bulk(self):
        with patch('mcu_manager.bulk_update.load_devices', return_value={'devices': [{'id': 'cartographer', 'confirmed_by_user': True}]}), patch(
            'mcu_manager.bulk_update.aldis_request', side_effect=OSError()), patch(
            'mcu_manager.moonraker_component.query_running_host_version', return_value='new'):
            self.component._validate_legacy_device.side_effect = ValueError('vendor firmware')
            with self.assertRaisesRegex(ValueError, 'vendor firmware'):
                await bulk_snapshot(self.component, ['bulk-update', '["cartographer"]'])
            with self.assertRaisesRegex(ValueError, 'confirmation'):
                await bulk_snapshot(self.component, ['bulk-update', '["unknown"]'])

    async def test_downgrade_uses_aldis_with_explicit_permission(self):
        status = {'api_version': 1, 'mcus': [{'name': 'mcu ebb', 'state': 'current', 'message': 'firmware is newer than host'}]}
        with patch('mcu_manager.bulk_update.load_devices', return_value={'devices': [{'id': 'ebb', 'confirmed_by_user': True}]}), patch(
            'mcu_manager.bulk_update.aldis_request', return_value=status), patch(
            'mcu_manager.moonraker_component.query_running_host_version', return_value='older'):
            snapshot = await bulk_snapshot(self.component, ['bulk-update', '["ebb"]'])
        row = snapshot['targets'][0]
        self.assertEqual(row['engine'], 'aldis')
        self.assertTrue(row['allow_downgrade'])
        after = {'run': {'run_id': 'new', 'state': 'finished', 'result': {'outcome': 'success', 'mcus': [{'name': 'mcu ebb', 'outcome': 'downgraded'}]}}}
        self.component.cache_path = self.root / 'job.json'
        with patch('mcu_manager.bulk_update.aldis_request', side_effect=[status, {}, after]) as request:
            result = await update_with_aldis(self.component, row, {'job_id': 'a' * 32})
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(request.call_args_list[1].args[2], {'mcus': ['mcu ebb'], 'allow_downgrade': True})

    async def test_downgrade_plan_cannot_silently_become_an_upgrade(self):
        row = {**target('ebb'), 'aldis_name': 'mcu ebb', 'allow_downgrade': True}
        status = {'mcus': [{'name': 'mcu ebb', 'state': 'update_available', 'actions': ['update']}]}
        with patch('mcu_manager.bulk_update.aldis_request', return_value=status) as request:
            with self.assertRaisesRegex(ValueError, 'eligibility changed'):
                await update_with_aldis(self.component, row, {})
        request.assert_called_once()
