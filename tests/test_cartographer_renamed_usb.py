from unittest.mock import patch

from mcu_manager.discovery import discover_usb_cartographers


def test_renamed_probe_requires_matching_previously_confirmed_identity():
    serial = {"name": "usb-Klipper_stm32g431xx_19004400125030514B343620-if00", "path": "/dev/serial/by-id/usb-Klipper_stm32g431xx_19004400125030514B343620-if00", "detected_chip": "stm32g431xx"}
    saved = {"cartographer_usb": {"serial": "/dev/serial/by-id/usb-Cartographer_stm32g431xx_19004400125030514B343620-if00", "transport": "usb", "confirmed_profile": "cartographer_usb", "confirmed_by_user": True, "cartographer_revision": "v4.1"}}
    def scan(confirmed):
        return discover_usb_cartographers(serial_devices=[serial], used_serials=set(), profiles=[], confirmed_devices=confirmed, cartographer_firmware_path=None, can_bitrate="1000000")
    with patch('mcu_manager.discovery.inspect_cartographer_device', return_value=None):
        assert not scan({})
        found = scan(saved)
    assert len(found) == 1
    assert found[0]['id'] == 'cartographer_usb'
    assert found[0]['confirmation_status'] == 'needs_confirmation'
