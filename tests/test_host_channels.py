from contextlib import ExitStack
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from mcu_update_manager.firmware_source import FirmwareRepoOptions, inspect_firmware_repo, switch_firmware_ref
from mcu_update_manager.host_channels import prepare_channel, switch_channel


def git(root, *args):
    result = subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, check=True)
    return result.stdout.strip()


class HostChannelsTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.remote = self.root/'remote'
        self.remote.mkdir()
        git(self.remote, 'init', '-b', 'main')
        git(self.remote, 'config', 'user.email', 'test@example.invalid')
        git(self.remote, 'config', 'user.name', 'Test')
        (self.remote/'source.py').write_text('old\n')
        git(self.remote, 'add', '.')
        git(self.remote, 'commit', '-m', 'old host')
        self.old = git(self.remote, 'rev-parse', 'HEAD')
        self.repo = self.root/'host'
        git(self.root, 'clone', str(self.remote), str(self.repo))
        (self.repo/'addon.py').write_text('local add-on\n')
        (self.remote/'source.py').write_text('new\n')
        git(self.remote, 'commit', '-am', 'new host')
        self.new = git(self.remote, 'rev-parse', 'HEAD')
        self.active = inspect_firmware_repo(FirmwareRepoOptions('klipper', str(self.repo)))
        self.active['channel'] = 'klipper'
        self.config = self.root/'printer.cfg'
        self.config.write_text('[printer]\n')

    def tearDown(self):
        self.directory.cleanup()

    def channels(self):
        return patch('mcu_update_manager.host_channels.CHANNELS', {'kalico': (str(self.remote), 'main', 'Kalico')})

    def runtime(self, stack):
        service = stack.enter_context(patch('mcu_update_manager.firmware_source.service_command'))
        stack.enter_context(patch('mcu_update_manager.firmware_source.verify_host_preflight'))
        stack.enter_context(patch('mcu_update_manager.firmware_source.verify_running_host', return_value={'state': 'ready'}))
        stack.enter_context(patch('mcu_update_manager.firmware_source.moonraker_info', return_value={'config_file': str(self.config)}))
        stack.enter_context(patch('mcu_update_manager.host_channels.install_requirements'))
        return service

    def test_channel_preview_does_not_change_checkout_or_origin(self):
        with self.channels():
            target = prepare_channel(self.repo, 'channel:kalico')
        self.assertEqual(target['commit'], self.new)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), self.old)
        self.assertEqual(git(self.repo, 'remote', 'get-url', 'origin'), str(self.remote))
        for invalid in ['channel:custom', 'channel:https://bad.invalid', 'host-commit:kalico:HEAD', 'host-commit:kalico:--help']:
            with self.channels(), self.assertRaises(ValueError):
                prepare_channel(self.repo, invalid)

    def test_channel_apply_preserves_addons_and_backs_up_configuration(self):
        with ExitStack() as stack:
            stack.enter_context(self.channels())
            service = self.runtime(stack)
            result = switch_channel(root=self.repo, active=self.active, firmware_ref='channel:kalico', execute=True,
                restart_host=True, moonraker_url='http://localhost', expected_current=self.old, expected_selected=self.new)
        self.assertEqual(result['status'], 'ok', result)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), self.new)
        self.assertEqual(git(self.repo, 'branch', '--show-current'), 'mcu-update-manager/kalico')
        self.assertEqual((self.repo/'addon.py').read_text(), 'local add-on\n')
        self.assertTrue((Path(result['backup'])/'printer-config/printer.cfg').is_file())
        self.assertEqual([call.args[0] for call in service.call_args_list], ['stop', 'start'])

    def test_changed_review_never_stops_the_host(self):
        with ExitStack() as stack:
            stack.enter_context(self.channels())
            service = self.runtime(stack)
            result = switch_channel(root=self.repo, active=self.active, firmware_ref='channel:kalico', execute=True,
                restart_host=True, moonraker_url='http://localhost', expected_current=self.old, expected_selected=self.old)
        self.assertEqual(result['status'], 'blocked')
        service.assert_not_called()

    def test_recorded_rollback_stays_pinned_but_can_update_again(self):
        with ExitStack() as stack:
            stack.enter_context(self.channels())
            self.runtime(stack)
            result = switch_channel(root=self.repo, active=self.active, firmware_ref='host-commit:kalico:' + self.old,
                execute=True, restart_host=True, moonraker_url='http://localhost')
        self.assertEqual(result['status'], 'ok', result)
        self.assertEqual(git(self.repo, 'branch', '--show-current'), '')
        with patch('mcu_update_manager.host_channels.install_requirements'):
            updated = switch_firmware_ref(firmware_ref='latest', klipper_path=str(self.repo), kalico_path=None, execute=True)
        self.assertEqual(updated['status'], 'ok', updated)
        self.assertEqual(git(self.repo, 'rev-parse', 'HEAD'), self.new)

    def test_dependency_failure_does_not_start_new_host(self):
        with ExitStack() as stack:
            stack.enter_context(self.channels())
            service = self.runtime(stack)
            stack.enter_context(patch('mcu_update_manager.host_channels.install_requirements', side_effect=ValueError('dependency failure')))
            result = switch_channel(root=self.repo, active=self.active, firmware_ref='channel:kalico', execute=True,
                restart_host=True, moonraker_url='http://localhost')
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(result['klipper_left_stopped'])
        self.assertEqual([call.args[0] for call in service.call_args_list], ['stop'])

    def test_latest_dependency_failure_never_restarts_the_host(self):
        with ExitStack() as stack:
            service = self.runtime(stack)
            stack.enter_context(patch('mcu_update_manager.host_channels.install_requirements', side_effect=ValueError('dependency failure')))
            result = switch_firmware_ref(firmware_ref='latest', klipper_path=str(self.repo), kalico_path=None,
                execute=True, restart_host=True, moonraker_url='http://localhost')
        self.assertEqual(result['status'], 'failed', result)
        self.assertEqual([call.args[0] for call in service.call_args_list], ['stop'])
