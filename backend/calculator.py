"""Energy and cost calculations used by the API."""


def calculate_energy(
    watts: float,
    hours: float,
    days: int = 30,
    quantity: int = 1,
) -> float:
    """Return estimated energy use in kWh."""
    return round((watts * hours * days * quantity) / 1000, 2)


def calculate_cost(units: float, tariff: float) -> float:
    """Return estimated cost in the bill's currency."""
    return round(units * tariff, 2)


def calculate_savings(
    watts: float,
    hours_reduced: float,
    days: int = 30,
    quantity: int = 1,
    tariff: float = 0,
) -> float:
    """Return the estimated cost change from reducing daily usage."""
    return round(((watts * hours_reduced * days * quantity) / 1000) * tariff, 2)
