import json
from pathlib import Path
import tempfile
import unittest

from mcu_update_manager.history import collect_history, operation_event, record_aldis, record_operation, snapshot_operation_output


class HistoryTests(unittest.TestCase):
    def test_log_snapshot_is_bounded_redacted_and_survives_later_flashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            device_root = root / 'builds' / 'ebb'
            device_root.mkdir(parents=True)
            log = device_root / 'flash.log'
            log.write_text('discarded-prefix\n' + 'x' * 20000 + '\nhttps://user:password@example.com/result\nProgramming complete')
            output = snapshot_operation_output({'flash': {'flash_log': str(log)}, 'worker_command': ['secret']},
                                              build_root=root / 'builds', device_id='ebb')
            self.assertEqual(len(output), 1)
            self.assertLess(len(output[0]['message']), 17000)
            self.assertIn('retained tail', output[0]['message'])
            self.assertIn('Programming complete', output[0]['message'])
            self.assertNotIn('password', output[0]['message'])
            self.assertNotIn('discarded-prefix', output[0]['message'])
            journal = root / 'operation.json'
            record_operation(journal, {'job_id': 'a' * 32, 'status': 'ok', 'history_output': output})
            log.write_text('A different flash')
            event = collect_history(journal)['events'][0]
            self.assertIn('Programming complete', event['messages'][0]['message'])
            self.assertNotIn('A different flash', json.dumps(event))

    def test_log_snapshot_rejects_other_devices_external_paths_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            other = root / 'builds' / 'mcu' / 'flash.log'
            other.parent.mkdir(parents=True)
            other.write_text('private output')
            external = root / 'secret.log'
            external.write_text('private output')
            output = snapshot_operation_output({'log': str(external), 'build': {'build_log': str(other)},
                'worker_command': ['secret'], 'arbitrary': str(other)}, build_root=root / 'builds', device_id='ebb')
            self.assertEqual(output, [])
            self.assertEqual(snapshot_operation_output(None, build_root=root, device_id=None), [])

    def test_only_terminal_operations_are_recorded_without_executable_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / 'operation.json'
            operation = {'job_id': 'a' * 32, 'action': 'flash', 'status': 'running',
                         'worker_command': ['secret'], 'history_context': {'before_version': 'v1'}}
            record_operation(journal, operation)
            self.assertEqual(collect_history(journal)['events'], [])
            operation['status'] = 'ok'
            record_operation(journal, operation)
            event = collect_history(journal)['events'][0]
            self.assertEqual(event['before_version'], 'v1')
            self.assertNotIn('secret', json.dumps(event))

    def test_invalid_operation_shapes_are_ignored(self):
        self.assertIsNone(operation_event([]))
        self.assertIsNone(operation_event({'job_id': '../escape', 'status': 'ok'}))
        event = operation_event({'job_id': 'b' * 32, 'status': 'failed', 'history_context': []})
        self.assertEqual(event['before_version'], '')

    def test_aldis_run_is_idempotent_and_does_not_invent_completion_time(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / 'operation.json'
            status = {'run': {'run_id': '1794131100761', 'state': 'finished',
                             'messages': [{'mcu': 'ebb', 'message': 'updating from v1 to v2'}],
                             'result': {'outcome': 'success', 'mcus': [{'name': 'ebb', 'outcome': 'success'}]}}}
            record_aldis(journal, status)
            record_aldis(journal, status)
            events = collect_history(journal)['events']
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]['devices'][0]['target_version'], 'v2')
            self.assertEqual(events[0]['completed_at'], '')

    def test_malformed_agent_collections_do_not_break_history(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / 'operation.json'
            journal.write_text('[]')
            record_aldis(journal, {'run': {'run_id': 'test', 'state': 'finished', 'messages': None,
                                         'result': {'outcome': 'failed', 'mcus': None}}})
            self.assertEqual(collect_history(journal)['events'][0]['status'], 'failed')

    def test_host_history_keeps_exact_rollback_channel_and_commit(self):
        event = operation_event({'job_id': 'a' * 32, 'action': 'switch_firmware_ref', 'status': 'ok',
            'result': {'repository': {'current_full_head': 'b' * 40, 'channel': 'kalico', 'current_version': 'v1'},
                       'target': {'commit': 'c' * 40, 'channel': 'klipper'}, 'repository_after': {'version': 'v2'}}})
        self.assertEqual(event['host']['before_commit'], 'b' * 40)
        self.assertEqual(event['host']['before_channel'], 'kalico')
        self.assertEqual(event['installed_version'], 'v2')
        self.assertEqual(event['before_version'], 'v1')

    def test_profile_bulk_history_includes_device_results_and_logs(self):
        event = operation_event({'job_id': 'a' * 32, 'action': 'bulk_update', 'status': 'failed',
            'history_output': [{'device': 'ebb', 'message': 'failed safely'}],
            'result': {'mcus': [{'name': 'ebb', 'status': 'failed', 'engine': 'profile'}]}})
        self.assertEqual(event['action'], 'update_all')
        self.assertEqual(event['devices'][0]['engine'], 'profile')
        self.assertEqual(event['messages'][0]['device'], 'ebb')
