import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from secrets_store import load_credentials, save_credentials, delete_credentials


class SecretsStoreTests(unittest.TestCase):
    def test_key_is_saved_and_reloaded_without_session_state(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "credentials.json"
            with (
                patch("secrets_store.credentials_path", return_value=path),
                patch("secrets_store._streamlit_secret", return_value=None),
                patch.dict("os.environ", {"GROQ_API_KEY": "", "GEMINI_API_KEY": "", "ALPHA_VANTAGE_API_KEY": ""}),
            ):
                save_credentials({"GROQ_API_KEY": "test-groq", "GEMINI_API_KEY": "test-gemini"})
                # The stored JSON is outside the project directory and reloaded afresh.
                self.assertEqual(json.loads(path.read_text())['GROQ_API_KEY'], "test-groq")
                # Environment and Streamlit secrets are absent in this test; patch loader path.
                credentials = load_credentials()
                self.assertEqual(credentials["GROQ_API_KEY"], "test-groq")
                self.assertEqual(credentials["GEMINI_API_KEY"], "test-gemini")
                delete_credentials()
                self.assertFalse(path.exists())

    def test_alpha_vantage_key_is_loaded_from_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "credentials.json"
            with (
                patch("secrets_store.credentials_path", return_value=path),
                patch("secrets_store._streamlit_secret", return_value=None),
                patch.dict("os.environ", {"GROQ_API_KEY": "", "GEMINI_API_KEY": "", "ALPHA_VANTAGE_API_KEY": "alpha-test"}),
            ):
                self.assertEqual(load_credentials()["ALPHA_VANTAGE_API_KEY"], "alpha-test")

    def test_blank_update_does_not_overwrite_existing_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "credentials.json"
            with (
                patch("secrets_store.credentials_path", return_value=path),
                patch("secrets_store._streamlit_secret", return_value=None),
                patch.dict("os.environ", {"GROQ_API_KEY": "", "GEMINI_API_KEY": "", "ALPHA_VANTAGE_API_KEY": ""}),
            ):
                save_credentials({"GROQ_API_KEY": "saved-value"})
                save_credentials({"GROQ_API_KEY": "   "})
                self.assertEqual(load_credentials()["GROQ_API_KEY"], "saved-value")


if __name__ == "__main__":
    unittest.main()
