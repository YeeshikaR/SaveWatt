import unittest
from unittest.mock import patch

from postgrest.exceptions import APIError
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

    @patch("main.database.save_appliances")
    def test_appliance_save_reports_missing_supabase_schema(self, save_appliances):
        save_appliances.side_effect = APIError(
            {"message": "Missing table", "code": "PGRST205"}
        )

        response = self.client.post(
            "/api/appliances",
            json={
                "appliances": [
                    {"name": "Heater", "watts": 1522, "hours": 3, "quantity": 1}
                ]
            },
            headers={"Origin": "http://localhost:5173"},
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn("backend/schema.sql", response.json()["detail"])
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:5173",
        )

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

    @patch(
        "main._bill_parser_result",
        return_value={
            "units": None,
            "amount": None,
            "billing_period": None,
            "previous_reading": None,
            "current_reading": None,
            "tariff": None,
            "missing_fields": [
                "units",
                "amount",
                "billing_period",
                "previous_reading",
                "current_reading",
                "tariff",
            ],
        },
    )
    @patch("main.upload_bill_to_storage", side_effect=StorageError("Storage unavailable"))
    def test_bill_parsing_continues_when_storage_fails(self, _upload, _parse):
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

    @patch("main.upload_bill_to_storage", side_effect=StorageError("Storage unavailable"))
    def test_image_bill_upload_returns_fields_for_manual_review(self, _upload):
        response = self.client.post(
            "/api/bills/upload",
            files={"file": ("bill.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIsNone(body["units"])
        self.assertEqual(
            body["missing_fields"],
            [
                "units",
                "amount",
                "billing_period",
                "previous_reading",
                "current_reading",
                "tariff",
            ],
        )

    def test_frontend_endpoint_contract(self):
        history_before = len(self.client.get("/api/history").json())
        appliance_payload = {
            "appliances": [
                {"name": "Room Heater", "watts": 2000, "hours": 4, "quantity": 1},
                {"name": "Geyser", "watts": 2000, "hours": 1, "quantity": 1},
            ]
        }
        saved = self.client.post("/api/appliances", json=appliance_payload)
        self.assertEqual(saved.status_code, 200)
        self.assertTrue(saved.json()["saved"])

        payload = {
            "bill_units": 420,
            "bill_amount": 3500,
            "tariff": 8,
            "appliances": appliance_payload["appliances"],
        }
        analysis = self.client.post("/api/analyze", json=payload)
        self.assertEqual(analysis.status_code, 200)
        self.assertEqual(analysis.json()["total_bill_units"], 420)
        self.assertEqual(analysis.json()["estimated_appliance_units"], 300)
        self.assertEqual(analysis.json()["estimated_appliance_cost"], 2400)
        analysis_id = analysis.json()["analysis_id"]
        self.assertTrue(analysis_id)

        recommendations = self.client.post(
            "/api/recommendations",
            json={**payload, "analysis_id": analysis_id},
        )
        self.assertEqual(recommendations.status_code, 200)
        self.assertTrue(recommendations.json()["recommendations"])
        self.assertEqual(len(recommendations.json()["weekly_plan"]), 7)

        simulation = self.client.post(
            "/api/simulate",
            json={
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {
                        **appliance_payload["appliances"][0],
                        "hours": 3,
                        "original_hours": 4,
                    },
                    {
                        **appliance_payload["appliances"][1],
                        "original_hours": 1,
                    },
                ],
            },
        )
        self.assertEqual(simulation.status_code, 200)
        self.assertEqual(simulation.json()["estimated_appliance_units"], 240)
        self.assertEqual(simulation.json()["estimated_appliance_cost"], 1920)
        self.assertEqual(simulation.json()["estimated_savings"], 480)

        history = self.client.get("/api/history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()), history_before + 1)
        self.assertIn("total_units", history.json()[0])
        self.assertTrue(history.json()[0]["recommendations"])
        self.assertEqual(len(history.json()[0]["weekly_plans"]), 7)


if __name__ == "__main__":
    unittest.main()
