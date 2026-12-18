import os
import tempfile
import unittest

import pymupdf

from bill_parser import parse_bill


class BillParserTests(unittest.TestCase):
    def _create_pdf(self, text):
        handle = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        handle.close()
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), text)
        document.save(handle.name)
        document.close()
        return handle.name

    def test_msedcl_format(self):
        path = self._create_pdf(
            "Maharashtra Electricity Bill\nBilling Period: 01/10/2025 to 31/10/2025\n"
            "Previous Reading: 1,245.50\nCurrent Reading: 1,665.50\n"
            "Units Consumed: 420\nTotal Amount: Rs 3,500.00"
        )
        try:
            result = parse_bill(path)
            self.assertEqual(result["units"], 420)
            self.assertEqual(result["amount"], 3500)
            self.assertEqual(result["missing_fields"], [])
        finally:
            os.unlink(path)

    def test_alternate_format_reports_missing_period(self):
        path = self._create_pdf(
            "Domestic Electricity Bill\nOpening Meter Reading 8000\n"
            "Closing Meter Reading 8420\nTotal kWh 420\n"
            "Amount Payable: INR 3360.00\nRate per unit: 8"
        )
        try:
            result = parse_bill(path)
            self.assertEqual(result["units"], 420)
            self.assertEqual(result["tariff"], 8)
            self.assertIn("billing_period", result["missing_fields"])
        finally:
            os.unlink(path)

    def test_invalid_meter_order_is_rejected(self):
        path = self._create_pdf(
            "Electricity Bill\nUnits Consumed: 200\nTotal Amount: Rs 1600\n"
            "Previous Reading: 300\nCurrent Reading: 250"
        )
        try:
            with self.assertRaisesRegex(ValueError, "previous reading"):
                parse_bill(path)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
