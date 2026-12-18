"""Supabase persistence, with process-local storage for development without credentials."""

import os
import threading
from typing import Optional

from supabase import create_client

DEMO_USER_ID = os.getenv("DEMO_USER_ID", "demo-household")
_client = None
_client_lock = threading.Lock()
_memory_lock = threading.Lock()
_memory = {"bills": [], "appliances": [], "analyses": [], "recommendations": [], "weekly_plans": []}


class DatabaseConfigurationError(RuntimeError):
    """Raised when persistent storage is required but not configured."""


def get_client():
    global _client
    if _client is not None:
        return _client
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not url or not key:
        if os.getenv("APP_ENV", "development").lower() == "production":
            raise DatabaseConfigurationError(
                "SUPABASE_URL and SUPABASE_SERVICE_KEY are required in production."
            )
        return None
    with _client_lock:
        if _client is None:
            _client = create_client(url, key)
    return _client


def _insert(table: str, row: dict) -> dict:
    client = get_client()
    if client is None:
        with _memory_lock:
            _memory[table].append(row)
        return row
    response = client.table(table).insert(row).execute()
    return response.data[0] if response.data else row


def _ensure_demo_user(user_id: str) -> None:
    client = get_client()
    if client is not None:
        client.table("users").upsert(
            {"id": user_id, "name": "Demo Household"},
            on_conflict="id",
        ).execute()


def save_bill(bill: dict) -> dict:
    _ensure_demo_user(bill["user_id"])
    return _insert("bills", bill)


def save_appliances(user_id: str, appliances: list[dict]) -> list[dict]:
    _ensure_demo_user(user_id)
    records = [{**item, "user_id": user_id} for item in appliances]
    client = get_client()
    if client is None:
        with _memory_lock:
            _memory["appliances"] = [
                item for item in _memory["appliances"] if item["user_id"] != user_id
            ] + records
        return records
    client.table("appliances").delete().eq("user_id", user_id).execute()
    response = client.table("appliances").insert(records).execute()
    return response.data or records


def save_analysis(
    analysis: dict,
    recommendations: list[dict],
    weekly_plan: list[dict],
) -> str:
    _ensure_demo_user(analysis["user_id"])
    analysis_row = _insert("analyses", analysis)
    analysis_id = analysis_row["id"]
    recommendation_rows = [
        {**item, "analysis_id": analysis_id, "user_id": analysis["user_id"]}
        for item in recommendations
    ]
    weekly_rows = [
        {**item, "analysis_id": analysis_id, "user_id": analysis["user_id"]}
        for item in weekly_plan
    ]
    if get_client() is None:
        with _memory_lock:
            _memory["recommendations"].extend(recommendation_rows)
            _memory["weekly_plans"].extend(weekly_rows)
    else:
        if recommendation_rows:
            get_client().table("recommendations").insert(recommendation_rows).execute()
        if weekly_rows:
            get_client().table("weekly_plans").insert(weekly_rows).execute()
    return str(analysis_id)


def update_analysis_details(
    user_id: str,
    analysis_id: str,
    recommendations: list[dict],
    weekly_plan: list[dict],
) -> bool:
    recommendation_rows = [
        {**item, "analysis_id": analysis_id, "user_id": user_id}
        for item in recommendations
    ]
    weekly_rows = [
        {**item, "analysis_id": analysis_id, "user_id": user_id}
        for item in weekly_plan
    ]
    client = get_client()
    if client is None:
        with _memory_lock:
            exists = any(
                item["id"] == analysis_id and item["user_id"] == user_id
                for item in _memory["analyses"]
            )
            if not exists:
                return False
            _memory["recommendations"] = [
                item
                for item in _memory["recommendations"]
                if not (item["analysis_id"] == analysis_id and item["user_id"] == user_id)
            ]
            _memory["weekly_plans"] = [
                item
                for item in _memory["weekly_plans"]
                if not (item["analysis_id"] == analysis_id and item["user_id"] == user_id)
            ]
            _memory["recommendations"].extend(recommendation_rows)
            _memory["weekly_plans"].extend(weekly_rows)
            return True

    existing = (
        client.table("analyses")
        .select("id")
        .eq("user_id", user_id)
        .eq("id", analysis_id)
        .maybe_single()
        .execute()
    )
    if not existing.data:
        return False
    client.table("recommendations").delete().eq("user_id", user_id).eq(
        "analysis_id", analysis_id
    ).execute()
    client.table("weekly_plans").delete().eq("user_id", user_id).eq(
        "analysis_id", analysis_id
    ).execute()
    if recommendation_rows:
        client.table("recommendations").insert(recommendation_rows).execute()
    if weekly_rows:
        client.table("weekly_plans").insert(weekly_rows).execute()
    return True


def get_history(user_id: str) -> list[dict]:
    client = get_client()
    if client is None:
        with _memory_lock:
            history = []
            for item in reversed(_memory["analyses"]):
                if item["user_id"] != user_id:
                    continue
                history_item = item.copy()
                history_item["recommendations"] = [
                    recommendation.copy()
                    for recommendation in _memory["recommendations"]
                    if recommendation["analysis_id"] == item["id"]
                    and recommendation["user_id"] == user_id
                ]
                history_item["weekly_plans"] = [
                    weekly_plan.copy()
                    for weekly_plan in _memory["weekly_plans"]
                    if weekly_plan["analysis_id"] == item["id"]
                    and weekly_plan["user_id"] == user_id
                ]
                history.append(history_item)
            return history
    response = (
        client.table("analyses")
        .select("*, recommendations(*), weekly_plans(*)")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def get_bill(user_id: str, bill_id: str) -> Optional[dict]:
    client = get_client()
    if client is None:
        with _memory_lock:
            return next(
                (
                    item.copy()
                    for item in _memory["bills"]
                    if item["user_id"] == user_id and item["id"] == bill_id
                ),
                None,
            )
    response = (
        client.table("bills")
        .select("id, user_id, file_path")
        .eq("user_id", user_id)
        .eq("id", bill_id)
        .maybe_single()
        .execute()
    )
    return response.data


def update_weekly_task(user_id: str, task_id: str, completed: bool) -> bool:
    client = get_client()
    if client is None:
        with _memory_lock:
            for item in _memory["weekly_plans"]:
                if item["user_id"] == user_id and item["id"] == task_id:
                    item["completed"] = completed
                    return True
        return False
    response = (
        client.table("weekly_plans")
        .update({"completed": completed})
        .eq("user_id", user_id)
        .eq("id", task_id)
        .select("id")
        .execute()
    )
    return bool(response.data)
