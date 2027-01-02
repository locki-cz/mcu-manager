import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from mcu_manager.cartographer import (
    conversion_candidate, validate_conversion_request, read_usb_to_can_state,
    switch_cartographer_usb_to_can,
)


class ConversionTests(unittest.TestCase):
    def test_only_successful_deployment_is_a_completed_step(self):
        from mcu_manager.moonraker_component import operation_result_status
        step = dict(action='cartographer_usb_to_can', phase='deploy_katapult', status='awaiting_can_reconnect')
        self.assertEqual(operation_result_status(step), 'ok')
        self.assertEqual(operation_result_status({**step, 'phase': 'resume_deployer'}), 'ok')
        for change in (dict(phase='flash_can'), dict(error='failed'), dict(flash={'status': 'failed'})):
            self.assertEqual(operation_result_status({**step, **change}), 'failed')

    def test_retry_cannot_target_another_probe(self):
        state = dict(self.state(), candidate_uuid='bbbbbbbbbbbb')
        other = dict(uuid='cccccccccccc', application='Katapult', interface='can1')
        self.assertIsNone(conversion_candidate(state, [other]))
        with self.assertRaises(ValueError):
            validate_conversion_request(state, 'opaque-id', 'can1', '1000000', other['uuid'])
        validate_conversion_request(state, 'opaque-id', 'can1', '1000000', state['candidate_uuid'])

    def state(self):
        return {"status": "awaiting_can_reconnect", "conversion_id": "opaque-id",
                "expires_at": time.time() + 1800, "can_interface": "can1",
                "can_bitrate": "1000000", "usb_serial": "/dev/serial/by-id/usb-Cartographer_probe-if00",
                "baseline_uuids": ["aaaaaaaaaaaa"]}

    def test_only_unique_new_bootloader_on_original_interface_is_offered(self):
        node = lambda uuid, interface="can1": {"uuid": uuid, "application": "Katapult", "interface": interface}
        self.assertIsNone(conversion_candidate(self.state(), [node("aaaaaaaaaaaa")]))
        self.assertIsNone(conversion_candidate(self.state(), [node("bbbbbbbbbbbb", "can0")]))
        self.assertEqual(conversion_candidate(self.state(), [node("aaaaaaaaaaaa"), node("bbbbbbbbbbbb")]), "bbbbbbbbbbbb")
        self.assertIsNone(conversion_candidate(self.state(), [node("bbbbbbbbbbbb"), node("cccccccccccc")]))

    def test_forged_expired_replayed_and_mismatched_requests_are_rejected(self):
        state = self.state()
        args = (state, "opaque-id", "can1", "1000000", "bbbbbbbbbbbb")
        validate_conversion_request(*args)
        for candidate in (None, {**state, "expires_at": 0}, {**state, "conversion_id": "other"},
                          {**state, "can_interface": "can0"}, {**state, "can_bitrate": "500000"},
                          {**state, "status": "flashing"}):
            with self.subTest(state=candidate), self.assertRaises(ValueError):
                validate_conversion_request(candidate, *args[1:])
        with self.assertRaises(ValueError):
            validate_conversion_request(*args, serial="/dev/other")

    def test_old_or_expired_records_do_not_resume(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "cartographer/usb_to_can/state.json"
            path.parent.mkdir(parents=True)
            for state in ({"status": "awaiting_can_reconnect"}, {**self.state(), "expires_at": 0}, []):
                path.write_text(json.dumps(state))
                self.assertIsNone(read_usb_to_can_state(root))
            path.write_text(json.dumps(self.state()))
            self.assertIsNotNone(read_usb_to_can_state(root))

    def test_non_1m_deployer_is_refused_before_any_subprocess(self):
        with patch("mcu_manager.cartographer.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "fixed at 1000000"):
                switch_cartographer_usb_to_can(cartographer_firmware_path=None,
                    device_serial="/dev/example", can_bitrate="500000", execute=True)
            run.assert_not_called()

    def test_phase_two_without_a_conversion_cannot_execute(self):
        with patch("mcu_manager.cartographer.read_usb_to_can_state", return_value=None), patch(
                "mcu_manager.cartographer.subprocess.run") as run:
            with self.assertRaises(ValueError):
                switch_cartographer_usb_to_can(cartographer_firmware_path=None, phase="flash_can",
                    canbus_uuid="bbbbbbbbbbbb", execute=True)
            run.assert_not_called()

    def test_only_unique_confirmed_probe_can_skip_uuid_prompt(self):
        from mcu_manager.status import append_pending_usb_to_can_device
        saved = dict(canbus_uuid='BB:BB:BB:BB:BB:BB', can_interface='can1', transport='can',
                     confirmed_by_user=True, confirmed_profile='cartographer_can', cartographer_revision='v4.1')
        node = dict(uuid='bbbbbbbbbbbb', interface='can1', application='Katapult')
        with patch('mcu_manager.status.read_usb_to_can_state', return_value=dict(self.state(), hardware_revision='v4.1')), patch(
                'mcu_manager.status.inspect_cartographer_device', return_value=None):
            for change in ({}, dict(can_interface='can0'), dict(canbus_uuid='cccccccccccc'),
                           dict(confirmed_by_user=False), dict(cartographer_revision='v4.2'),
                           dict(confirmed_profile='other'), dict(duplicate=True)):
                discovery = {'devices': [], 'can_nodes': [node]}
                confirmed = {'probe': {**saved, **change}}
                if change.get('duplicate'):
                    confirmed['second'] = saved
                append_pending_usb_to_can_device(discovery, confirmed, cartographer_firmware_path=None,
                                                 can_bitrate='1000000', build_root='builds')
                self.assertEqual(discovery['devices'][0]['workflow']['matched_can_uuid'],
                                 None if change else node['uuid'], change)

    def test_status_never_confirms_or_infers_chip_for_a_candidate(self):
        from mcu_manager.status import append_pending_usb_to_can_device
        discovery = {"devices": [], "can_nodes": [
            {"uuid": "bbbbbbbbbbbb", "interface": "can1", "application": "Katapult"}]}
        with patch("mcu_manager.status.read_usb_to_can_state", return_value=self.state()), patch(
                "mcu_manager.status.inspect_cartographer_device", return_value=None):
            append_pending_usb_to_can_device(discovery, {}, cartographer_firmware_path=None,
                can_bitrate="1000000", build_root="builds")
        candidate = discovery["devices"][0]
        self.assertEqual(candidate["confirmation_status"], "needs_confirmation")
        self.assertIsNone(candidate["confirmed_profile"])
        self.assertIsNone(candidate["detected_chip"])
        self.assertEqual(candidate["workflow"]["conversion_id"], "opaque-id")

    def test_candidate_is_not_duplicated_as_unknown_device(self):
        from mcu_manager.status import append_pending_usb_to_can_device
        node = {"uuid": "bbbbbbbbbbbb", "interface": "can1", "application": "Katapult"}
        generic = {"id": "katapult_can_bbbbbbbbbbbb", "canbus_uuid": node['uuid'], "can_interface": "can1", "discovery_source": "can_query_unconfigured"}
        discovery = {"devices": [generic], "can_nodes": [node]}
        with patch("mcu_manager.status.read_usb_to_can_state", return_value=self.state()), patch("mcu_manager.status.inspect_cartographer_device", return_value=None):
            append_pending_usb_to_can_device(discovery, {}, cartographer_firmware_path=None, can_bitrate="1000000", build_root="builds")
        self.assertEqual([device['id'] for device in discovery['devices']], ['cartographer_usb_to_can_pending'])
        self.assertEqual(discovery['devices'][0]['canbus_uuid'], node['uuid'])


def test_cancel_conversion_requires_matching_id_and_only_deletes_state(tmp_path):
    from mcu_manager.cartographer import cancel_conversion, write_usb_to_can_state, usb_to_can_state_path
    from mcu_manager.cartographer_can_usb import state_path
    for direction, path in [('usb_to_can', usb_to_can_state_path(tmp_path)), ('can_to_usb', state_path(tmp_path))]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'conversion_id': 'current', 'status': 'awaiting_usb'}))
        with unittest.TestCase().assertRaises(ValueError):
            cancel_conversion(tmp_path, direction, 'stale')
        assert path.exists()
        cancel_conversion(tmp_path, direction, 'current')
        assert not path.exists()


