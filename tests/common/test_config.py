import tempfile
import unittest
from pathlib import Path

from common.config import load_config


class ConfigTests(unittest.TestCase):
    def test_config(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text('KINTONE_DOMAIN="example.cybozu.com"\nKINTONE_API_TOKEN_968=token1\nKINTONE_API_TOKEN_936=token2\n', encoding="utf-8")
            config = load_config(path, (968, 936))
            self.assertEqual((config.domain, config.tokens[968], config.tokens[936]),
                             ("example.cybozu.com", "token1", "token2"))
            path.write_text("KINTONE_DOMAIN=example.cybozu.com", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(path, (968, 936))

    def test_only_requested_tokens(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text("KINTONE_DOMAIN=example.cybozu.com\nKINTONE_API_TOKEN_42=other\n"
                            "KINTONE_API_TOKEN_968=\n", encoding="utf-8-sig")
            self.assertEqual(load_config(path, (42,)).tokens, {42: "other"})
            with self.assertRaisesRegex(ValueError, "KINTONE_API_TOKEN_968"):
                load_config(path, (42, 968))
