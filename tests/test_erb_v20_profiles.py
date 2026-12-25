import unittest
from pathlib import Path

from mcu_update_manager.dfu_flash import config_for_target, target_build_config
from mcu_update_manager.profiles import load_profiles


class ErbV20ProfilesTest(unittest.TestCase):
    def test_usb_and_can_firmware_settings(self):
        root = Path(__file__).resolve().parents[1] / "profiles" / "toolhead"
        profiles = {p.id: p for p in load_profiles([root])}
        for transport in ("usb", "can"):
            profile = profiles[f"fysetc_erb_v20_{transport}"]
            communication = "usb" if transport == "usb" else "canbus"
            for kind in ("klipper", "katapult"):
                settings = target_build_config(profile, kind, communication, "1000000")
                config = config_for_target(kind, settings)
                self.assertIn("CONFIG_MACH_RP2040=y", config)
                if kind == "klipper":
                    self.assertIn("CONFIG_RPXXXX_FLASH_START_4000=y", config)
                else:
                    self.assertIn('CONFIG_STATUS_LED_PIN="gpio20"', config)
                    self.assertIn("CONFIG_DOUBLE_RESET=y", config)
                if transport == "can":
                    self.assertIn("CONFIG_RPXXXX_CANBUS_GPIO_RX=0", config)
                    self.assertIn("CONFIG_RPXXXX_CANBUS_GPIO_TX=1", config)
                    self.assertIn("CONFIG_CANBUS_FREQUENCY=1000000", config)
                else:
                    self.assertIn("CONFIG_RPXXXX_USB=y", config)


if __name__ == "__main__":
    unittest.main()
