"""Provider selection and key-variable compatibility checks."""
import os
import unittest
from unittest.mock import patch

from backend.provider import GEMINI_BASE_URL, ai_configuration, ai_is_configured


class ProviderConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {"AI_PROVIDER": "gemini", "GEMINI_API_KEY": "test-gemini-key"}, clear=True)
    def test_gemini_provider_uses_gemini_key(self):
        config = ai_configuration()
        self.assertEqual(config["provider"], "gemini")
        self.assertEqual(config["key"], "test-gemini-key")
        self.assertEqual(config["base_url"], GEMINI_BASE_URL)
        self.assertEqual(config["model"], "gemini-3.1-flash-lite")

    @patch.dict(os.environ, {"AI_PROVIDER": "gemini", "OPENAI_API_KEY": "legacy-gemini-key"}, clear=True)
    def test_gemini_provider_accepts_repurposed_openai_field(self):
        self.assertEqual(ai_configuration()["key"], "legacy-gemini-key")

    @patch.dict(os.environ, {"GOOGLE_API_KEY": "google-key"}, clear=True)
    def test_google_alias_auto_selects_gemini(self):
        config = ai_configuration()
        self.assertEqual(config["provider"], "gemini")
        self.assertEqual(config["key"], "google-key")

    @patch.dict(os.environ, {"AI_PROVIDER": "openai", "OPENAI_API_KEY": "test-openai-key", "GEMINI_API_KEY": "other-key"}, clear=True)
    def test_explicit_openai_selection_is_respected(self):
        self.assertEqual(ai_configuration()["provider"], "openai")

    @patch.dict(os.environ, {"AI_PROVIDER": "gemini"}, clear=True)
    def test_health_configuration_is_false_without_a_key(self):
        self.assertFalse(ai_is_configured())


if __name__ == "__main__":
    unittest.main()
