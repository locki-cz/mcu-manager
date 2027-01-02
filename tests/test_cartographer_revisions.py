from pathlib import Path
import json

import pytest

from mcu_manager.cartographer import cartographer_hardware_info, cartographer_probe_version, inspect_cartographer_device
from mcu_manager.cartographer_hardware import REVISIONS, validate_revision, validate_revision_firmware
from mcu_manager.devices import apply_confirmed_device, confirm_device, load_devices


@pytest.mark.parametrize("revision,family,chip", [
    ("v2", "v3", "stm32f042x6"), ("v3", "v3", "stm32f042x6"),
    ("v4.0", "v4", "stm32g431xx"), ("v4.1", "v4", "stm32g431xx"), ("v4.2", "v4", "stm32g431xx"),
])
def test_revision_is_explicit_and_saved_to_live_identity(tmp_path, revision, family, chip):
    device = {"id": "cartographer", "transport": "can", "canbus_uuid": "123456abcdef",
              "can_interface": "can0", "detected_chip": chip}
    discovery = tmp_path / "discovery.json"
    mapping = tmp_path / "devices.yaml"
    discovery.write_text(json.dumps({"devices": [device]}))
    with pytest.raises(ValueError, match="exact Cartographer"):
        confirm_device(mapping, discovery, device["id"], "cartographer_can")
    assert not mapping.exists()
    confirm_device(mapping, discovery, device["id"], "cartographer_can", revision)
    saved = load_devices(mapping)["devices"][0]
    assert saved["cartographer_revision"] == revision
    apply_confirmed_device(device, saved)
    assert cartographer_probe_version(device) == family
    assert cartographer_hardware_info(device)["confirmed_revision"] == revision
    replacement = {**device, "canbus_uuid": "abcdef123456"}
    replacement.pop("confirmed_device", None)
    apply_confirmed_device(replacement, saved)
    assert not replacement["confirmed_by_user"]


def test_revision_must_match_known_processor_and_generation():
    for revision in (None, "v1", "v4", "v5", "V4.2"):
        with pytest.raises(ValueError):
            validate_revision(revision, {})
    with pytest.raises(ValueError, match="MCU"):
        validate_revision("v3", {"detected_chip": "stm32g431xx"})
    with pytest.raises(ValueError, match="generation"):
        validate_revision("v4.1", {"firmware_version": "CARTOGRAPHER v3 6.2.0"})


def test_v42_minimum_and_v2_protocol_limit_are_not_bypassed():
    for version in ("6.2.0", "5.0.0", "unknown"):
        with pytest.raises(ValueError, match="6.3.0"):
            validate_revision_firmware("v4.2", {}, version)
    validate_revision_firmware("v4.2", {}, "6.3.0")
    validate_revision_firmware("v4.1", {}, "6.2.0")
    with pytest.raises(ValueError, match="original"):
        validate_revision_firmware("v2", {"transport": "can"}, "6.2.0", "USB")


def test_dfu_requires_physical_revision_and_matching_family_before_any_write():
    from unittest.mock import patch
    from mcu_manager.cartographer import flash_cartographer_dfu
    args = dict(cartographer_firmware_path=None, firmware_version="6.2.0", target_protocol="USB", execute=True)
    with patch("mcu_manager.cartographer.subprocess.run") as run:
        with pytest.raises(ValueError, match="physical"):
            flash_cartographer_dfu(**args, probe_version="v4")
        with pytest.raises(ValueError, match="6.3.0"):
            flash_cartographer_dfu(**args, probe_version="v4", hardware_revision="v4.2")
        with pytest.raises(ValueError, match="family"):
            flash_cartographer_dfu(**args, probe_version="v3", hardware_revision="v4.1")
        run.assert_not_called()


def test_usb_to_can_deployer_rejects_unknown_and_v2_before_any_write():
    from unittest.mock import patch
    from mcu_manager.cartographer import switch_cartographer_usb_to_can
    args = dict(cartographer_firmware_path=None, device_serial="/dev/example", execute=True)
    with patch("mcu_manager.cartographer.subprocess.run") as run:
        with pytest.raises(ValueError, match="exact Cartographer"):
            switch_cartographer_usb_to_can(**args)
        with pytest.raises(ValueError, match="only"):
            switch_cartographer_usb_to_can(**args, hardware_revision="v2")
        run.assert_not_called()


def test_catalog_filters_v42_without_inventing_a_new_firmware_family(tmp_path):
    (tmp_path / "firmware_list.csv").write_text(
        "filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version\n"
        "old.bin,old.bin,Cartographer,CAN,Update,v4,6.2.0,1000000,No,1.6.0\n"
        "new.bin,new.bin,Cartographer,CAN,Update,v4,6.3.0,1000000,No,1.6.0\n")
    device = {"id": "cartographer", "transport": "can", "firmware_version": "CARTOGRAPHER v4 6.2.0",
              "confirmed_device": {"cartographer_revision": "v4.2"}}
    vendor = inspect_cartographer_device(device, cartographer_firmware_path=str(tmp_path))
    assert vendor["probe_version"] == "v4"
    assert [row["version"] for row in vendor["available_versions"]] == ["6.3.0"]
    assert set(REVISIONS) == {"v2", "v3", "v4.0", "v4.1", "v4.2", "c36"}


