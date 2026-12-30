import json
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from mcu_manager.bulk_update import aldis_steps, bulk_snapshot, run_bulk, update_with_aldis
from mcu_manager.moonraker_component import MCUManagerComponent


def target(name, bridge=False):
    return {'id': name, 'identity': name, 'profile': 'board', 'chip': 'stm32g0b1xx',
            'version': 'old', 'bridge': bridge, 'settings_digest': 'digest'}


def test_aldis_steps_show_both_devices_and_current_state():
    messages = [{'phase': 'stop-klipper'}, {'mcu': 'ebb', 'phase': 'build'},
                {'mcu': 'ebb', 'phase': 'flash'}, {'mcu': 'ebb', 'phase': 'verify'},
                {'mcu': 'mcu', 'phase': 'build'}]
    steps = aldis_steps({'state': 'running', 'messages': messages}, ['ebb', 'mcu'])
    states = {step['id']: step['status'] for step in steps}
    assert states['ebb:build'] == 'done'
    assert states['ebb:enter-bootloader'] == 'skipped'
    assert states['ebb:verify'] == 'done'
    assert states['mcu:build'] == 'running'
    assert states['mcu:flash'] == 'pending'
    assert states['reconnect'] == 'pending'
    failed = aldis_steps({'state': 'finished', 'messages': messages, 'result': {'outcome': 'failed'}}, ['ebb', 'mcu'])
    assert next(step for step in failed if step['id'] == 'mcu:build')['status'] == 'failed'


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

    async def profile_run(self, failure=None):
        rows = [{**target(name), 'engine': 'profile', 'target_version': 'new'} for name in ['ebb', 'mcu']]
        events = []
        async def service(action):
            events.append(action)
        async def prepare(operation, command, profile_update):
            events.append('build ' + command)
            if failure == 'build' and command == 'mcu':
                return {'build': {'status': 'failed', 'error': 'build failed'}}
            return ['flash', command]
        async def flash(command):
            events.append(' '.join(command))
            if failure == 'flash':
                return {'flash': {'status': 'failed', 'error': 'write failed'}}
            return {'flash': {'status': 'ok'}}
        async def validate(name, profile):
            return {**target(name), 'version': 'new' if 'start' in events else 'old'}
        component = SimpleNamespace(repo_path=self.root, build_root='builds', cache_path=self.root/'job.json',
            _query_print_state=Mock(side_effect=['standby', 'standby', 'unknown', 'unknown', 'standby']),
            _validate_legacy_device=validate, _profile_update_command=str,
            _prepare_legacy_update=prepare, _run_json=flash)
        component._ensure_not_printing = MCUManagerComponent._ensure_not_printing.__get__(component)
        operation = {'job_id': 'a' * 32, 'action': 'bulk_update'}
        with patch('mcu_manager.bulk_update.aldis_operation_lock', return_value=nullcontext()), patch(
                'mcu_manager.bulk_update.snapshot_operation_output', return_value=[]), patch('asyncio.sleep'), patch(
                'mcu_manager.bulk_update.klipper_service', service), patch(
                'mcu_manager.flash_firmware.service_was_active', side_effect=lambda: 'stop' not in events):
            result = await run_bulk(component, operation, {'targets': rows})
        self.assertIsNone(operation['device_id'])
        return result, events, operation['bulk_log']

    async def test_profile_batch_reconnects_once(self):
        result, events, log = await self.profile_run()
        self.assertEqual(result['status'], 'ok', result)
        self.assertEqual(events, ['build ebb', 'build mcu', 'stop', 'flash ebb', 'flash mcu', 'start'])
        self.assertIn('2/2 · mcu: Verified new', log)

    async def test_failed_build_does_not_stop_or_flash(self):
        result, events, _ = await self.profile_run('build')
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(events, ['build ebb', 'build mcu'])

    async def test_unavailable_state_blocks_initial_check_and_reconnect_timeout(self):
        for timeout in (0, 60):
            component = SimpleNamespace(server=SimpleNamespace(error=ValueError),
                                        _query_print_state=Mock(return_value='unknown'))
            clock = Mock()
            clock.time.side_effect = [0, 0, 0, 61]
            with patch('mcu_manager.moonraker_component.asyncio') as aio:
                aio.get_running_loop.return_value = clock
                aio.to_thread = AsyncMock(return_value='unknown')
                aio.sleep = AsyncMock()
                with self.assertRaisesRegex(ValueError, 'Cannot verify printer state'):
                    await MCUManagerComponent._ensure_not_printing(component, reconnect_timeout=timeout)
                self.assertEqual(aio.sleep.await_count, 1 if timeout else 0)

    async def test_reconnect_never_waits_out_a_print_or_pause(self):
        for state in ('printing', 'paused'):
            component = SimpleNamespace(server=SimpleNamespace(error=ValueError),
                                        _query_print_state=Mock(side_effect=['unknown', state, 'standby']))
            with patch('asyncio.sleep'), self.assertRaisesRegex(ValueError, 'printing or paused'):
                await MCUManagerComponent._ensure_not_printing(component, reconnect_timeout=60)
            self.assertEqual(component._query_print_state.call_count, 2)

    async def test_stops_on_first_failure_and_does_not_retry_other_engine(self):
        result, events, _ = await self.profile_run('flash')
        self.assertEqual(result['status'], 'failed')
        self.assertEqual([row['status'] for row in result['mcus']], ['failed', 'skipped'])
        self.assertEqual(events, ['build ebb', 'build mcu', 'stop', 'flash ebb', 'start'])

    async def test_aldis_group_uses_one_request(self):
        targets = [{**target(name), 'aldis_name': name} for name in ('ebb', 'mcu')]
        before = {'mcus': [{'name': t['id'], 'state': 'update_available', 'actions': ['update']} for t in targets]}
        after = {'run': {'run_id': 'new', 'state': 'finished', 'result': {'outcome': 'success',
                 'mcus': [{'name': t['id'], 'outcome': 'updated'} for t in targets]}}}
        with patch('mcu_manager.bulk_update.aldis_request', side_effect=[before, {}, after]) as request:
            await update_with_aldis(SimpleNamespace(cache_path=self.root/'job.json'), targets[0],
                                    {'job_id': 'a' * 32}, targets[1:])
        self.assertEqual(request.call_args_list[1].args[1:], ('update', {'mcus': ['ebb', 'mcu']}))

    async def test_aldis_completion_must_belong_to_new_run(self):
        row = {**target('ebb'), 'aldis_name': 'mcu ebb'}
        before = {'mcus': [{'name': 'mcu ebb', 'state': 'update_available', 'actions': ['update']}], 'run': {'run_id': 'old', 'state': 'finished'}}
        after = {'run': {'run_id': 'new', 'state': 'finished', 'messages': [], 'result': {'outcome': 'success', 'mcus': [{'name': 'mcu ebb', 'outcome': 'updated'}]}}}
        component = SimpleNamespace(cache_path=self.root/'job.json')
        with patch('mcu_manager.bulk_update.aldis_request', side_effect=[before, {}, after]):
            result = await update_with_aldis(component, row, {'job_id': 'a' * 32})
        self.assertEqual(result['status'], 'ok')

    async def test_aldis_bulk_retains_detailed_log(self):
        row = {**target('ebb'), 'aldis_name': 'ebb'}
        before = {'mcus': [{'name': 'ebb', 'state': 'update_available', 'actions': ['update']}]}
        after = {'run': {'run_id': '123', 'state': 'finished', 'messages': [{'message': 'compiled'}],
                         'result': {'outcome': 'success', 'mcus': [{'name': 'ebb', 'outcome': 'updated'}]}}}
        operation = {'job_id': 'a' * 32}
        self.component.cache_path = self.root / 'job.json'
        with patch('mcu_manager.bulk_update.aldis_request', side_effect=[before, {}, after]), patch(
                'mcu_manager.bulk_update.read_aldis_log', return_value='CC main.o\nLinking firmware'):
            await update_with_aldis(self.component, row, operation)
        self.assertIn('CC main.o', operation['bulk_log'])
        self.assertIn('compiled', operation['bulk_log'])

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
