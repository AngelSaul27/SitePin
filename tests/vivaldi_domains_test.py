import hashlib
import importlib.util
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools/vivaldi-dominios.py"
SPEC = importlib.util.spec_from_file_location("vivaldi_domains", SCRIPT)
EDITOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EDITOR)
EXTENSION_ID = "a" * 32
PIN = "85027916"
SALT = bytes(16)
VERIFIER = SALT.hex() + ":" + hashlib.pbkdf2_hmac("sha256", PIN.encode(), SALT, 600_000).hex()


class VivaldiDomainsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name) / "managed"
        directory.mkdir()
        self.path = directory / "sitepin.json"
        self.policy = {
            "ExtensionInstallForcelist": [EXTENSION_ID + ";" + EDITOR.UPDATE_URL],
            "BrowserGuestModeEnabled": False,
            "3rdparty": {"extensions": {EXTENSION_ID: {"Domains": ["ejemplo.com"], "PinVerifier": VERIFIER}}},
        }
        self.path.write_text(json.dumps(self.policy), encoding="utf-8")
        self.path.chmod(0o640)

    def test_add_and_remove_preserve_other_policy_values(self):
        self.assertEqual(EDITOR.normalized_domain("  =NUEVO.EJEMPLO.  "), "=nuevo.ejemplo")
        EDITOR.edit_policy(self.path, "agregar", "=nuevo.ejemplo", lambda: PIN)
        EDITOR.edit_policy(self.path, "quitar", "ejemplo.com", lambda: PIN)
        self.policy["3rdparty"]["extensions"][EXTENSION_ID]["Domains"] = ["=nuevo.ejemplo"]
        self.assertEqual(json.loads(self.path.read_text()), self.policy)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)

    def test_incorrect_pin_leaves_the_file_unchanged(self):
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "PIN incorrecto"):
            EDITOR.edit_policy(self.path, "quitar", "ejemplo.com", lambda: "85027917")
        self.assertEqual(self.path.read_bytes(), before)

    def test_rejects_urls_wildcards_and_ip_addresses(self):
        for value in ["https://ejemplo.com", "*.ejemplo.com", "127.0.0.1"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                EDITOR.normalized_domain(value)

    def test_applies_only_domain_changes(self):
        EDITOR.edit_policy(self.path, "aplicar", {"Domains": ["=otro.com", "=OTRO.COM"]}, lambda: PIN)
        self.policy["3rdparty"]["extensions"][EXTENSION_ID]["Domains"] = ["=otro.com"]
        self.assertEqual(json.loads(self.path.read_text()), self.policy)
        with self.assertRaises(ValueError):
            EDITOR.edit_policy(self.path, "aplicar", {"Domains": [], "PinVerifier": ""}, lambda: PIN)

    def test_uninstall_requires_pin_and_preserves_other_policies(self):
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "PIN incorrecto"):
            EDITOR.edit_policy(self.path, "desinstalar", None, lambda: "85027917")
        self.assertEqual(self.path.read_bytes(), before)
        EDITOR.edit_policy(self.path, "desinstalar", None, lambda: PIN)
        self.assertEqual(json.loads(self.path.read_text()), {"BrowserGuestModeEnabled": False})

    def test_install_and_update_keep_pin_and_domains(self):
        root = self.path.parent.parent
        bundle = root / "bundle"
        bundle.mkdir()
        (bundle / "extension-id").write_text(EXTENSION_ID, encoding="ascii")
        for filename in ["sitepin.crx", "updates.xml", "vivaldi-dominios.py"]:
            (bundle / filename).write_text(filename, encoding="ascii")
        target = root / "opt"
        fresh = root / "new" / "managed" / "sitepin.json"
        with patch.object(EDITOR, "INSTALL_DIR", target), patch.object(EDITOR, "POLICIES", {"vivaldi": fresh}):
            with patch("builtins.input", return_value="=sitio.com"), patch.object(EDITOR.getpass, "getpass", return_value=PIN):
                EDITOR.install(fresh, bundle)
            before = fresh.read_bytes()
            self.assertEqual(EDITOR.forced_configuration(json.loads(before))["Domains"], ["=sitio.com"])
            (bundle / "sitepin.crx").write_text("version nueva", encoding="ascii")
            with patch.object(EDITOR.getpass, "getpass", return_value="85027917"), self.assertRaises(ValueError):
                EDITOR.install(fresh, bundle)
            self.assertEqual((target / "sitepin.crx").read_text(), "sitepin.crx")
            with patch.object(EDITOR.getpass, "getpass", return_value=PIN):
                EDITOR.install(fresh, bundle)
            self.assertEqual(fresh.read_bytes(), before)
            self.assertEqual((target / "sitepin.crx").read_text(), "version nueva")


if __name__ == "__main__":
    unittest.main()
