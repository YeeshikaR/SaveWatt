import unittest

from calculator import calculate_cost, calculate_energy, calculate_savings
from schemas import ApplianceInput, SimulateRequest
from simulator import simulate_usage


class CalculatorTests(unittest.TestCase):
    def test_heater_energy_and_cost(self):
        units = calculate_energy(watts=2000, hours=4, days=30, quantity=1)
        self.assertEqual(units, 240)
        self.assertEqual(calculate_cost(units, 8), 1920)

    def test_default_days_is_thirty(self):
        self.assertEqual(calculate_energy(watts=2000, hours=4), 240)

    def test_savings_for_one_hour_reduction(self):
        self.assertEqual(calculate_savings(2000, 1, 30, 1, 8), 480)

    def test_savings_for_half_hour_reduction(self):
        self.assertEqual(calculate_savings(2000, 0.5, 30, 1, 8), 240)

    def test_simulator_returns_updated_usage_and_reduction_savings(self):
        request = SimulateRequest(
            tariff=8,
            appliances=[
                {
                    "name": "Room Heater",
                    "watts": 2000,
                    "hours": 3,
                    "original_hours": 4,
                    "quantity": 1,
                    "days": 30,
                }
            ],
        )
        self.assertEqual(
            simulate_usage(request),
            {
                "estimated_appliance_units": 180,
                "estimated_appliance_cost": 1440,
                "estimated_savings": 480,
            },
        )

    def test_invalid_appliance_usage_is_rejected(self):
        with self.assertRaises(ValueError):
            ApplianceInput(name="Heater", watts=2000, hours=24.1)


if __name__ == "__main__":
    unittest.main()
