import io
from unittest.mock import patch

from mcu_manager.aldis_log import MAX_LOG_BYTES, read_aldis_log


def test_read_only_numeric_run_ids_and_report_truncation():
    with patch('mcu_manager.aldis_log.urlopen', return_value=io.BytesIO(b'x' * (MAX_LOG_BYTES + 1))) as opened:
        assert read_aldis_log('http://localhost:7125', '../secret') == ''
        opened.assert_not_called()
        result = read_aldis_log('http://localhost:7125', '123')
        assert result.startswith('xxx') and '[Log truncated;' in result
        assert opened.call_args.args[0] == 'http://localhost:7125/server/files/logs/aldis/123.log'


def test_missing_log_falls_back_to_empty_output():
    with patch('mcu_manager.aldis_log.urlopen', side_effect=OSError('not found')):
        assert read_aldis_log('http://localhost', '123') == ''
