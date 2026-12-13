"""Inventory USB/CAN guide matches separately; guide presence never enables flashing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mcu_update_manager.profiles import load_profiles


def normalized(value):
    value = value.casefold().replace('btt ', 'bigtreetech ')
    value = re.sub(r'stm32[a-z0-9]+|\busb\b|\bcan\b|\bbridge\b', '', value)
    return re.sub(r'[^a-z0-9]', '', value)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True, encoding='utf-8')


def images_in(content):
    class Images(HTMLParser):
        def __init__(self):
            super().__init__()
            self.urls = []

        def handle_starttag(self, tag, attrs):
            if tag == 'img':
                self.urls.extend(value for key, value in attrs if key == 'src' and value)
    parser = Images()
    parser.feed(content)
    return list(dict.fromkeys([*re.findall(r'!\[[^\]]*\]\(([^\s]+)\)', content), *parser.urls]))


def guides(repo, mode):
    revision = git(repo, 'rev-parse', 'origin/main').strip()
    result = []
    for path in git(repo, 'ls-tree', '-r', '--name-only', 'origin/main').splitlines():
        if not path.endswith('.md') or not ('common_hardware/' in path or 'hardware_config/' in path):
            continue
        content = git(repo, 'show', 'origin/main:' + path)
        title = re.search(r'^title:\s*(.+)', content, re.M)
        title = title.group(1).strip() if title else Path(path).parent.name
        repository = 'voron_canbus' if mode == 'CAN' else 'klipper_usb_flashing'
        url = f'https://github.com/Esoterical/{repository}/blob/{revision}/{path}'
        raw = f'https://raw.githubusercontent.com/Esoterical/{repository}/{revision}/{path}'
        images = images_in(content)
        images = [urljoin(raw, image) for image in images]
        sections = {}
        for label in ('Katapult Config', 'Klipper Config'):
            kind = label.split()[0]
            section = re.search(r'^#+\s*' + kind + r'[^\n]*Config[^\n]*\n(.*?)(?=\n#+ |\Z)', content, re.M | re.S | re.I)
            sections[label] = [urljoin(raw, image) for image in images_in(section.group(1))] if section else []
        result.append(dict(mode=mode, title=title, path=path, url=url, revision=revision, images=images, sections=sections))
    return result


def audit(can_repo, usb_repo, cache=None, select='', images_out=None, cache_mode=''):
    documents = guides(can_repo, 'CAN') + guides(usb_repo, 'USB')
    profiles = load_profiles([ROOT / 'profiles'])
    rows = []
    selected = []
    for profile in profiles:
        name = normalized(profile.name)
        matches = [guide for guide in documents if normalized(guide['title']) == name]
        if cache and select and re.search(select, profile.id, re.I):
            selected.extend(guide for guide in matches if not cache_mode or guide['mode'] == cache_mode)
        columns = []
        for mode in ('CAN', 'USB'):
            mode_matches = [guide for guide in matches if guide['mode'] == mode]
            columns.append('; '.join(f"[guide]({g['url'].replace(' ', '%20')})" for g in mode_matches) or '-')
        state = 'retained alias' if profile.alias_of else 'values reviewed 2026-12-13' if profile.id in reviewed_ids() else 'guide match only; no new authorization'
        rows.append(f"| `{profile.id}` | {' | '.join(columns)} | {state} |")
    report = ['# Esoterical USB / CAN Cross-check', '',
              f"CAN revision: `{git(can_repo, 'rev-parse', 'origin/main').strip()}`.",
              f"USB revision: `{git(usb_repo, 'rev-parse', 'origin/main').strip()}`.", '',
              'Matching a board name is not a validation of CPU/revision, offsets or pins. USB and CAN menuconfig images are independent evidence.',
              'Reviewed values are applied by tools/apply_reviewed_profiles.py; other rows are a source-review queue, not a claim of hardware testing.',
              'PITB V1 USB guide reuses PITB V2 USB screenshots; the manufacturer V1 guide specifies direct CAN with no bootloader. Do not copy those USB screenshots into V1.', '',
              '| Profile ID | CAN guide | USB guide | Review state |', '| --- | --- | --- | --- |', *rows, '']
    (ROOT / 'docs/esoterical-usb-can-review.md').write_text('\n'.join(report), encoding='utf-8')
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
        unique = {guide['url']: guide for guide in selected}
        manifest = []
        for index, guide in enumerate(unique.values()):
            for label, images in guide['sections'].items():
                for image_index, url in enumerate(images):
                    file = cache / f'{index:02}-{guide["mode"]}-{label.split()[0]}-{image_index}.png'
                    if not file.exists():
                        with urlopen(url, timeout=30) as response:
                            file.write_bytes(response.read())
                    manifest.append(dict(file=str(file), title=guide['title'], mode=guide['mode'], section=label, url=url, guide=guide['url']))
                    print(file.name, guide['title'], guide['mode'], label)
        (cache / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        if images_out:
            import hashlib
            evidence = [{key: value for key, value in item.items() if key != 'file'} |
                        {'sha256': hashlib.sha256(Path(item['file']).read_bytes()).hexdigest()} for item in manifest]
            images_out.write_text(json.dumps(evidence, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    print(f'{len(profiles)} profiles; {len(documents)} source guides indexed')


def reviewed_ids():
    from tools.apply_reviewed_profiles import records
    return {record['id'] for record in records()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--can-repo', type=Path, default=ROOT.parent / 'esoterical-voron-canbus')
    parser.add_argument('--usb-repo', type=Path, default=ROOT.parent / 'esoterical-klipper-usb-flashing')
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--select', default='')
    parser.add_argument('--images-out', type=Path)
    parser.add_argument('--cache-mode', choices=['CAN', 'USB'], default='')
    args = parser.parse_args()
    audit(args.can_repo, args.usb_repo, args.cache, args.select, args.images_out, args.cache_mode)
