import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

checks = runpy.run_path(str(Path(__file__).parents[1] / 'scripts/check_aldis.py'))


@pytest.mark.parametrize('dry', [True, False])
def test_repair_only_private_udev_rules(dry):
    path = Mock()
    path.lstat.return_value = SimpleNamespace(st_mode=0o100600, st_uid=0, st_nlink=1)
    path.stat.return_value.st_mode = 0o100644
    with patch('subprocess.run') as run:
        checks['repair_rules'](path, dry)
        if dry:
            run.assert_not_called()
        else:
            run.assert_called_once_with(['sudo', 'chmod', '0644', '--', str(path)], check=True)
        run.reset_mock()
        path.lstat.return_value.st_mode = 0o120777
        with pytest.raises(SystemExit):
            checks['repair_rules'](path, dry)
        run.assert_not_called()


@pytest.mark.parametrize('message,available', [
    ('a newer release is available: 0.5.2 -> v0.5.3', True),
    ('aldis 0.5.3 is already up to date', False), ('', False)])
def test_advice_only_checks(message, available, capsys):
    with patch('subprocess.run') as run:
        run.return_value = SimpleNamespace(returncode=0, stdout=message, stderr='')
        checks['advise']('/test/aldis')
        run.assert_called_once_with(['/test/aldis', 'self-update', '--check'],
                                    capture_output=True, text=True, timeout=12)
    assert ('~/aldis/aldis self-update' in capsys.readouterr().err.splitlines()) == available
