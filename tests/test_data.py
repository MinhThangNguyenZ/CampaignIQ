import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from src.data import CSV, download, load_data, verify


class DataTests(unittest.TestCase):
    def test_does_not_replace_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "marketing.csv"
            path.write_bytes(b"unexpected content")
            with patch("src.data.urlopen") as request, self.assertRaises(ValueError):
                download(path)
            request.assert_not_called()
            self.assertEqual(path.read_bytes(), b"unexpected content")

    def test_invalid_response_is_never_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "marketing.csv"
            with patch("src.data.urlopen", side_effect=lambda *a, **kw: BytesIO(b"<html>")):
                with self.assertRaises(RuntimeError):
                    download(path)
            self.assertFalse(path.exists())

    @unittest.skipUnless(CSV.is_file(), "Requires the verified Hillstrom CSV")
    def test_public_snapshot(self):
        verify(CSV.read_bytes().replace(b"\r\n", b"\n"))
        data = load_data()
        self.assertEqual(data.shape, (64_000, 12))
        self.assertEqual(data.duplicated().sum(), 6_562)
        self.assertEqual(data.visit.sum(), 9_394)
        self.assertEqual(data.conversion.sum(), 578)
        self.assertAlmostEqual(data.spend.sum(), 67_258.13, places=2)
