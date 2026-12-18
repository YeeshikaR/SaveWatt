import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from storage import (
    MAX_FILE_SIZE,
    StorageError,
    get_bill_url,
    temporary_bill_file,
    upload_bill,
    validate_bill_file,
)


class StorageTests(unittest.TestCase):
    def test_accepts_valid_pdf_signature(self):
        extension = validate_bill_file("bill.pdf", "application/pdf", b"%PDF-1.7")
        self.assertEqual(extension, ".pdf")

    def test_rejects_mismatched_content(self):
        with self.assertRaises(ValueError):
            validate_bill_file("bill.pdf", "application/pdf", b"not a pdf")

    def test_rejects_oversized_bill(self):
        with self.assertRaises(ValueError):
            validate_bill_file("bill.pdf", "application/pdf", b"%PDF-" + b"x" * MAX_FILE_SIZE)

    @patch("storage.get_client")
    def test_uploads_to_private_bucket_and_returns_bucket_path(self, get_client):
        client = Mock()
        get_client.return_value = client
        bill_id = "f295a9c1-b061-465b-9a1f-99aa8e27bf11"

        path = upload_bill(b"%PDF-1.7", "demo-household", bill_id, "application/pdf")

        self.assertEqual(path, f"bills/demo-household/{bill_id}.pdf")
        client.storage.from_.assert_called_once_with("bills")
        client.storage.from_.return_value.upload.assert_called_once_with(
            f"demo-household/{bill_id}.pdf",
            b"%PDF-1.7",
            {"content-type": "application/pdf", "upsert": "false"},
        )

    @patch("storage.get_client")
    def test_returns_short_lived_signed_url(self, get_client):
        client = Mock()
        client.storage.from_.return_value.create_signed_url.return_value = {
            "signedURL": "https://example.test/signed"
        }
        get_client.return_value = client

        url = get_bill_url("bills/demo-household/bill.pdf", expires_in=120)

        self.assertEqual(url, "https://example.test/signed")
        client.storage.from_.return_value.create_signed_url.assert_called_once_with(
            "demo-household/bill.pdf", 120
        )

    def test_rejects_long_signed_url_lifetime(self):
        with self.assertRaises(ValueError):
            get_bill_url("bills/demo-household/bill.pdf", expires_in=301)

    def test_temporary_parser_file_is_deleted(self):
        with temporary_bill_file(b"%PDF-1.7", ".pdf") as path:
            self.assertEqual(Path(path).read_bytes(), b"%PDF-1.7")
        with self.assertRaises(FileNotFoundError):
            Path(path).read_bytes()


if __name__ == "__main__":
    unittest.main()