@unittest.mock.patch('mcu_manager.cartographer_usb.require_status_support')
@unittest.mock.patch('mcu_manager.cartographer_usb.usb_port', return_value=Path('/usb/1'))
@unittest.mock.patch('mcu_manager.flash_firmware.service_was_active', return_value=True)
def test_usb_deployer_stops_and_restores_klipper_even_on_failure(_active, _port, _support, tmp_path):
    events = []
    def logged(command, log):
        events.append(command)
        if command == ['flash']:
            raise RuntimeError('flash failed')
    def nodes(runner, interface):
        assert events[-1][-2:] == ['stop', 'klipper']
        return []
    with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'python', 'flashtool': 'tool'}), \
         patch('mcu_manager.cartographer.cartographer_usb_deployer_plan', return_value={'status': 'planned', 'commands': [['flash']]}), \
         patch('mcu_manager.cartographer.conversion_can_nodes', side_effect=nodes), \
         patch('mcu_manager.cartographer.run_logged', side_effect=logged):
        result = switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path),
            device_serial='/dev/serial/by-id/usb-Cartographer_1', hardware_revision='v4.1',
            execute=True, build_root=tmp_path / 'build')
    assert result['status'] == 'failed'
    assert events[0][-2:] == ['stop', 'klipper']
    assert events[-1][-2:] == ['start', 'klipper']


