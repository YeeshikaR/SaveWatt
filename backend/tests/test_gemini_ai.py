import unittest
from unittest.mock import patch

from gemini_ai import generate_recommendations


HEATER_HOUSEHOLD = {
    "bill_units": 420,
    "bill_amount": 3500,
    "tariff": 8,
    "appliances": [
        {"name": "Room Heater", "watts": 2000, "hours": 4, "quantity": 1, "days": 30}
    ],
    "preferences": {"comfort": "preserve", "winter": True},
}


class GeminiRecommendationTests(unittest.TestCase):
    def test_heater_fallback_is_safe_and_exact_shape(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            result = generate_recommendations(
                HEATER_HOUSEHOLD,
                {"estimated_appliance_units": 240, "estimated_appliance_cost": 1920},
            )
        self.assertEqual(len(result["top_consumers"]), 3)
        self.assertEqual(len(result["recommendations"]), 5)
        self.assertEqual(len(result["weekly_plan"]), 7)
        self.assertEqual(result["weekly_plan"][0]["day"], "Monday")
        self.assertEqual(result["weekly_plan"][-1]["day"], "Sunday")
        self.assertNotIn("₹", str(result))

    def test_geyser_fallback_preserves_comfort(self):
        household = {
            "bill_units": 300,
            "bill_amount": 2400,
            "tariff": 8,
            "appliances": [
                {"name": "Geyser", "watts": 2000, "hours": 2, "quantity": 1, "days": 30}
            ],
            "preferences": {"comfort": "preserve"},
        }
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            result = generate_recommendations(household, {})
        text = " ".join(
            f"{item['appliance']} {item['action']}"
            for item in result["recommendations"]
        ).lower()
        self.assertIn("geyser", text)
        self.assertIn("timer", text)

    def test_invalid_gemini_result_retries_then_falls_back(self):
        with patch("gemini_ai._generate_once", return_value={"bad": "schema"}):
            result = generate_recommendations(HEATER_HOUSEHOLD, {})
        self.assertEqual(len(result["weekly_plan"]), 7)
        self.assertEqual(len(result["recommendations"]), 5)

    def test_minimal_appliance_fallback_stays_safe(self):
        household = {
            "bill_units": 120,
            "bill_amount": 960,
            "tariff": 8,
            "appliances": [
                {"name": "LED Bulb", "watts": 10, "hours": 6, "quantity": 5, "days": 30}
            ],
            "preferences": {"comfort": "preserve"},
        }
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            result = generate_recommendations(household, {})
        serialized = str(result).lower()
        self.assertEqual(len(result["weekly_plan"]), 7)
        self.assertIn("occupied rooms", serialized)
        self.assertNotIn("unsafe", serialized)

    def test_valid_gemini_result_strips_monetary_text(self):
        valid = {
            "top_consumers": [
                {"appliance": "Room Heater", "reason": "Estimated highest use."},
                {"appliance": "Room Heater", "reason": "Estimated winter use."},
                {"appliance": "Room Heater", "reason": "Estimated hot-water use."},
            ],
            "recommendations": [
                {
                    "appliance": "Room Heater",
                    "action": "Save comfort; Rs 120 is mentioned only here",
                    "reason": "Reduce estimated use.",
                    "suggested_hours_reduction": 0.5,
                },
                {"appliance": "Room Heater", "action": "Heat occupied rooms.", "reason": "Comfort.", "suggested_hours_reduction": 0.5},
                {"appliance": "Room Heater", "action": "Lower thermostat slightly.", "reason": "Comfort.", "suggested_hours_reduction": 0.5},
                {"appliance": "Room Heater", "action": "Close doors.", "reason": "Retain warmth.", "suggested_hours_reduction": 0.5},
                {"appliance": "Room Heater", "action": "Use a timer.", "reason": "Limit unnecessary use.", "suggested_hours_reduction": 0.5},
            ],
            "winter_tips": ["Heat occupied rooms."],
            "weekly_plan": [
                {"day": day, "task": f"{day} action"}
                for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
            ],
        }
        with patch("gemini_ai._generate_once", return_value=valid):
            result = generate_recommendations(HEATER_HOUSEHOLD, {})
        serialized = str(result)
        self.assertNotIn("Rs", serialized)
        self.assertNotIn("₹", serialized)
        self.assertNotIn("120", serialized)


if __name__ == "__main__":
    unittest.main()
