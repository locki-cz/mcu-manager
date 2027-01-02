from pathlib import Path

from mcu_manager.dfu_flash import profile_catalog
from mcu_manager.profiles import _load_yaml_subset, load_profiles

ROOT = Path(__file__).resolve().parents[1]


def test_fallback_yaml_preserves_usb_ids_and_quoted_colons_in_instructions():
    data = _load_yaml_subset('initial_flash:\n  physical_steps:\n    - Verify that 0483:df11 is visible.\n    - "After flashing: remove BOOT."\n')
    assert data['initial_flash']['physical_steps'] == [
        'Verify that 0483:df11 is visible.', 'After flashing: remove BOOT.']


def test_all_catalog_instruction_items_are_readable_strings():
    catalog = profile_catalog([ROOT / 'profiles'])
    assert len(catalog) == 185
    for item in catalog:
        for key in ('physical_steps', 'after_katapult_steps'):
            assert all(isinstance(step, str) and step.strip()
                       for step in item['initial_flash'][key]), (item['id'], key)


def test_documented_stm32_dfu_entry_mentions_boot_controls():
    profiles = load_profiles([ROOT / 'profiles'])
    for profile in profiles:
        steps = profile.initial_flash.get('physical_steps')
        if profile.initial_flash.get('method') not in {'dfu_util', 'klipper_make_flash_dfu'} or not steps:
            continue
        assert 'boot' in ' '.join(steps).lower(), profile.id


def test_spider_v30_h7_names_boot_control():
    profiles = load_profiles([ROOT / 'profiles'])
    profile = next(p for p in profiles if p.id == 'esoterical_usb_mainboard_fysetc_spider_v30_h7')
    assert 'BT0 (BOOT0)' in ' '.join(profile.initial_flash['physical_steps'])
