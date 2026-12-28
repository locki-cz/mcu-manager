import json
from unittest.mock import patch

import pytest

from mcu_manager.cartographer import flash_cartographer_dfu


@pytest.mark.parametrize('protocol', ['USB', 'CAN'])
def test_dfu_uses_combined_firmware_and_selected_port(tmp_path, protocol):
    root = tmp_path / 'vendor'
    root.mkdir()
    relative = f'v4/combined-firmware/6.3.0/Katapult_plus_CartographerV4_6.3.0_{protocol}.bin'
    binary = root / 'firmware' / relative
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b'combined')
    (root / 'firmware_list.csv').write_text(
        'filepath,filename,firmware_type,protocol,process,probe_version,firmware_version,can_speed,is_lite,min_plugin_version\n'
        f'{relative},{binary.name},Cartographer + Katapult,{protocol},DFU,v4,6.3.0,{"1000000" if protocol == "CAN" else ""},No,\n')
    with patch('mcu_manager.dfu_flash.require_idle_printer'), patch('mcu_manager.dfu_target.select_dfu_port', return_value='1-2.3') as port, patch('mcu_manager.cartographer.run_logged') as run, patch('mcu_manager.path_safety.device_directory', return_value=tmp_path / 'builds'):
        result = flash_cartographer_dfu(cartographer_firmware_path=str(root), firmware_version='6.3.0', target_protocol=protocol, probe_version='v4', hardware_revision='v4.1', dfu_device_id='dfu_001_003_0483_df11', execute=True)
    assert result['status'] == 'ok'
    port.assert_called_once_with('dfu_001_003_0483_df11', '0483:df11')
    command = run.call_args.args[0]
    assert command[command.index('-D') + 1] == str(binary)
    assert command[command.index('-p') + 1] == '1-2.3'
