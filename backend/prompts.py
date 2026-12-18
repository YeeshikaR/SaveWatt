"""Prompt templates for SaveWatt Gemini recommendations."""

import json


SYSTEM_INSTRUCTION = (
    "You are the SaveWatt AI energy advisor. Give practical, safe, household-specific "
    "winter energy recommendations. Preserve comfort and never recommend unsafe electrical "
    "work or appliance alterations. Bill units and appliance estimates are separate numbers: "
    "always describe appliance usage as estimated. "
    "Never include rupee, INR, currency, or monetary savings figures. "
    "Only output an hour-reduction suggestion; SaveWatt calculates money savings in Python."
)


def build_recommendation_prompt(household: dict, calc_results: dict) -> str:
    """Build a strict-JSON recommendation prompt."""
    prompt = {
        "task": "Generate SaveWatt household energy recommendations.",
        "household": household,
        "calculated_estimates": calc_results,
        "strict_output": {
            "top_consumers": "Exactly 3 objects: appliance, reason.",
            "recommendations": (
                "Exactly 5 objects: appliance, action, reason, "
                "suggested_hours_reduction."
            ),
            "winter_tips": "An array of practical winter comfort tips.",
            "weekly_plan": "Exactly 7 objects for Monday through Sunday: day, task.",
        },
        "rules": [
            "Use only appliance names supplied in the household appliance list.",
            "Output appliance consumption as estimated, never as a meter reading.",
            "suggested_hours_reduction must be a number from 0 to the appliance's daily hours.",
            "Keep suggestions safe and comfort-preserving.",
            "Do not include rupees, Rs, INR, ₹, currency symbols, or monetary savings numbers.",
            "Do not include a field named savings or savings_amount.",
            "Return JSON only, with no markdown or explanation.",
        ],
    }
    return (
        SYSTEM_INSTRUCTION
        + "\n\nINPUT_JSON:\n"
        + json.dumps(prompt, ensure_ascii=False, indent=2)
    )
