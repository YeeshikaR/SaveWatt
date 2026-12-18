import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from storage import StorageError


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_root_and_health(self):
        self.assertEqual(self.client.get("/").json()["service"], "SaveWatt API")
        self.assertEqual(self.client.get("/api/health").json(), {"status": "healthy"})
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(self.client.get("/openapi.json").status_code, 200)

    def test_analyze_keeps_bill_units_separate_and_calculates_savings(self):
        response = self.client.post(
            "/api/analyze",
            json={
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {"name": "Room Heater", "watts": 2000, "hours": 4, "quantity": 1}
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total_bill_units"], 420)
        self.assertEqual(body["estimated_appliance_units"], 240)
        self.assertEqual(body["estimated_appliance_cost"], 1920)
        self.assertEqual(body["recommendations"][0]["estimated_savings"], 240)

    def test_analyze_rejects_hours_above_twenty_four(self):
        response = self.client.post(
            "/api/analyze",
            json={
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {"name": "Room Heater", "watts": 2000, "hours": 24.1}
                ],
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_simulator_uses_original_daily_hours(self):
        response = self.client.post(
            "/api/simulate",
            json={
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {
                        "name": "Room Heater",
                        "watts": 2000,
                        "hours": 3,
                        "original_hours": 4,
                    }
                ],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "estimated_appliance_units": 180,
                "estimated_appliance_cost": 1440,
                "estimated_savings": 480,
            },
        )

    def test_weekly_plan_completion_is_stored(self):
        response = self.client.post(
            "/api/analyze",
            json={
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {"name": "Room Heater", "watts": 2000, "hours": 4}
                ],
            },
        )
        task_id = response.json()["weekly_plan"][0]["id"]
        update = self.client.patch(
            f"/api/weekly-plans/{task_id}",
            json={"completed": True},
        )
        self.assertEqual(update.status_code, 200)

    @patch("main.upload_bill_to_storage", side_effect=StorageError("Storage unavailable"))
    def test_bill_parsing_continues_when_storage_fails(self, _upload):
        response = self.client.post(
            "/api/bills/upload",
            files={"file": ("bill.pdf", b"%PDF-1.7", "application/pdf")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["storage_error"], "Storage unavailable")
        self.assertEqual(
            response.json()["missing_fields"],
            [
                "units",
                "amount",
                "billing_period",
                "previous_reading",
                "current_reading",
                "tariff",
            ],
        )


if __name__ == "__main__":
    unittest.main()
