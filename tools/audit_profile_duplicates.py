"""Report repeated board names without merging distinct CPU/transport variants."""
from collections import defaultdict
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mcu_update_manager.profiles import load_profiles
from tools.audit_ezflash_guides import key


def signature(profile):
    return (profile.vendor.casefold(), key(profile.name), tuple(sorted(profile.match.get('transports', []))),
            json.dumps(profile.build, sort_keys=True), json.dumps(profile.bootloader, sort_keys=True))


def audit():
    profiles = load_profiles([ROOT / 'profiles'])
    groups = defaultdict(list)
    for profile in profiles:
        if not profile.alias_of:
            groups[signature(profile)].append(profile.id)
    duplicates = [ids for ids in groups.values() if len(ids) > 1]
    aliases = [(p.id, p.alias_of) for p in profiles if p.alias_of]
    lines = ['# Profile Duplicate Audit', '', f'{len(profiles)} unique IDs; {len(profiles) - len(aliases)} catalog choices; {len(aliases)} retained compatibility aliases.', '',
             'Exact duplicate check: manufacturer + normalized board name + transport + complete build and bootloader settings.',
             'CPU/revision, USB, CAN and USB-CAN bridge variants are not interchangeable. Name similarity alone never merges profiles.', '',
             '## Merged Catalog Entries', '', *[f'- `{alias}` → `{canonical}`' for alias, canonical in aliases], '',
             'Reviewed source imports and their exact existing profiles share one catalog choice. Their source links and original IDs remain available. USB, native CAN and USB-CAN bridge modes are not merged with each other.',
             'Incomplete references are labelled separately from executable profiles; a reference without a confirmed CPU/communication cannot be assumed equivalent to a ready profile.', '',
             '## Remaining Exact Duplicates', '', *((', '.join(ids) for ids in duplicates) if duplicates else ['None.']), '']
    (ROOT / 'docs/profile-duplicate-audit.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f'IDs: {len(profiles)}; catalog choices: {len(profiles) - len(aliases)}; aliases: {len(aliases)}; exact duplicates: {len(duplicates)}')
    return duplicates


if __name__ == '__main__':
    raise SystemExit(1 if audit() else 0)
