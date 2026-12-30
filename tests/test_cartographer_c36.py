from pathlib import Path
import pytest
from mcu_manager.cartographer import inspect_cartographer_device, flash_cartographer_dfu
from mcu_manager.cartographer_hardware import validate_revision


def test_c36_uses_only_c36_vendor_firmware(tmp_path: Path):
    root = tmp_path
    (root / 'firmware_list.csv').write_text(
        'filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version\n'
        'c36/image.bin,image.bin,Cartographer,USB,Update,c36,6.5.0,,No,\n'
        'v4/wrong.bin,wrong.bin,Cartographer,USB,Update,v4,7.0.0,,No,\n'
        'c36/combined.bin,combined.bin,Cartographer + Katapult,USB,DFU,c36,6.5.0,,No,\n')
    image = root / 'firmware/c36/combined.bin'
    image.parent.mkdir(parents=True)
    image.write_bytes(b'fixture')
    device = {'id': 'cartographer', 'transport': 'usb', 'serial': '/dev/serial/by-id/usb-CartographerC36_stm32g431xx_test',
              'firmware_version': 'Cartographer C36 6.4.0', 'confirmed_device': {'cartographer_revision': 'c36'}}
    result = inspect_cartographer_device(device, cartographer_firmware_path=str(root))
    assert result['probe_version'] == 'c36'
    assert result['selected']['firmware']['path'] == 'c36/image.bin'
    assert not result['usb_to_can']['available']
    plan = flash_cartographer_dfu(cartographer_firmware_path=str(root), firmware_version='6.5.0', target_protocol='USB', probe_version='c36', hardware_revision='c36')
    assert plan['firmware']['path'] == str(image)
    with pytest.raises(ValueError):
        validate_revision('v4.1', device)
