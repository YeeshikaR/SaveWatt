"""Gemini-backed and rule-based SaveWatt recommendations."""

from __future__ import annotations

import json
import os
import re
import sys

from dotenv import load_dotenv

from prompts import build_recommendation_prompt


load_dotenv()

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "top_consumers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "appliance": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["appliance", "reason"],
            },
        },
        "recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "appliance": {"type": "string"},
                    "action": {"type": "string"},
                    "reason": {"type": "string"},
                    "suggested_hours_reduction": {"type": "number"},
                },
                "required": [
                    "appliance",
                    "action",
                    "reason",
                    "suggested_hours_reduction",
                ],
            },
        },
        "winter_tips": {"type": "array", "items": {"type": "string"}},
        "weekly_plan": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "day": {"type": "string"},
                    "task": {"type": "string"},
                },
                "required": ["day", "task"],
            },
        },
    },
    "required": ["top_consumers", "recommendations", "winter_tips", "weekly_plan"],
}

DEFAULT_WEEKLY_PLAN = [
    {"day": "Monday", "task": "Review heater usage and set a comfortable daily limit."},
    {"day": "Tuesday", "task": "Reduce unnecessary geyser usage."},
    {"day": "Wednesday", "task": "Switch off unused lights."},
    {"day": "Thursday", "task": "Check refrigerator efficiency."},
    {"day": "Friday", "task": "Reduce standby consumption."},
    {"day": "Saturday", "task": "Review appliance usage."},
    {"day": "Sunday", "task": "Check estimated savings."},
]

MONETARY_PATTERNS = (
    r"(?:Rs\.?|INR|rupees?|[\u20b9])\s*-?\d[\d,]*(?:\.\d+)?",
    r"-?\d[\d,]*(?:\.\d+)?\s*(?:rupees?|Rs\.?|INR)",
)


def _strip_monetary_text(value: object) -> object:
    if isinstance(value, str):
        cleaned = value
        for pattern in MONETARY_PATTERNS:
            cleaned = re.sub(pattern, "an energy-saving estimate", cleaned, flags=re.I)
        return re.sub(r"\s+", " ", cleaned).strip()
    if isinstance(value, list):
        return [_strip_monetary_text(item) for item in value]
    if isinstance(value, dict):
        return {
            key: _strip_monetary_text(item)
            for key, item in value.items()
            if key.casefold() not in {"savings", "savings_amount", "cost"}
        }
    return value