@pytest.mark.parametrize('revision,path', [
    ('v3', 'v2-v3/katapult-deployer/katapult-deployer-1m.bin'),
    ('v4.1', 'v4/katapult-deployer/katapult_deployer_v4_CAN_1M.bin'),
])
def test_usb_to_can_deployer_plan_selects_exact_revision(tmp_path, revision, path):
    from unittest.mock import patch
    from mcu_manager.cartographer import switch_cartographer_usb_to_can
    image = tmp_path / 'firmware' / path
    image.parent.mkdir(parents=True)
    image.write_bytes(b'deployer')
    with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'python', 'flashtool': 'tool'}):
        plan = switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path),
            device_serial='/dev/serial/by-id/usb-Cartographer_probe', hardware_revision=revision)
    assert plan['deployer'] == str(image)


def test_v3_katapult_status_rejects_v4_processor():
    from mcu_manager.cartographer_usb import verify_status
    report = 'Katapult Connected\nMCU type: stm32g431xx\nApplication Start: 0x8002000\nStatus Request Complete'
    with pytest.raises(ValueError, match='processor'):
        verify_status(report, 'stm32f042x6', 'Cartographer_8kib_offset.bin')


@pytest.mark.parametrize('revision,chip,other', [('v3', 'stm32f042x6', 'stm32g431xx'), ('v4.1', 'stm32g431xx', 'stm32f042x6')])
def test_usb_deployer_checks_chip_before_flash(tmp_path, revision, chip, other):
    import subprocess
    from unittest.mock import patch
    from mcu_manager.cartographer import switch_cartographer_usb_to_can
    path = 'v2-v3/katapult-deployer/katapult-deployer-1m.bin' if revision == 'v3' else 'v4/katapult-deployer/katapult_deployer_v4_CAN_1M.bin'
    image = tmp_path / 'firmware' / path
    image.parent.mkdir(parents=True)
    image.write_bytes(b'deployer')
    events = []
    confirmation = [False]
    def run_logged(command, log):
        events.append(command)
        if str(image) in command and confirmation[0]:
            with Path(log).open('a', encoding='utf-8') as stream:
                stream.write('Programming Complete\nVerification Complete\n')
    def call_with(reported, resume=False):
        from mcu_manager.cartographer import read_usb_to_can_state
        state = read_usb_to_can_state(tmp_path / 'build') if resume else None
        report = subprocess.CompletedProcess([], 0, f'Katapult Connected\nMCU type: {reported}\nApplication Start: 0x8002000\nStatus Request Complete', '')
        with patch('mcu_manager.cartographer.cartographer_flash_runner', return_value={'python': 'python', 'flashtool': 'tool'}), \
             patch('mcu_manager.cartographer_usb.require_status_support'), \
             patch('mcu_manager.cartographer_usb.usb_port', return_value=Path('/usb/1')), \
             patch('mcu_manager.flash_firmware.service_was_active', return_value=False), \
             patch('mcu_manager.cartographer.conversion_can_nodes', return_value=[]), \
             patch('mcu_manager.cartographer.wait_for_new_cartographer_katapult', return_value='/dev/serial/by-id/usb-katapult_probe'), \
             patch('mcu_manager.cartographer.subprocess.run', return_value=report), \
             patch('mcu_manager.cartographer.run_logged', side_effect=run_logged):
            return switch_cartographer_usb_to_can(cartographer_firmware_path=str(tmp_path),
                device_serial=None if resume else '/dev/serial/by-id/usb-Cartographer_probe', hardware_revision=revision,
                phase='resume_deployer' if resume else 'deploy_katapult', conversion_id=state['conversion_id'] if state else None,
                execute=True, build_root=tmp_path / 'build')
    assert call_with(other)['status'] == 'failed'
    assert not any(str(image) in command for command in events)
    events.clear()
    result = call_with(chip, resume=True)
    assert result['status'] == 'failed'
    assert 'did not confirm programming' in result['error']
    confirmation[0] = True
    events.clear()
    assert call_with(chip, resume=True)['status'] == 'awaiting_can_reconnect'
    assert any(str(image) in command for command in events)


@pytest.mark.parametrize('family', ['v3', 'v4'])
def test_can_firmware_selection_uses_confirmed_probe_family(tmp_path, family):
    from mcu_manager.cartographer import cartographer_can_firmware_plan
    (tmp_path / 'firmware').mkdir()
    lines = ['filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version']
    for probe in ('v3', 'v4'):
        name = f'{probe}_8kib_offset.bin'
        (tmp_path / 'firmware' / name).write_bytes(probe.encode())
        lines.append(f'{name},{name},Cartographer,CAN,Update,{probe},6.3.0,1000000,No,')
    (tmp_path / 'firmware_list.csv').write_text('\n'.join(lines))
    plan = cartographer_can_firmware_plan(tmp_path, {'python': 'py', 'flashtool': 'tool'},
        'can0', '6.3.0', 'full', 'abcdef123456', '1000000', family)
    assert Path(plan['firmware']).name == f'{family}_8kib_offset.bin'


def test_v3_deployer_is_offered_only_when_vendor_image_exists(tmp_path):
    image = tmp_path / 'firmware/v2-v3/katapult-deployer/katapult-deployer-1m.bin'
    image.parent.mkdir(parents=True)
    (tmp_path / 'firmware_list.csv').write_text('filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version\n')
    device = {'name': 'cartographer', 'transport': 'usb', 'serial': '/dev/serial/by-id/usb-Cartographer_probe',
              'cartographer_revision': 'v3'}
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr('mcu_manager.cartographer.query_cartographer_identity', lambda device: None)
        assert not inspect_cartographer_device(device, cartographer_firmware_path=str(tmp_path))['usb_to_can']['available']
        image.write_bytes(b'deployer')
        assert inspect_cartographer_device(device, cartographer_firmware_path=str(tmp_path))['usb_to_can']['available']
        device['cartographer_revision'] = 'v2'
        assert not inspect_cartographer_device(device, cartographer_firmware_path=str(tmp_path))['usb_to_can']['available']
