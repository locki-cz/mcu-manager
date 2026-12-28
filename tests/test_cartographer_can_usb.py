from pathlib import Path
from unittest.mock import patch
import subprocess
import pytest
from mcu_manager.cartographer_can_usb import switch_can_to_usb, read_state


def test_can_to_usb_resume_and_selected_usb_verification(tmp_path):
    root = tmp_path / 'vendor'
    image = root / 'firmware/v4/firmware/6.3.0/CartographerV4_6.3.0_USB_full_8kib_offset.bin'
    deployer = root / 'firmware/v4/katapult-deployer/katapult_deployer_v4_USB.bin'
    image.parent.mkdir(parents=True)
    deployer.parent.mkdir(parents=True)
    image.write_bytes(b'image')
    deployer.write_bytes(b'deployer')
    (root / 'firmware_list.csv').write_text('filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version\nv4/firmware/6.3.0/CartographerV4_6.3.0_USB_full_8kib_offset.bin,image,Cartographer,USB,Update,v4,6.3.0,,No,\n')
    args = dict(cartographer_firmware_path=str(root), katapult_path=None, klipper_path=None, can_interface='can0', firmware_version='6.3.0', flavour='full', phase='deploy_usb', device_serial=None, canbus_uuid='9e92fba0f79d', conversion_id=None, build_root=tmp_path / 'build', hardware_revision='v4.1', execute=True)
    report = subprocess.CompletedProcess([], 0, 'Katapult Connected\nMCU type: stm32g431xx\nApplication Start: 0x8002000\nStatus Request Complete', '')
    writes = []
    def run(command, log):
        writes.append(command)
        Path(log).write_text('Verification Complete\nProgramming Complete')
    with patch('mcu_manager.cartographer_can_usb.require_status_support'), patch('mcu_manager.cartographer_can_usb.run_logged', side_effect=run), patch('mcu_manager.cartographer_can_usb.time.sleep'), patch('mcu_manager.cartographer_can_usb.usb_port', return_value=Path('/usb/1')), patch('mcu_manager.cartographer_can_usb.subprocess.run', return_value=report):
        assert switch_can_to_usb(**args)['status'] == 'awaiting_usb'
        state = read_state(args['build_root'])
        assert str(deployer) in writes[0]
        args.update(phase='flash_usb', conversion_id=state['conversion_id'], device_serial='/dev/serial/by-id/usb-katapult_stm32g431xx_1234-if00')
        with pytest.raises(ValueError):
            switch_can_to_usb(**{**args, 'conversion_id': 'wrong'})
        with patch('mcu_manager.cartographer_can_usb.subprocess.run', return_value=subprocess.CompletedProcess([], 0, 'MCU type: stm32h723xx', '')):
            with pytest.raises(ValueError):
                switch_can_to_usb(**args)
        assert read_state(args['build_root']) is not None
        assert len(writes) == 1
        assert switch_can_to_usb(**args)['status'] == 'ok'
        assert str(image) in writes[1]
        assert read_state(args['build_root']) is None
