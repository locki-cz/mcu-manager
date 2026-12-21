import asyncio
import sys
from contextlib import nullcontext
import pytest
from mcu_manager.worker import BACKEND_REVISION
from mcu_manager.confirmed_plans import ConfirmedPlans
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from mcu_manager.io_utils import atomic_write_json
from mcu_manager.operation_cache import new_operation, read_operation
from mcu_manager.worker import SETTINGS, execute_job, heartbeat_path, worker_ready, worker_alive
from mcu_manager.moonraker_component import MCUManagerComponent
from mcu_manager.moonraker_component import _operation_lock_owned
from mcu_manager.shared_lock import OperationLockError


def test_invalid_worker_job_is_failed_without_execution(tmp_path):
    journal = tmp_path / 'operation.json'
    operation = new_operation('flash', 'mcu')
    asyncio.run(execute_job(operation, journal))
    assert read_operation(journal)['status'] == 'failed'


def test_worker_heartbeat_rejects_reused_pid_and_stale_status(tmp_path):
    journal = tmp_path / 'operation.json'
    record = {'protocol': 2, 'pid': 123, 'updated': 100, 'start_ticks': 'first'}
    with patch('mcu_manager.worker.os.kill'), patch('mcu_manager.worker.time.time', return_value=101), \
         patch('mcu_manager.worker.process_start', return_value='first'):
        for revision in (None, 'old', BACKEND_REVISION):
            atomic_write_json(heartbeat_path(journal), dict(record, revision=revision))
            assert worker_ready(journal) == (revision == BACKEND_REVISION)
    with patch('mcu_manager.worker.os.kill'), patch('mcu_manager.worker.process_start', return_value='second'):
        assert not worker_alive(journal)
    with patch('mcu_manager.worker.time.time', return_value=120):
        assert not worker_ready(journal)


@pytest.mark.parametrize('action', ['switch_firmware_ref', 'flash', 'legacy_update', 'bulk_update', 'dfu_flash',
                                    'cartographer_flash', 'cartographer_dfu_flash', 'cartographer_usb_to_can'])
def test_interrupted_write_blocks_new_jobs(tmp_path, action):
    api = MCUManagerComponent.__new__(MCUManagerComponent)
    api.cache_path = tmp_path / 'operation.json'
    api.server = SimpleNamespace(error=RuntimeError)
    interrupted = dict(new_operation(action, 'mcu'), status='interrupted')
    atomic_write_json(api.cache_path, interrupted)
    with patch('mcu_manager.worker.worker_ready', return_value=True), pytest.raises(RuntimeError, match='interrupted'):
        asyncio.run(api._start_operation('build', None, ['fake']))
    assert read_operation(api.cache_path) == interrupted


@pytest.mark.parametrize('content', [b'{', b'[]', b'{}', b'\xff'])
def test_corrupt_journal_never_allows_submission(tmp_path, content):
    api = MCUManagerComponent.__new__(MCUManagerComponent)
    api.cache_path = tmp_path / 'operation.json'
    api.cache_path.write_bytes(content)
    api.server = SimpleNamespace(error=RuntimeError)
    with patch('mcu_manager.worker.worker_ready', return_value=True), pytest.raises(RuntimeError, match='journal'):
        asyncio.run(api._start_operation('build', None, ['fake']))
    assert api.cache_path.read_bytes() == content


def test_worker_rechecks_plan_before_writing(tmp_path):
    async def scenario():
        api = MCUManagerComponent.__new__(MCUManagerComponent)
        api.cache_path = tmp_path / 'operation.json'
        api.operation_lock = asyncio.Lock()
        api.confirmed_plans = ConfirmedPlans()
        job = new_operation('flash', 'mcu')
        job['confirmed_plan'] = api.confirmed_plans.fingerprint({'image': 'original'})
        api._run_json = AsyncMock()
        with patch.object(api, '_flash_plan_snapshot', return_value={'image': 'changed'}), \
             patch('mcu_manager.moonraker_component.aldis_operation_lock', return_value=nullcontext()), \
             patch('mcu_manager.flash_firmware.service_was_active') as service:
            await api._run_cached_operation(job, ['fake'])
            service.assert_not_called()
        api._run_json.assert_not_called()
        saved = read_operation(api.cache_path)
        assert saved['status'] == 'failed'
        assert 'Confirmed flash inputs changed' in saved['error']
    asyncio.run(scenario())


def test_only_lock_acquisition_is_retried():
    from mcu_manager.shared_lock import wait_for_lock
    calls = []

    def acquire():
        calls.append(True)
        if len(calls) == 1:
            raise OperationLockError('busy') from BlockingIOError()
        return nullcontext()

    async def scenario():
        with pytest.raises(OperationLockError, match='body'):
            async with wait_for_lock(acquire):
                raise OperationLockError('body') from BlockingIOError()
        assert len(calls) == 2
    asyncio.run(scenario())


@pytest.mark.parametrize('action', ['build', 'flash', 'unknown'])
def test_worker_rejects_mismatched_or_unconfirmed_flash(tmp_path, action):
    journal = tmp_path / 'operation.json'
    job = new_operation(action, 'ebb')
    job['worker_settings'] = {key: str(journal) for key in SETTINGS}
    job['worker_command'] = [sys.executable, '-m', 'mcu_manager.cli', 'flash-firmware']
    with patch.object(MCUManagerComponent, '_run_cached_operation') as run:
        asyncio.run(execute_job(job, journal))
        run.assert_not_called()
    assert read_operation(journal)['status'] == 'failed'


