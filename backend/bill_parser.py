"""Extract and validate household electricity-bill fields from PDF files."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Optional

import pymupdf as fitz


FIELD_NAMES = (
    "units",
    "amount",
    "billing_period",
    "previous_reading",
    "current_reading",
    "tariff",
)


def extract_bill_text(pdf_path: str) -> str:
    """Extract text from every page of a PDF."""
    path = Path(pdf_path)
    if not path.is_file():
        raise ValueError("Bill PDF file was not found.")
    if path.suffix.lower() != ".pdf":
        raise ValueError("The uploaded bill must be a PDF file.")

    try:
        with fitz.open(path) as document:
            text = "\n".join(page.get_text() for page in document)
    except (fitz.FileDataError, RuntimeError) as exc:
        raise ValueError("The PDF could not be opened or is damaged.") from exc

    if not text.strip():
        raise ValueError(
            "No readable text was found in the PDF. A scanned-bill OCR step is required."
        )
    return text


def _clean_number(value: str) -> Optional[float]:
    cleaned = value.replace(",", "").replace(" ", "")
    cleaned = cleaned.replace("\u2013", "-").replace("\u2014", "-")
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if not match:
        return None
    return float(match.group(0))


def _find_after_labels(text: str, labels: tuple[str, ...]) -> Optional[str]:
    for label in labels:
        pattern = rf"(?im)^\s*{label}\s*[:=\-]?\s*(.+?)\s*$"
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None


def _find_number(text: str, labels: tuple[str, ...]) -> Optional[float]:
    value_line = _find_after_labels(text, labels)
    if value_line:
        number = _clean_number(value_line)
        if number is not None:
            return number

    for label in labels:
        match = re.search(
            rf"(?is){label}[^0-9\n]*(-?[\d,\s]+(?:\.\d+)?)",
            text,
        )
        if match:
            number = _clean_number(match.group(1))
            if number is not None:
                return number
    return None


def _find_amount(text: str) -> Optional[float]:
    labels = (
        r"total\s*(?:bill|amount|payable|current\s*bill)",
        r"amount\s*payable",
        r"net\s*amount",
        r"bill\s*amount",
        r"total\s*amount",
    )
    amount = _find_number(text, labels)
    if amount is not None:
        return amount

    match = re.search(
        r"(?i)(?:rs\.?|inr|rupees?|[\u20b9])\s*([\d,]+(?:\.\d{1,2})?)",
        text,
    )
    return _clean_number(match.group(1)) if match else None


def _find_units(text: str) -> Optional[float]:
    labels = (
        r"units?\s*(?:consumed|used|billed)",
        r"total\s*(?:kwh|units)",
        r"energy\s*(?:consumed|charges)",
        r"consumption\s*(?:kwh|units)",
    )
    units = _find_number(text, labels)
    if units is not None:
        return units

    match = re.search(
        r"(?i)([\d,]+(?:\.\d+)?)\s*(?:kwh|units?)\b",
        text,
    )
    return _clean_number(match.group(1)) if match else None


def _find_billing_period(text: str) -> Optional[str]:
    labels = (
        r"billing\s*period",
        r"bill\s*period",
        r"period\s*(?:of\s*)?(?:bill|billing)",
        r"bill\s*(?:date|month)",
    )
    value = _find_after_labels(text, labels)
    if value:
        value = re.sub(r"\s+", " ", value).strip(" \t:-")
        if 3 <= len(value) <= 100:
            return value

    match = re.search(
        r"(?i)\b(?:[A-Za-z]{3,9}\s+\d{4}|"
        r"\d{1,2}[\/.-]\d{1,2}[\/.-]\d{2,4})"
        r"\s*(?:to|-|through)\s*"
        r"(?:[A-Za-z]{3,9}\s+\d{4}|"
        r"\d{1,2}[\/.-]\d{1,2}[\/.-]\d{2,4})\b",
        text,
    )
    return match.group(0).strip() if match else None


def _find_tariff(text: str, amount: Optional[float], units: Optional[float]) -> Optional[float]:
    labels = (
        r"average\s*tariff",
        r"effective\s*(?:rate|tariff)",
        r"tariff\s*(?:rate)?",
        r"rate\s*(?:per\s*(?:kwh|unit))",
        r"cost\s*(?:per\s*(?:kwh|unit))",
    )
    tariff = _find_number(text, labels)
    if tariff is not None:
        return tariff
    if amount is not None and units is not None and units > 0:
        implied = amount / units
        if 0.1 <= implied <= 100:
            return round(implied, 2)
    return None


def _looks_like_electricity_bill(text: str) -> bool:
    bill_terms = (
        r"electricity",
        r"energy\s*charges",
        r"kwh",
        r"units?\s*consumed",
        r"meter\s*(?:reading|number)",
        r"consumer\s*(?:number|no)",
        r"billing\s*period",
    )
    lower = text.lower()
    matches = sum(bool(re.search(pattern, lower)) for pattern in bill_terms)
    return matches >= 2


def parse_bill(file_path: str) -> dict:
    """Parse PDF bills; leave image fields for manual review."""
    path = Path(file_path)
    if not path.is_file():
        raise ValueError("Bill file was not found.")
    if path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        return {
            **{field: None for field in FIELD_NAMES},
            "missing_fields": list(FIELD_NAMES),
        }

    text = extract_bill_text(file_path)
    if not _looks_like_electricity_bill(text):
        raise ValueError(
            "This PDF does not appear to be an Indian electricity bill."
        )

    units = _find_units(text)
    amount = _find_amount(text)
    billing_period = _find_billing_period(text)
    previous_reading = _find_number(
        text,
        (
            r"previous\s*(?:meter\s*)?(?:reading|units)",
            r"old\s*(?:meter\s*)?reading",
            r"opening\s*(?:meter\s*)?reading",
        ),
    )
    current_reading = _find_number(
        text,
        (
            r"current\s*(?:meter\s*)?(?:reading|units)",
            r"present\s*(?:meter\s*)?reading",
            r"closing\s*(?:meter\s*)?reading",
        ),
    )
    tariff = _find_tariff(text, amount, units)

    missing_fields = [
        field
        for field, value in (
            ("units", units),
            ("amount", amount),
            ("billing_period", billing_period),
            ("previous_reading", previous_reading),
            ("current_reading", current_reading),
            ("tariff", tariff),
        )
        if value is None
    ]

    if units is not None and not (1 <= units <= 100_000):
        raise ValueError("Invalid bill units: units must be between 1 and 100,000 kWh.")
    if amount is not None and not (1 <= amount <= 10_000_000):
        raise ValueError("Invalid bill amount: amount is outside a sane range.")
    if tariff is not None and not (0.1 <= tariff <= 100):
        raise ValueError("Invalid tariff: tariff must be between Rs 0.10 and Rs 100 per unit.")
    if (
        units is not None
        and units > 0
        and amount is not None
        and not (0.5 <= amount / units <= 50)
    ):
        raise ValueError(
            "Invalid bill: cost per unit is outside the expected range of Rs 0.50 to Rs 50."
        )
    if previous_reading is not None and not (0 <= previous_reading <= 10_000_000):
        raise ValueError("Invalid previous meter reading.")
    if current_reading is not None and not (0 <= current_reading <= 10_000_000):
        raise ValueError("Invalid current meter reading.")
    if (
        previous_reading is not None
        and current_reading is not None
        and previous_reading >= current_reading
    ):
        raise ValueError(
            "Invalid meter readings: previous reading must be less than current reading."
        )

    return {
        "units": units,
        "amount": amount,
        "billing_period": billing_period,
        "previous_reading": previous_reading,
        "current_reading": current_reading,
        "tariff": tariff,
        "missing_fields": missing_fields,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python backend/bill_parser.py <bill.pdf>")
    print(parse_bill(sys.argv[1]))