def test_cancel_endpoint_refuses_active_operation(tmp_path):
    import asyncio
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    from mcu_manager.moonraker_component import MCUManagerComponent
    @asynccontextmanager
    async def lock(_acquire):
        yield
    request = SimpleNamespace(get_str=lambda key, default: {'direction': 'usb_to_can', 'conversion_id': 'id'}[key])
    component = SimpleNamespace(active_task=None, _journal=lambda: {'status': 'running'},
                                server=SimpleNamespace(error=lambda message: RuntimeError(message)),
                                repo_path=tmp_path, build_root='builds')
    with patch('mcu_manager.moonraker_component.wait_for_lock', lock), \
         patch('mcu_manager.cartographer.cancel_conversion') as cancel:
        with unittest.TestCase().assertRaisesRegex(RuntimeError, 'operation is running'):
            asyncio.run(MCUManagerComponent._handle_cartographer_cancel_conversion(component, request))
        cancel.assert_not_called()


def test_usb_recovery_requires_saved_identity_and_conversion_id(tmp_path):
    from mcu_manager.cartographer import write_usb_to_can_state
    state = {'status': 'awaiting_usb_recovery', 'conversion_id': 'current', 'expires_at': time.time() + 300,
             'baseline_uuids': [], 'can_interface': 'can0', 'can_bitrate': '1000000',
             'hardware_revision': 'v3', 'usb_port': '/sys/usb/1'}
    write_usb_to_can_state(state, tmp_path)
    args = dict(cartographer_firmware_path=None, phase='resume_deployer', conversion_id='current',
                build_root=tmp_path, execute=True)
    with unittest.TestCase().assertRaisesRegex(ValueError, 'recovery state'):
        switch_cartographer_usb_to_can(**args)
    state['katapult_serial'] = '/dev/serial/by-id/usb-katapult_stm32f042x6_123-if00'
    write_usb_to_can_state(state, tmp_path)
    with unittest.TestCase().assertRaisesRegex(ValueError, 'recovery state'):
        switch_cartographer_usb_to_can(**{**args, 'conversion_id': 'stale'})


