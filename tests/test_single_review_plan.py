import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from mcu_manager.confirmed_plans import ConfirmedPlans
from mcu_manager.moonraker_component import MCUManagerComponent, _write_request
from mcu_manager.worker import SETTINGS


def test_preview_never_queues_and_changed_plan_requires_a_new_review(tmp_path):
    component = MCUManagerComponent.__new__(MCUManagerComponent)
    for key in SETTINGS:
        setattr(component, key, str(tmp_path / key))
    component.repo_path = tmp_path
    component.active_task = None
    component.server = SimpleNamespace(error=RuntimeError)
    component.confirmed_plans = ConfirmedPlans()
    snapshot = {"instance": {"commit": "a" * 40}, "target": "ebb", "config": "original"}
    component._flash_plan_snapshot = lambda *args: snapshot
    body = {}
    request = SimpleNamespace(get_str=lambda key, default="": body.get(key, default))

    async def scenario():
        context = _write_request.set(request)
        try:
            with patch("mcu_manager.worker.worker_ready", return_value=True), \
                 patch("mcu_manager.moonraker_component.read_operation", return_value=None), \
                 patch("mcu_manager.moonraker_component.write_operation") as write:
                plan = await component._start_operation("legacy_update", "ebb", ["python", "-m", "cli"])
                assert plan["status"] == "confirmation_required"
                assert plan["source_commit"] == "a" * 40
                write.assert_not_called()
                body["confirmation_token"] = plan["confirmation_token"]
                snapshot["config"] = "changed"
                with pytest.raises(ValueError, match="expired or changed"):
                    await component._start_operation("legacy_update", "ebb", ["python", "-m", "cli"])
                write.assert_not_called()
                body.clear()
                fresh = await component._start_operation("legacy_update", "ebb", ["python", "-m", "cli"])
                body["confirmation_token"] = fresh["confirmation_token"]
                result = await component._start_operation("legacy_update", "ebb", ["python", "-m", "cli"])
                assert result["status"] == "queued"
                write.assert_called_once()
                with pytest.raises(ValueError, match="expired or changed"):
                    await component._start_operation("legacy_update", "ebb", ["python", "-m", "cli"])
                write.assert_called_once()
        finally:
            _write_request.reset(context)

    asyncio.run(scenario())


@pytest.mark.parametrize('action,command', [
    ('cartographer_flash', ['cartographer-flash', '--firmware-version', '6.3.0']),
    ('cartographer_dfu_flash', ['cartographer-dfu-flash', '--firmware-version', '6.3.0']),
    ('cartographer_usb_to_can', ['cartographer-usb-to-can', '--firmware-version', '6.3.0']),
    ('legacy_update', ['build-firmware', '--firmware-ref', 'v0.12.0']),
])
def test_confirmed_operation_records_target_for_history(tmp_path, action, command):
    from mcu_manager.history import operation_event
    component = MCUManagerComponent.__new__(MCUManagerComponent)
    for key in SETTINGS:
        setattr(component, key, str(tmp_path / key))
    component.repo_path = tmp_path
    component.active_task = None
    component.server = SimpleNamespace(error=RuntimeError)
    component.confirmed_plans = ConfirmedPlans()
    component._flash_plan_snapshot = lambda *args: {'target': 'verified'}
    body = {}
    request = SimpleNamespace(get_str=lambda key, default='': body.get(key, default))

    async def scenario():
        context = _write_request.set(request)
        try:
            with patch('mcu_manager.worker.worker_ready', return_value=True), patch(
                    'mcu_manager.moonraker_component.read_operation', return_value=None), patch(
                    'mcu_manager.moonraker_component.write_operation') as write:
                preview = await component._start_operation(action, 'cartographer', command)
                body['confirmation_token'] = preview['confirmation_token']
                await component._start_operation(action, 'cartographer', command)
                operation = dict(write.call_args.args[1], status='ok')
                expected = 'v0.12.0' if action == 'legacy_update' else '6.3.0'
                assert operation_event(operation)['target_ref'] == expected
        finally:
            _write_request.reset(context)
    asyncio.run(scenario())
