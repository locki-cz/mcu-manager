import json
from pathlib import Path
import tempfile
import unittest

from mcu_manager.history import collect_history, operation_event, record_aldis, record_operation, snapshot_operation_output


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

    def test_cartographer_old_operation_uses_recorded_result_version(self):
        for action, result in [('cartographer_flash', {'vendor_firmware': {'version': '6.3.0'}}),
                               ('cartographer_dfu_flash', {'target': {'firmware_version': '6.3.0'}})]:
            with self.subTest(action=action):
                operation = {'job_id': 'a' * 32, 'action': action, 'status': 'ok', 'result': result}
                self.assertEqual(operation_event(operation)['target_ref'], '6.3.0')
                operation['history_context'] = {'target_ref': '6.4.0'}
                self.assertEqual(operation_event(operation)['target_ref'], '6.4.0')

    def test_existing_history_recovers_target_from_matching_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / 'operation.json'
            operation = {'job_id': 'a' * 32, 'action': 'cartographer_flash', 'status': 'ok'}
            record_operation(journal, operation)
            operation['result'] = {'vendor_firmware': {'version': '6.3.0'}}
            journal.write_text(json.dumps(operation))
            self.assertEqual(collect_history(journal)['events'][0]['target_ref'], '6.3.0')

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

    def test_aldis_history_retains_detailed_output(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / 'operation.json'
            status = {'run': {'run_id': '123', 'state': 'finished', 'messages': [{'message': 'compiled'}],
                              'result': {'outcome': 'success', 'mcus': []}}}
            record_aldis(journal, status, 'CC main.o\nLinking firmware')
            record_aldis(journal, status)
            messages = collect_history(journal)['events'][0]['messages']
            self.assertTrue(any('CC main.o' in item['message'] for item in messages))

    def test_bulk_history_merges_only_related_aldis_runs(self):
        names = ['ebb', 'rpi', 'mcu']
        for mode, count in [('linked', 1), ('legacy', 1), ('different', 2), ('outside', 2), ('ambiguous', 3)]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                journal = Path(directory) / 'operation.json'
                run = {'run_id': '1704067201000', 'state': 'finished',
                       'messages': [{'mcu': name, 'message': 'updating from v2 to v1'} for name in names],
                       'result': {'outcome': 'success', 'mcus': [{'name': name, 'outcome': 'updated'} for name in names]}}
                record_aldis(journal, {'run': run})
                event = collect_history(journal)['events'][0]
                job = {'job_id': 'a' * 32, 'action': 'bulk_update', 'status': 'ok',
                       'started_at': '2024-01-01T00:00:00+00:00', 'completed_at': '2024-01-01T00:01:00+00:00',
                       'result': {'mcus': [dict(name=name, engine='aldis', status='ok', before_version='v2',
                                                target_version='v1') for name in reversed(names)]}}
                if mode == 'linked':
                    job['aldis_event_ids'] = [event['id']]
                    job['result']['mcus'][0]['before_version'] = ''
                if mode == 'different':
                    job['result']['mcus'][0]['target_version'] = 'v3'
                if mode == 'outside':
                    job['started_at'] = '2024-01-01T00:00:10+00:00'
                if mode == 'ambiguous':
                    record_aldis(journal, {'run': dict(run, run_id='1704067202000')})
                record_operation(journal, job)
                events = collect_history(journal)['events']
                self.assertEqual(len(events), count)
                if count == 1:
                    self.assertEqual(events[0]['id'], job['job_id'])
                    self.assertEqual(len(events[0]['messages']), 3)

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


def test_cartographer_conversion_direction_in_history():
    from mcu_manager.history import operation_event
    operation = {'job_id': 'a' * 32, 'action': 'cartographer_usb_to_can', 'status': 'failed',
                 'history_context': {'conversion_direction': 'can_to_usb'}}
    assert operation_event(operation)['action'] == 'cartographer_can_to_usb'
    operation['history_context'] = {}
    assert operation_event(operation)['action'] == 'cartographer_usb_to_can'