def test_usb_recovery_refuses_port_change_before_and_after_verification(tmp_path):
    import subprocess
    from mcu_manager.cartographer import write_usb_to_can_state
    image = tmp_path / 'vendor/firmware/v2-v3/katapult-deployer/katapult-deployer-1m.bin'
    image.parent.mkdir(parents=True)
    image.write_bytes(b'deployer')
    state = {'status': 'awaiting_usb_recovery', 'conversion_id': 'current', 'expires_at': time.time() + 300,
             'baseline_uuids': [], 'can_interface': 'can0', 'can_bitrate': '1000000',
             'hardware_revision': 'v3', 'usb_port': str(Path('/sys/usb/1')),
             'katapult_serial': '/dev/serial/by-id/usb-katapult_stm32f042x6_123-if00'}
    write_usb_to_can_state(state, tmp_path / 'build')
    args = dict(cartographer_firmware_path=str(tmp_path / 'vendor'), phase='resume_deployer',
                conversion_id='current', build_root=tmp_path / 'build', execute=True)
    report = subprocess.CompletedProcess([], 0, 'Katapult Connected\nMCU type: stm32f042x6\nApplication Start: 0x8002000\nStatus Request Complete', '')
    for ports in ([Path('/sys/usb/2')], [Path('/sys/usb/1'), Path('/sys/usb/2')]):
        writes = []
        with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'py', 'flashtool': 'tool'}), \
             patch('mcu_manager.cartographer_usb.require_status_support'), \
             patch('mcu_manager.cartographer_usb.usb_port', side_effect=ports), \
             patch('mcu_manager.flash_firmware.service_was_active', return_value=False), \
             patch('mcu_manager.cartographer.conversion_can_nodes', return_value=[]), \
             patch('mcu_manager.cartographer.subprocess.run', return_value=report), \
             patch('mcu_manager.cartographer.run_logged', side_effect=lambda command, log: writes.append(command)):
            result = switch_cartographer_usb_to_can(**args)
        assert result['status'] == 'failed'
        assert not writes
        assert read_usb_to_can_state(tmp_path / 'build')['conversion_id'] == 'current'


def test_failure_entering_bootloader_keeps_state_without_guessing_serial(tmp_path):
    from mcu_manager.cartographer import read_usb_to_can_state
    image = tmp_path / 'firmware/v2-v3/katapult-deployer/katapult-deployer-1m.bin'
    image.parent.mkdir(parents=True)
    image.write_bytes(b'deployer')
    with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'py', 'flashtool': 'tool'}), \
         patch('mcu_manager.cartographer_usb.require_status_support'), \
         patch('mcu_manager.cartographer_usb.usb_port', return_value=Path('/sys/usb/1')), \
         patch('mcu_manager.flash_firmware.service_was_active', return_value=False), \
         patch('mcu_manager.cartographer.conversion_can_nodes', return_value=[]), \
         patch('mcu_manager.cartographer.run_logged', side_effect=RuntimeError('entry failed')):
        result = switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path),
            device_serial='/dev/serial/by-id/usb-Cartographer_probe', hardware_revision='v3',
            execute=True, build_root=tmp_path / 'build')
    assert result['status'] == 'failed'
    state = read_usb_to_can_state(tmp_path / 'build')
    assert state['status'] == 'awaiting_usb_recovery'
    assert not state.get('katapult_serial')


def test_pending_ui_only_offers_retry_for_recorded_usb_katapult():
    from mcu_manager.status import append_pending_usb_to_can_device
    base = {'status': 'awaiting_usb_recovery', 'conversion_id': 'current', 'expires_at': time.time() + 300,
            'baseline_uuids': [], 'can_interface': 'can0', 'can_bitrate': '1000000',
            'hardware_revision': 'v3', 'usb_serial': '/dev/serial/by-id/usb-Cartographer_probe',
            'usb_port': '/sys/usb/1'}
    for serial in (None, '/dev/serial/by-id/usb-katapult_stm32f042x6_123-if00'):
        discovery = {'devices': [], 'can_nodes': []}
        with patch('mcu_manager.status.read_usb_to_can_state', return_value={**base, 'katapult_serial': serial}), \
             patch('mcu_manager.status.inspect_cartographer_device', return_value=None):
            append_pending_usb_to_can_device(discovery, {}, cartographer_firmware_path=None, can_bitrate='1000000', build_root='unused')
        workflow = discovery['devices'][0]['workflow']
        assert workflow['usb_recovery_pending'] is True
        assert workflow['usb_recovery_available'] is bool(serial)
        assert workflow['probe_version'] == 'v3'


