"""Read an Aldis run log from Moonraker's logs root."""
import re
from urllib.request import urlopen

MAX_LOG_BYTES = 1_000_000


def read_aldis_log(moonraker_url, run_id):
    if not isinstance(run_id, str) or not re.fullmatch(r'[0-9]{1,20}', run_id):
        return ''
    try:
        url = moonraker_url.rstrip('/') + '/server/files/logs/aldis/' + run_id + '.log'
        with urlopen(url, timeout=3) as response:
            data = response.read(MAX_LOG_BYTES + 1)
        content = data[:MAX_LOG_BYTES].decode('utf-8', errors='replace')
        if len(data) > MAX_LOG_BYTES:
            content += '\n[Log truncated; see the original Aldis log file.]'
        return content
    except (OSError, ValueError):
        return ''
