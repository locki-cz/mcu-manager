"""Supervised sequential MCU updates: prefer Aldis, otherwise a confirmed profile."""
import asyncio
import json
import time
from urllib.request import Request, urlopen

from .devices import devices_by_id, load_devices
from .aldis_log import read_aldis_log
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


async def check_aldis_target(component, target, before):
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


def aldis_steps(run, names):
    """Show stable stages for each MCU, advancing only on reported events."""
    phases = [('build', 'Build firmware'), ('enter-bootloader', 'Enter bootloader'),
              ('flash', 'Flash firmware'), ('verify', 'Wait for MCU restart')]
    steps = [{'id': 'stop-klipper', 'label': 'Stop Klipper', 'status': 'pending'}]
    for name in names:
        steps.extend({'id': f'{name}:{phase}', 'label': f'{name}: {label}', 'status': 'pending'}
                     for phase, label in phases)
    steps.extend([{'id': 'start-klipper', 'label': 'Start Klipper', 'status': 'pending'},
                  {'id': 'reconnect', 'label': 'Verify MCU reconnect', 'status': 'pending'}])
    positions = {step['id']: index for index, step in enumerate(steps)}
    current = None
    observed = set()
    for item in run.get('messages', []):
        if not isinstance(item, dict):
            continue
        phase = item.get('phase')
        name = next((name for name in names if normalize(name) == normalize(item.get('mcu') or '')), None)
        key = f'{name}:{phase}' if name and phase in dict(phases) else phase
        if key in positions:
            current = positions[key]
            observed.add(current)
    if current is None:
        return steps
    failed = (run.get('result') or {}).get('outcome') == 'failed'
    finished = run.get('state') == 'finished'
    for index, step in enumerate(steps):
        if index < current:
            step['status'] = 'done' if index in observed else 'skipped'
        elif index == current:
            step['status'] = 'failed' if failed else 'done' if finished else 'running'
        elif finished and not failed:
            step['status'] = 'skipped'
    return steps


async def update_with_aldis(component, target, operation, others=()):
    targets = [target, *others]
    before = await asyncio.to_thread(aldis_request, component, 'status')
    for item in targets:
        await check_aldis_target(component, item, before)
    downgrade = target.get('allow_downgrade') is True
    previous_id = (before.get('run') or {}).get('run_id')
    arguments = {'mcus': [item['aldis_name'] for item in targets]}
    if downgrade:
        arguments['allow_downgrade'] = True
    await asyncio.to_thread(aldis_request, component, 'update', arguments)
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        status = await asyncio.to_thread(aldis_request, component, 'status')
        run = status.get('run') or {}
        if run.get('run_id') and run.get('run_id') != previous_id:
            operation['phase'] = f"{', '.join(arguments['mcus'])}: Aldis {run.get('state', 'updating')}"
            from .history import text
            summary = '\n'.join(text(item.get('message')) for item in run.get('messages', [])[-50:] if isinstance(item, dict))
            operation['bulk_steps'] = aldis_steps(run, arguments['mcus'])
            operation['bulk_log'] = summary
            write_operation(component.cache_path, operation)
            detail = await asyncio.to_thread(read_aldis_log, getattr(component, 'moonraker_url', ''), run['run_id'])
            operation['bulk_log'] = '\n\n'.join(part for part in (summary, detail) if part)
            write_operation(component.cache_path, operation)
            if run.get('state') == 'finished':
                from .history import aldis_event_id
                if isinstance(run['run_id'], str):
                    operation.setdefault('aldis_event_ids', []).append(aldis_event_id(run['run_id']))
                result = run.get('result') or {}
                failed = []
                for item in targets:
                    row = aldis_row(result, item['id'])
                    ok = row.get('outcome', row.get('status')) in {'updated', 'downgraded', 'current', 'ok', 'success'}
                    if not ok:
                        failed.append(item['id'])
                    for entry in operation.get('result', {}).get('mcus', []):
                        if entry['name'] == item['id']:
                            entry.update(status='ok' if ok else 'failed', message=str(row.get('message') or ''))
                if failed:
                    operation['device_id'] = failed[0]
                if result.get('outcome') == 'failed' or failed:
                    raise ValueError('Aldis did not report a successful update for this MCU; inspect its log')
                return {'status': 'ok', 'messages': run.get('messages', [])}
        await asyncio.sleep(2)
    raise ValueError('Aldis update timed out. Inspect the active Aldis run; it was not retried.')


def progress(component, operation, phase):
    operation['phase'] = phase
    operation['bulk_log'] = (operation.get('bulk_log', '') + '\n' + phase).strip()[-1_100_000:]
    write_operation(component.cache_path, operation)


async def klipper_service(action):
    import subprocess
    from .flash_firmware import service_was_active
    await asyncio.to_thread(subprocess.run, ['sudo', '-n', 'systemctl', action, 'klipper'],
                            check=True, timeout=60, capture_output=True)
    if await asyncio.to_thread(service_was_active) != (action == 'start'):
        raise RuntimeError(f'Klipper did not {action}')