def test_uncertain_deployer_can_continue_only_with_verified_new_can_probe(tmp_path):
    import subprocess
    from mcu_manager.cartographer import write_usb_to_can_state
    state = {'status': 'awaiting_usb_recovery', 'conversion_id': 'current', 'expires_at': time.time() + 300,
             'baseline_uuids': ['aaaaaaaaaaaa'], 'can_interface': 'can0', 'can_bitrate': '1000000',
             'hardware_revision': 'v3', 'usb_port': '/sys/usb/1'}
    write_usb_to_can_state(state, tmp_path / 'build')
    node = {'uuid': 'bbbbbbbbbbbb', 'interface': 'can0', 'application': 'Katapult'}
    report = subprocess.CompletedProcess([], 0, 'Katapult Connected\nMCU type: stm32f042x6\nApplication Start: 0x8002000\nStatus Request Complete', '')
    def logged(command, log):
        with Path(log).open('a', encoding='utf-8') as stream:
            stream.write('Programming Complete\nVerification Complete\n')
    with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'py', 'flashtool': 'tool'}), \
         patch('mcu_manager.cartographer_usb.require_status_support'), \
         patch('mcu_manager.cartographer.cartographer_can_firmware_plan', return_value={'status': 'planned', 'firmware': 'Cartographer_8kib_offset.bin', 'commands': [['flash']]}), \
         patch('mcu_manager.cartographer.conversion_can_nodes', return_value=[node]), \
         patch('mcu_manager.cartographer.subprocess.run', return_value=report), \
         patch('mcu_manager.cartographer.run_logged', side_effect=logged):
        result = switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path),
            phase='flash_can', conversion_id='current', canbus_uuid='bbbbbbbbbbbb', firmware_version='6.3.0',
            execute=True, build_root=tmp_path / 'build')
    assert result['status'] == 'ok'
    assert read_usb_to_can_state(tmp_path / 'build') is None


def test_usb_recovery_restores_active_klipper_after_flash_failure(tmp_path):
    import subprocess
    from mcu_manager.cartographer import write_usb_to_can_state
    image = tmp_path / 'vendor/firmware/v2-v3/katapult-deployer/katapult-deployer-1m.bin'
    image.parent.mkdir(parents=True)
    image.write_bytes(b'deployer')
    state = {'status': 'awaiting_usb_recovery', 'conversion_id': 'current', 'expires_at': time.time() + 300,
             'baseline_uuids': [], 'can_interface': 'can0', 'can_bitrate': '1000000',
             'hardware_revision': 'v3', 'usb_port': str(Path('/sys/usb/1')),
             'katapult_serial': '/dev/serial/by-id/usb-katapult_stm32f042x6_123-if00'}
    write_usb_to_can_state(state, tmp_path / 'build')
    report = subprocess.CompletedProcess([], 0, 'Katapult Connected\nMCU type: stm32f042x6\nApplication Start: 0x8002000\nStatus Request Complete', '')
    calls = []
    def logged(command, log):
        calls.append(command)
        if command[0] != 'sudo':
            raise RuntimeError('write failed')
    def nodes(runner, interface):
        assert calls[-1][-2:] == ['stop', 'klipper']
        return []
    with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'py', 'flashtool': 'tool'}), \
         patch('mcu_manager.cartographer_usb.require_status_support'), \
         patch('mcu_manager.cartographer_usb.usb_port', return_value=Path('/sys/usb/1')), \
         patch('mcu_manager.flash_firmware.service_was_active', return_value=True), \
         patch('mcu_manager.cartographer.conversion_can_nodes', side_effect=nodes), \
         patch('mcu_manager.cartographer.subprocess.run', return_value=report), \
         patch('mcu_manager.cartographer.run_logged', side_effect=logged):
        result = switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path / 'vendor'),
            phase='resume_deployer', conversion_id='current', build_root=tmp_path / 'build', execute=True)
    assert result['status'] == 'failed'
    assert calls[0][-2:] == ['stop', 'klipper']
    assert calls[-1][-2:] == ['start', 'klipper']
    assert read_usb_to_can_state(tmp_path / 'build')['conversion_id'] == 'current'
