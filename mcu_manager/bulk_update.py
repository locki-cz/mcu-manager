"""Supervised sequential MCU updates: prefer Aldis, otherwise a confirmed profile."""
import asyncio
import json
import time
from urllib.request import Request, urlopen

from .devices import devices_by_id, load_devices
from .cfg_parser import KlipperConfigParser, mcu_name_from_section, option_value
from .history import snapshot_operation_output
from .operation_cache import write_operation
from .shared_lock import aldis_operation_lock, wait_for_lock


def aldis_request(component, method, arguments=None):
    request = Request(component.moonraker_url.rstrip('/') + '/server/extensions/request',
                      data=json.dumps({'agent': 'aldis', 'method': method, 'arguments': arguments}).encode(),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if not isinstance(payload.get('result'), dict):
        raise ValueError('Aldis returned an invalid response')
    return payload['result']


def normalize(name):
    return str(name).strip().lower().removeprefix('mcu ')


def aldis_row(status, device_id):
    return next((row for row in status.get('mcus', []) if isinstance(row, dict) and normalize(row.get('name')) == normalize(device_id)), {})


HOST_SERIAL = '/tmp/klipper_host_mcu'


def linux_target(component, device_id, row):
    transport = row.get('transport')
    if not isinstance(transport, dict) or transport.get('device') != HOST_SERIAL:
        return None
    sections = KlipperConfigParser(component.printer_cfg).parse().sections_by_prefix('mcu')
    matches = [s for s in sections if option_value(s, 'serial') == HOST_SERIAL]
    if (len(matches) != 1 or option_value(matches[0], 'canbus_uuid')
            or mcu_name_from_section(matches[0].name) != device_id
            or transport.get('type') != 'serial' or not row.get('running_version')):
        raise ValueError(f'{device_id}: Linux MCU identity or running version could not be verified')
    return {'id': device_id, 'identity': HOST_SERIAL, 'chip': 'linux',
            'version': row['running_version'], 'bridge': False}


def aldis_downgrade(row):
    return row.get('state') == 'current' and 'newer than' in str(row.get('message', ''))


async def bulk_snapshot(component, command):
    ids = json.loads(command[1])
    saved = devices_by_id(load_devices(component.repo_path / component.devices_path))
    try:
        status = await asyncio.to_thread(aldis_request, component, 'status')
        if status.get('api_version') != 1 or not isinstance(status.get('mcus'), list):
            status = {}
    except (OSError, ValueError):
        status = {}
    run = status.get('run') or {}
    if isinstance(run, dict) and run.get('state') == 'running':
        raise ValueError('An Aldis update is already running')
    if status.get('blocker'):
        raise ValueError('Aldis reports a safety blocker; inspect its status before a bulk update')
    snapshot = await asyncio.to_thread(component._flash_plan_snapshot, 'bulk_update', None, command)
    from .moonraker_component import query_running_host_version
    target_version = await asyncio.to_thread(query_running_host_version, component.moonraker_url)
    if not target_version:
        raise ValueError('Cannot identify the running host version')
    targets = []
    for device_id in ids:
        device = saved.get(device_id, {})
        row = aldis_row(status, device_id)
        checked = await asyncio.to_thread(linux_target, component, device_id, row)
        if checked is None:
            if device.get('confirmed_by_user') is not True:
                raise ValueError(f'{device_id}: hardware confirmation is required')
            checked = await component._validate_legacy_device(device_id, True)
        if checked['version'] == target_version:
            raise ValueError(f'{device_id}: firmware is already current; review a fresh device list')
        downgrade = aldis_downgrade(row)
        engine = 'aldis' if downgrade or (row.get('state') == 'update_available' and 'update' in row.get('actions', [])) else 'profile'
        if checked['identity'] == HOST_SERIAL and engine != 'aldis':
            raise ValueError(f'{device_id}: Linux MCU requires an eligible Aldis update')
        targets.append({**checked, 'engine': engine, 'aldis_name': row.get('name', '') if engine == 'aldis' else '',
                        'target_version': target_version, 'allow_downgrade': downgrade})
    snapshot['targets'] = sorted(targets, key=lambda row: (row['bridge'], row['id']))
    return snapshot


async def update_with_aldis(component, target, operation):
    before = await asyncio.to_thread(aldis_request, component, 'status')
    row = aldis_row(before, target['id'])
    if target.get('identity') == HOST_SERIAL:
        current = await asyncio.to_thread(linux_target, component, target['id'], row)
        if not current or current['version'] != target['version'] or row.get('name') != target['aldis_name']:
            raise ValueError('Linux MCU changed after confirmation')
    run = before.get('run') or {}
    downgrade = target.get('allow_downgrade') is True
    eligible = aldis_downgrade(row) if downgrade else row.get('state') == 'update_available' and 'update' in row.get('actions', [])
    if before.get('blocker') or run.get('state') == 'running' or not eligible:
        raise ValueError('Aldis eligibility changed after confirmation; no fallback retry was started')
    previous_id = run.get('run_id')
    arguments = {'mcus': [target['aldis_name']]}
    if downgrade:
        arguments['allow_downgrade'] = True
    await asyncio.to_thread(aldis_request, component, 'update', arguments)
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        status = await asyncio.to_thread(aldis_request, component, 'status')
        run = status.get('run') or {}
        if run.get('run_id') and run.get('run_id') != previous_id:
            operation['phase'] = f"{target['id']}: Aldis {run.get('state', 'updating')}"
            from .history import text
            operation['bulk_log'] = '\n'.join(text(item.get('message')) for item in run.get('messages', [])[-50:] if isinstance(item, dict))[-16000:]
            write_operation(component.cache_path, operation)
            if run.get('state') == 'finished':
                result = run.get('result') or {}
                rows = result.get('mcus', [])
                row = next((item for item in rows if normalize(item.get('name')) == normalize(target['id'])), {})
                if result.get('outcome') == 'failed' or row.get('outcome', row.get('status')) not in {'updated', 'downgraded', 'current', 'ok', 'success'}:
                    raise ValueError('Aldis did not report a successful update for this MCU; inspect its log')
                return {'status': 'ok', 'messages': run.get('messages', [])}
        await asyncio.sleep(2)
    raise ValueError('Aldis update timed out. Inspect the active Aldis run; it was not retried.')


async def run_bulk(component, operation, snapshot):
    from .moonraker_component import _operation_lock_owned, operation_result_status, operation_result_error
    rows, output = [], []
    targets = snapshot['targets']
    for index, target in enumerate(targets):
        operation['device_id'] = target['id']
        operation['phase'] = f"{target['id']}: checking ({index + 1}/{len(targets)})"
        write_operation(component.cache_path, operation)
        try:
            await component._ensure_not_printing()
            if target['engine'] == 'aldis':
                result = await update_with_aldis(component, target, operation)
                output.extend({'device': target['id'], 'message': item.get('message', '')} for item in result.get('messages', [])[-20:] if isinstance(item, dict))
            else:
                async with wait_for_lock(aldis_operation_lock):
                    token = _operation_lock_owned.set(True)
                    try:
                        current = await component._validate_legacy_device(target['id'], True)
                        if any(current.get(key) != target.get(key) for key in current):
                            raise ValueError('Device/profile changed after confirmation')
                        result = await component._run_legacy_update(operation, component._profile_update_command(target['id']), profile_update=True)
                    finally:
                        _operation_lock_owned.reset(token)
                output.extend({'device': target['id'], **message} for message in snapshot_operation_output(result,
                    build_root=component.repo_path / component.build_root, device_id=target['id']))
            status = operation_result_status(result)
            message = operation_result_error(result) or ''
        except Exception as exc:
            status, message = 'failed', str(exc)
        rows.append({'name': target['id'], 'status': status, 'message': message, 'engine': target['engine'],
                     'before_version': target['version'], 'target_version': target['target_version']})
        operation['result'] = {'status': status, 'mcus': rows}
        operation['device_id'] = None
        operation['history_output'] = output[-4:]
        from .history import text
        operation['bulk_log'] = '\n\n'.join(f"{item.get('device', '')}: {text(item.get('message'), 16000)}" for item in output[-4:])[-16000:]
        write_operation(component.cache_path, operation)
        if status != 'ok':
            rows.extend({'name': row['id'], 'status': 'skipped', 'message': 'Bulk update stopped after a failure', 'engine': row['engine']} for row in targets[index + 1:])
            return {'status': 'failed', 'error': f"{target['id']}: {message}", 'mcus': rows}
    return {'status': 'ok', 'mcus': rows}