async def profile_batch(component, operation, group, rows):
    from .flash_firmware import service_was_active
    from .moonraker_component import operation_result_status, operation_result_error

    def select(index, phase):
        operation['device_id'] = group[index]['id']
        operation['bulk_prefix'] = f"{index + 1}/{len(rows)} · {group[index]['id']}: "
        progress(component, operation, operation['bulk_prefix'] + phase)

    async def validate(target):
        current = await component._validate_legacy_device(target['id'], True)
        if any(value != target.get(key) for key, value in current.items()):
            raise ValueError('Device/profile changed after confirmation')

    commands = {}
    for index, target in group.items():
        select(index, 'Preparing firmware')
        await validate(target)
        command = await component._prepare_legacy_update(
            operation, component._profile_update_command(target['id']), profile_update=True)
        if isinstance(command, dict):
            raise ValueError(operation_result_error(command) or 'Firmware build failed')
        commands[index] = command
        rows[index]['status'] = 'built'

    # Complete all live checks before the single offline window.
    for index, target in group.items():
        select(index, 'Checking hardware before shutdown')
        await validate(target)
    if not await asyncio.to_thread(service_was_active):
        raise ValueError('Klipper is not active')
    await component._ensure_not_printing()
    operation['prior_klipper_state'] = 'active'
    progress(component, operation, 'Stopping Klipper')
    try:
        await klipper_service('stop')
        for index, command in commands.items():
            select(index, 'Flashing and verifying firmware')
            if await asyncio.to_thread(service_was_active):
                raise ValueError('Klipper restarted unexpectedly; stopping batch')
            result = await component._run_json(command)
            output = snapshot_operation_output(result, build_root=component.repo_path / component.build_root,
                                               device_id=group[index]['id'])
            operation['history_output'] = (operation.get('history_output', []) +
                [dict(item, device=group[index]['id']) for item in output])[-4:]
            if operation_result_status(result) != 'ok':
                raise ValueError(operation_result_error(result) or 'Firmware flash failed')
            rows[index]['status'] = 'flashed'
            select(index, 'Transfer complete · device detected')
    finally:
        try:
            progress(component, operation, 'Starting Klipper')
        finally:
            await klipper_service('start')
    progress(component, operation, 'Waiting for Moonraker to reconnect')
    await component._ensure_not_printing(reconnect_timeout=60)
    for index, target in group.items():
        select(index, 'Checking running firmware')
        current = await component._validate_legacy_device(target['id'], True)
        if current['identity'] != target['identity'] or current['version'] != target['target_version']:
            raise ValueError(f"Expected {target['target_version']}, reported {current['version']}")
        rows[index]['status'] = 'ok'
        select(index, 'Verified ' + current['version'])


async def run_bulk(component, operation, snapshot):
    from itertools import groupby
    from .moonraker_component import _operation_lock_owned
    targets = snapshot['targets']
    rows = [{'name': t['id'], 'engine': t['engine'], 'status': 'pending', 'message': '',
             'before_version': t['version'], 'target_version': t['target_version']} for t in targets]
    operation['result'] = {'status': 'running', 'mcus': rows}
    try:
        # Never move a bridge ahead of a dependent device or mix downgrade permissions.
        for (engine, _), items in groupby(enumerate(targets), lambda pair: (
                pair[1]['engine'], pair[1].get('allow_downgrade') if pair[1]['engine'] == 'aldis' else None)):
            group = dict(items)
            first = next(iter(group))
            operation['device_id'] = group[first]['id']
            progress(component, operation, f"{first + 1}/{len(rows)} · Checking printer state")
            await component._ensure_not_printing(reconnect_timeout=60 if first else 0)
            if engine == 'aldis':
                names = ', '.join(t['id'] for t in group.values())
                progress(component, operation, 'Aldis · ' + names)
                result = await update_with_aldis(component, group[first], operation, list(group.values())[1:])
                operation['history_output'] = [dict(item, device=names) for item in result['messages'][-20:] if isinstance(item, dict)]
                for index in group:
                    rows[index]['status'] = 'ok'
            else:
                async with wait_for_lock(aldis_operation_lock):
                    token = _operation_lock_owned.set(True)
                    try:
                        await profile_batch(component, operation, group, rows)
                    finally:
                        _operation_lock_owned.reset(token)
        progress(component, operation, 'All firmware updates complete')
        return {'status': 'ok', 'mcus': rows}
    except Exception as exc:
        failed = operation.get('device_id')
        for row in rows:
            if row['name'] == failed and row['status'] != 'ok':
                row.update(status='failed', message=str(exc))
            elif row['status'] in ('pending', 'built'):
                row.update(status='skipped', message='Bulk update stopped after a failure')
        return {'status': 'failed', 'error': f'{failed}: {exc}', 'mcus': rows}
    finally:
        operation['device_id'] = None
        operation.pop('bulk_prefix', None)
