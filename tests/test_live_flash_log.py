import sys

from mcu_manager.flash_firmware import run_logged


def test_partial_line_is_visible_before_flasher_exits(tmp_path):
    log = tmp_path / 'flash.log'
    # The child can finish only when the parent has published its partial bar.
    script = """
import sys, time
from pathlib import Path
bar = chr(35) * 12
print(bar, end='')
while bar not in Path(sys.argv[1]).read_text(encoding='utf-8'):
    time.sleep(0.02)
print(' done')
"""
    output = run_logged([sys.executable, '-c', script, str(log)], log, timeout=8)
    assert output.strip() == '############ done'
