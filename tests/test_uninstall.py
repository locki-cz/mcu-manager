import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("uninstall", Path(__file__).resolve().parents[1] / "scripts/uninstall.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class UninstallTests(unittest.TestCase):
    def test_only_owned_sections_are_removed(self):
        source = ("[server]\nport: 7125\n[include /owned.cfg]\n"
                  "[update_manager mcu-manager]\ntype: git_repo\n"
                  "origin: https://github.com/locki-cz/mcu-manager.git\n"
                  "[update_manager aldis]\ntype: executable\n"
                  "[update_manager cartographer]\npath: ~/cartographer\n")
        result = module.remove_integration(source, {"[include /owned.cfg]"})
        self.assertNotIn("/owned.cfg", result)
        self.assertNotIn("[update_manager mcu-manager]", result)
        self.assertIn("[update_manager aldis]\ntype: executable", result)
        self.assertIn("[update_manager cartographer]\npath: ~/cartographer", result)

    def test_unrelated_include_is_preserved(self):
        source = "[include other.cfg]\n[server]\nport: 7125\n"
        self.assertEqual(module.remove_integration(source, set()), source)

    def test_inline_project_section_is_removed(self):
        source = '[server]\nport: 7125\n[mcu_manager]\ncan_bitrate: 500000\n[update_manager aldis]\ntype: executable\n'
        result = module.remove_integration(source, set())
        self.assertNotIn('[mcu_manager]', result)
        self.assertIn('[update_manager aldis]', result)

    def test_hyphenated_update_registration_is_removed(self):
        source = "[update_manager mcu-manager]\norigin: https://github.com/locki-cz/mcu-manager.git\n[server]\nport: 7125\n"
        self.assertEqual(module.remove_integration(source, set()), "[server]\nport: 7125\n")

    def test_foreign_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            module.remove_integration("[update_manager mcu-manager]\norigin: https://example.com/other.git\n", set())