def _clean_json_text(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_json(text: str) -> dict:
    parsed = json.loads(_clean_json_text(text))
    if not isinstance(parsed, dict):
        raise ValueError("Gemini did not return a JSON object.")
    return parsed


def _fallback_recommendations(household: dict, calc_results: dict) -> dict:
    appliances = household.get("appliances")
    if not isinstance(appliances, list):
        appliances = []

    ranked = sorted(
        (
            item
            for item in appliances
            if isinstance(item, dict) and float(item.get("watts", 0) or 0) > 0
        ),
        key=lambda item: (
            float(item.get("watts", 0) or 0)
            * float(item.get("hours", 0) or 0)
            * int(item.get("quantity", 1) or 1)
        ),
        reverse=True,
    )
    top_consumers = [
        {
            "appliance": str(item["name"]),
            "reason": "This appliance has a high estimated winter use based on its wattage and usage.",
        }
        for item in ranked[:3]
    ]
    while len(top_consumers) < 3:
        top_consumers.append(
            {
                "appliance": "Household lighting",
                "reason": "Lighting use is worth checking during long winter evenings.",
            }
        )

    recommendations = []
    for item in ranked[:5]:
        name = str(item["name"])
        name_lower = name.casefold()
        hours = float(item.get("hours", 0) or 0)
        reduction = min(0.5, hours)
        if "heater" in name_lower:
            action = "Heat only occupied rooms and lower the thermostat slightly."
        elif "geyser" in name_lower or "water heater" in name_lower:
            action = "Use a timer and reduce hot-water duration while maintaining comfort."
        elif "refrigerator" in name_lower:
            action = "Clean coils and keep door seals efficient without changing safe food temperatures."
        elif "light" in name_lower:
            action = "Switch off lights in unused rooms and use efficient bulbs."
        else:
            action = "Reduce unnecessary operating time while preserving essential use."
        recommendations.append(
            {
                "appliance": name,
                "action": action,
                "reason": "A small, comfortable change may reduce estimated appliance use.",
                "suggested_hours_reduction": reduction,
            }
        )

    while len(recommendations) < 5:
        recommendations.append(
            {
                "appliance": "Household appliance",
                "action": "Switch off unused appliances and review standby use.",
                "reason": "A regular usage review may reduce estimated unnecessary consumption.",
                "suggested_hours_reduction": 0.5,
            }
        )

    return {
        "top_consumers": top_consumers,
        "recommendations": recommendations,
        "winter_tips": [
            "Heat occupied rooms rather than the whole home.",
            "Close doors and curtains to retain warmth.",
            "Use appliance timers while keeping safe operating practices.",
        ],
        "weekly_plan": [dict(item) for item in DEFAULT_WEEKLY_PLAN],
    }


def _validate_and_normalize(
    value: dict,
    household: dict,
) -> dict:
    appliances = household.get("appliances")
    appliance_names = {
        str(item["name"]).strip()
        for item in appliances
        if isinstance(item, dict) and item.get("name")
    } if isinstance(appliances, list) else set()
    appliance_hours = {
        str(item["name"]).strip().casefold(): float(item.get("hours", 0) or 0)
        for item in appliances
        if isinstance(item, dict) and item.get("name")
    } if isinstance(appliances, list) else {}

    top = value.get("top_consumers")
    recommendations = value.get("recommendations")
    winter_tips = value.get("winter_tips")
    weekly_plan = value.get("weekly_plan")
    if not isinstance(top, list) or len(top) != 3:
        raise ValueError("top_consumers must contain exactly 3 items.")
    if not isinstance(recommendations, list) or len(recommendations) != 5:
        raise ValueError("recommendations must contain exactly 5 items.")
    if not isinstance(winter_tips, list):
        raise ValueError("winter_tips must be a list.")
    if not isinstance(weekly_plan, list) or len(weekly_plan) != 7:
        raise ValueError("weekly_plan must contain exactly 7 items.")

    normalized_top = []
    for item in top:
        if not isinstance(item, dict):
            raise ValueError("top_consumers contains an invalid item.")
        name = str(item.get("appliance", "")).strip()
        reason = str(item.get("reason", "")).strip()
        if appliance_names and name not in appliance_names:
            raise ValueError("top_consumers contains an unknown appliance.")
        if not name or not reason:
            raise ValueError("top_consumers items require appliance and reason.")
        normalized_top.append({"appliance": name, "reason": reason})

    normalized_recommendations = []
    for item in recommendations:
        if not isinstance(item, dict):
            raise ValueError("recommendations contains an invalid item.")
        name = str(item.get("appliance", "")).strip()
        action = str(item.get("action", "")).strip()
        reason = str(item.get("reason", "")).strip()
        if appliance_names and name not in appliance_names:
            raise ValueError("recommendations contains an unknown appliance.")
        if not name or not action or not reason:
            raise ValueError("Recommendation items require appliance, action, and reason.")
        try:
            reduction = float(item.get("suggested_hours_reduction", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("suggested_hours_reduction must be numeric.") from exc
        maximum = appliance_hours.get(name.casefold(), 24)
        if reduction < 0 or reduction > maximum:
            raise ValueError("suggested_hours_reduction is outside the appliance usage range.")
        normalized_recommendations.append(
            {
                "appliance": name,
                "action": action,
                "reason": reason,
                "suggested_hours_reduction": round(reduction, 2),
            }
        )

    normalized_tips = [
        str(tip).strip()
        for tip in winter_tips
        if isinstance(tip, str) and tip.strip()
    ]
    if not normalized_tips:
        raise ValueError("winter_tips must contain at least one tip.")

    normalized_plan = []
    expected_days = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday",
    ]
    for index, item in enumerate(weekly_plan):
        if not isinstance(item, dict):
            raise ValueError("weekly_plan contains an invalid item.")
        day = str(item.get("day", "")).strip()
        task = str(item.get("task", "")).strip()
        if day != expected_days[index] or not task:
            raise ValueError("weekly_plan must contain Monday through Sunday in order.")
        normalized_plan.append({"day": day, "task": task})

    normalized = {
        "top_consumers": normalized_top,
        "recommendations": normalized_recommendations,
        "winter_tips": normalized_tips,
        "weekly_plan": normalized_plan,
    }
    return _strip_monetary_text(normalized)  # type: ignore


def _generate_once(household: dict, calc_results: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        contents=build_recommendation_prompt(household, calc_results),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RESPONSE_SCHEMA,
            temperature=0.2,
        ),
    )
    if not getattr(response, "text", None):
        raise ValueError("Gemini returned an empty response.")
    return _parse_json(response.text)


def generate_recommendations(household: dict, calc_results: dict) -> dict:
    """Return validated Gemini recommendations or a safe rule-based fallback."""
    if not isinstance(household, dict) or not isinstance(calc_results, dict):
        return _fallback_recommendations(
            household if isinstance(household, dict) else {},
            calc_results if isinstance(calc_results, dict) else {},
        )

    for _ in range(2):
        try:
            parsed = _generate_once(household, calc_results)
            return _validate_and_normalize(parsed, household)
        except Exception:
            continue
    return _fallback_recommendations(household, calc_results)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(generate_recommendations(
            {
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [
                    {"name": "Room Heater", "watts": 2000, "hours": 4, "quantity": 1},
                    {"name": "Geyser", "watts": 2000, "hours": 1, "quantity": 1},
                ],
                "preferences": {"comfort": "preserve", "winter": True},
            },
            {
                "estimated_appliance_units": 300,
                "estimated_appliance_cost": 2400,
                "per_appliance": [
                    {"name": "Room Heater", "units": 240, "cost": 1920},
                ],
            },
        ), ensure_ascii=False, indent=2))
    else:
        result = generate_recommendations(
            {
                "bill_units": 420,
                "bill_amount": 3500,
                "tariff": 8,
                "appliances": [{"name": "Room Heater", "watts": 2000, "hours": 4, "quantity": 1}],
                "preferences": {"comfort": "preserve"},
            },
            {"estimated_appliance_units": 240, "estimated_appliance_cost": 1920},
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
