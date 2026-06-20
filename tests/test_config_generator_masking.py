import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import config_generator


class ConfigGeneratorMaskingTests(unittest.TestCase):
    def setUp(self):
        self.secret_config = {
            "service": "api",
            "nested": {
                "apiToken": "token-secret-value",
                "public_note": "visible-note",
                "items": ["visible", {"password": "list-password-value"}],
            },
            "database": {
                "PASSWORD": "db-password-value",
                "credential_file": "/secret/path/creds.json",
                "host": "db.local",
            },
            "public_key_id": "public-id-123",
            "auth": {"jwt_secret": "jwt-secret-value"},
        }

    def assert_no_secret_values(self, text):
        for leaked in [
            "token-secret-value",
            "list-password-value",
            "db-password-value",
            "/secret/path/creds.json",
            "jwt-secret-value",
        ]:
            self.assertNotIn(leaked, text)

    def test_masks_nested_and_list_secret_values_by_key_substring(self):
        masked = config_generator.mask_sensitive(self.secret_config)
        rendered = json.dumps(masked, sort_keys=True)

        self.assert_no_secret_values(rendered)
        self.assertIn("visible-note", rendered)
        self.assertIn("db.local", rendered)
        self.assertEqual(masked["nested"]["apiToken"], "***REDACTED***")
        self.assertEqual(masked["nested"]["items"][1]["password"], "***REDACTED***")

    def test_dotenv_output_masks_secret_values(self):
        output = config_generator.to_dotenv(config_generator.mask_sensitive(self.secret_config))
        self.assert_no_secret_values(output)
        self.assertIn("SERVICE=api", output)
        self.assertIn("NESTED_APITOKEN=***REDACTED***", output)
        self.assertIn("DATABASE_PASSWORD=***REDACTED***", output)

    def test_k8s_configmap_masks_flattened_secret_values(self):
        output = config_generator.to_k8s_configmap(config_generator.mask_sensitive(self.secret_config))
        self.assert_no_secret_values(output)
        self.assertIn("service: \"api\"", output)
        self.assertIn("nested.apiToken: \"***REDACTED***\"", output)
        self.assertIn("database.PASSWORD: \"***REDACTED***\"", output)

    def test_error_output_masks_secret_values(self):
        err = ValueError("bad config with PASSWORD=db-password-value and token-secret-value")
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            config_generator.print_masked_error("Generation failed", err)
        output = stdout.getvalue() + stderr.getvalue()
        self.assert_no_secret_values(output)
        self.assertIn("Generation failed", output)
        self.assertIn("***REDACTED***", output)


if __name__ == "__main__":
    unittest.main()
