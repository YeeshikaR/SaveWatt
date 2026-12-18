"""What-if calculations for appliance usage changes."""

from calculator import calculate_cost, calculate_energy, calculate_savings
from schemas import SimulateRequest


def simulate_usage(request: SimulateRequest) -> dict:
    updated_units = sum(
        calculate_energy(item.watts, item.hours, item.days, item.quantity)
        for item in request.appliances
    )
    estimated_savings = sum(
        calculate_savings(
            item.watts,
            (item.original_hours if item.original_hours is not None else item.hours)
            - item.hours,
            item.days,
            item.quantity,
            request.tariff,
        )
        for item in request.appliances
    )
    return {
        "estimated_appliance_units": round(updated_units, 2),
        "estimated_appliance_cost": calculate_cost(updated_units, request.tariff),
        "estimated_savings": round(estimated_savings, 2),
    }
