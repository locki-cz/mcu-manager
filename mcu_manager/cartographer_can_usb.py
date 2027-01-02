"""Two-stage Cartographer CAN-to-USB conversion using vendor deployers."""
from pathlib import Path
import json
import re
import secrets
import subprocess
import time

from .cartographer import (cartographer_flash_runner, load_firmware_catalog, matching_update_firmware,
                           select_vendor_firmware, version_options, run_logged, conversion_can_nodes, normalize_can_uuid)
from .cartographer_hardware import validate_revision_firmware
from .cartographer_usb import require_status_support, usb_port, verify_status, select_on_port
from .io_utils import atomic_write_json
from .path_safety import vendor_firmware_path


def state_path(root):
    return Path(root).expanduser() / 'cartographer' / 'can_to_usb' / 'state.json'


def read_state(root):
    try:
        state = json.loads(state_path(root).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) and state.get('status') == 'awaiting_usb' and state.get('conversion_id') else None


def switch_can_to_usb(*, cartographer_firmware_path, katapult_path, klipper_path, can_interface, firmware_version,
                      flavour, phase, device_serial, canbus_uuid, conversion_id, build_root, hardware_revision, execute):
    root = Path(cartographer_firmware_path or '~/cartographer_firmware').expanduser()
    state = read_state(build_root)
    if phase == 'flash_usb':
        if not state or state['conversion_id'] != conversion_id:
            raise ValueError('Missing or mismatched CAN to USB conversion.')
        if firmware_version != state['firmware_version'] or flavour != state['flavour']:
            raise ValueError('Firmware selection differs from the saved conversion.')
        hardware_revision = state['hardware_revision']
        firmware_version = state['firmware_version']
        flavour = state['flavour']
    spec = validate_revision_firmware(hardware_revision, {}, firmware_version)
    if spec['family'] != 'v4':
        raise ValueError('CAN to USB conversion currently supports Cartographer V4 only.')
    entries = matching_update_firmware(load_firmware_catalog(root / 'firmware_list.csv'), probe_version='v4', protocol='USB', can_speed='1000000')
    selected = select_vendor_firmware({'available_versions': version_options(entries)}, firmware_version, flavour)
    firmware = vendor_firmware_path(root, selected['path'])
    deployer = vendor_firmware_path(root, 'v4/katapult-deployer/katapult_deployer_v4_USB.bin')
    if not firmware.is_file() or not deployer.is_file():
        raise ValueError('Selected Cartographer firmware or USB deployer is missing.')
    runner = cartographer_flash_runner(katapult_path=katapult_path, klipper_path=klipper_path)
    result = {'action': 'cartographer_can_to_usb', 'phase': phase, 'status': 'planned', 'firmware': str(firmware)}
    if phase == 'deploy_usb':
        if state and (state.get('canbus_uuid') != canbus_uuid or state.get('hardware_revision') != hardware_revision
                      or state.get('firmware_version') != firmware_version or state.get('flavour') != flavour
                      or state.get('can_interface') != can_interface):
            raise ValueError('Another CAN to USB conversion is already waiting for reconnection.')
        if not re.fullmatch(r'[0-9a-f]{12}', str(canbus_uuid or '').lower()):
            raise ValueError('Select the confirmed CAN UUID.')
        command = [runner['python'], runner['flashtool'], '-i', can_interface, '-u', canbus_uuid, '-f', str(deployer)]
    elif phase == 'flash_usb':
        if not re.fullmatch(r'/dev/serial/by-id/usb-katapult_stm32g431xx_[A-Za-z0-9]+-if00', str(device_serial or ''), re.I):
            raise ValueError('Select the Cartographer V4 USB Katapult serial.')
        command = [runner['python'], runner['flashtool'], '-d', device_serial, '-f', str(firmware)]
    else:
        raise ValueError('Invalid conversion phase.')
    if not execute:
        return result
    require_status_support(runner['python'], runner['flashtool'])
    path = state_path(build_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    log = path.parent / (phase + '.log')
    log.write_text('', encoding='utf-8')
    if phase == 'flash_usb':
        port = usb_port(device_serial)
        report = subprocess.run([*command, '-s'], check=True, capture_output=True, text=True, timeout=30)
        verify_status(report.stdout + '\n' + report.stderr, 'stm32g431xx', str(firmware))
        if usb_port(device_serial) != port:
            raise ValueError('USB device changed after verification.')
        run_logged(command, log)
        output = log.read_text(encoding='utf-8')
        if 'Verification Complete' not in output or 'Programming Complete' not in output:
            raise RuntimeError('Katapult did not confirm programming and verification.')
        serial = wait_for_usb_firmware(port)
        if serial:
            result['serial'] = serial
            result['config_guidance'] = f'serial: {serial}\nRemove canbus_uuid from the Cartographer section in printer.cfg.'
        else:
            result['config_guidance'] = 'USB firmware was flashed, but the serial device was not detected. Rescan and identify the probe before editing printer.cfg. Remove canbus_uuid when switching to USB.'
        path.unlink()
        result['status'] = 'ok'
    else:
        # Persist before writing so a power interruption does not lose the recovery path.
        pending = state or {'status': 'awaiting_usb', 'conversion_id': secrets.token_hex(24), 'hardware_revision': hardware_revision,
                   'firmware_version': firmware_version, 'flavour': flavour, 'canbus_uuid': canbus_uuid,
                   'can_interface': can_interface, 'created_at': time.time()}
        atomic_write_json(path, pending)
        from .flash_firmware import service_was_active
        was_active = service_was_active()
        try:
            if was_active:
                run_logged(['sudo', '-n', 'systemctl', 'stop', 'klipper'], log)
            nodes = conversion_can_nodes(runner, can_interface)
            if not any(normalize_can_uuid(str(node.get('uuid', ''))) == normalize_can_uuid(canbus_uuid)
                       and node.get('interface') == can_interface for node in nodes):
                raise ValueError('Selected CAN UUID is unavailable after stopping Klipper; flash was not started.')
            run_logged(command, log)
            output = log.read_text(encoding='utf-8')
            if 'Verification Complete' not in output or 'Programming Complete' not in output:
                raise RuntimeError('Katapult did not confirm deployer programming and verification.')
            time.sleep(5)
            result['status'] = 'awaiting_usb'
        finally:
            if was_active:
                run_logged(['sudo', '-n', 'systemctl', 'start', 'klipper'], log)
    return result


def wait_for_usb_firmware(port, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        paths = [p for p in Path('/dev/serial/by-id').glob('*')
                 if any(word in p.name.lower() for word in ('cartographer', 'scanner', 'klipper_stm32g431xx'))
                 and 'katapult' not in p.name.lower()]
        match = select_on_port(paths, port)
        if match:
            return match
        time.sleep(1)
    return None