def test_moonraker_close_does_not_cancel_worker_job(tmp_path):
    journal = tmp_path / 'operation.json'
    operation = new_operation('build', 'mcu')
    operation['worker_settings'] = {key: str(tmp_path / key) for key in SETTINGS}
    operation['worker_settings']['cache_path'] = str(journal)
    operation['worker_command'] = [sys.executable, '-m', 'mcu_manager.cli', 'build-firmware']
    async def scenario():
        entered, finish = asyncio.Event(), asyncio.Event()
        async def running(self, operation, command):
            entered.set()
            await finish.wait()
            assert command == operation['worker_command']
        api = MCUManagerComponent.__new__(MCUManagerComponent)
        api.active_task = None
        with patch.object(MCUManagerComponent, '_run_cached_operation', running):
            job = asyncio.create_task(execute_job(operation, journal))
            await asyncio.wait_for(entered.wait(), 3)
            await api.close()
            assert not job.cancelled() and not job.done()
            finish.set()
            await job
    asyncio.run(scenario())


def test_recovery_acknowledgement_cancels_instead_of_replaying(tmp_path):
    journal = tmp_path / 'operation.json'
    operation = new_operation('flash', 'mcu')
    operation['status'] = 'interrupted'
    operation['error'] = 'Lost worker'
    operation['completed_at'] = '2026-01-01T10:00:00Z'
    operation['worker_command'] = ['must-not-execute']
    atomic_write_json(journal, operation)
    component = MCUManagerComponent.__new__(MCUManagerComponent)
    component.cache_path = journal
    component.server = SimpleNamespace(error=RuntimeError)
    request = SimpleNamespace(get_str=lambda key: operation['job_id'], get_boolean=lambda key, default: True)
    assert asyncio.run(component._handle_acknowledge_recovery(request))['status'] == 'cancelled'
    saved = read_operation(journal)
    assert saved['status'] == 'cancelled'
    assert saved['recovery_acknowledged'] is True
    from mcu_manager.history import collect_history
    event, = collect_history(journal)['events']
    assert event['status'] == 'interrupted'
    assert event['completed_at'] == '2026-01-01T10:00:00Z'
    assert event['error'] == 'Lost worker'
    assert event['recovery_acknowledged_at']


def test_operation_view_hides_executor_payload(tmp_path):
    api = MCUManagerComponent.__new__(MCUManagerComponent)
    api.cache_path = tmp_path / 'operation.json'
    job = dict(new_operation('bulk_update'), status='ok', worker_command=['fake'],
               worker_settings={'private': 'path'}, confirmed_plan='fingerprint')
    atomic_write_json(api.cache_path, job)
    public = asyncio.run(api._handle_operation(None))['job']
    assert public['job_id'] == job['job_id']
    assert not {'worker_command', 'worker_settings', 'confirmed_plan'}.intersection(public)
    assert read_operation(api.cache_path) == job


def test_parallel_status_requests_do_not_compete_for_flock():
    async def scenario():
        api = MCUManagerComponent.__new__(MCUManagerComponent)
        active = 0

        async def scan(command):
            nonlocal active
            active += 1
            await asyncio.sleep(0)
            assert active == 1
            active -= 1
            return {}

        api._run_json_unlocked = scan
        with patch('mcu_manager.moonraker_component.aldis_operation_lock', side_effect=nullcontext):
            await asyncio.gather(api._run_json(['status']), api._run_json(['discover']))
    asyncio.run(scenario())


def test_busy_flash_serves_cached_inventory_without_starting_discovery(tmp_path):
    cache = tmp_path / 'cache/last-status.json'
    atomic_write_json(cache, {'devices': [{'id': 'mcu'}], 'discovery': {}})
    component = MCUManagerComponent.__new__(MCUManagerComponent)
    component.repo_path = tmp_path
    component.server = SimpleNamespace(error=RuntimeError)
    component._status_command = lambda: ['python', '-m', 'cli', 'status']
    component._run_json_unlocked = AsyncMock()
    request = SimpleNamespace(get_str=lambda key, default: default)
    with patch('mcu_manager.moonraker_component.aldis_operation_lock', side_effect=OperationLockError('busy')):
        result = asyncio.run(component._handle_status(request))
    assert result['devices'] == [{'id': 'mcu'}]
    assert result['discovery']['scan_deferred'] is True
    component._run_json_unlocked.assert_not_called()


def test_worker_owned_lock_is_not_acquired_again_for_legacy_discovery():
    component = MCUManagerComponent.__new__(MCUManagerComponent)
    component._run_json_unlocked = AsyncMock(return_value={'devices': []})
    token = _operation_lock_owned.set(True)
    try:
        with patch('mcu_manager.moonraker_component.aldis_operation_lock') as lock:
            assert asyncio.run(component._run_json(['python', '-m', 'cli', 'discover'])) == {'devices': []}
        lock.assert_not_called()
    finally:
        _operation_lock_owned.reset(token)
