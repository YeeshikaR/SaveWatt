"""SaveWatt FastAPI application."""

import importlib
import logging
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from postgrest.exceptions import APIError

load_dotenv()

import database
from calculator import calculate_cost, calculate_energy, calculate_savings
from database import DatabaseConfigurationError
from schemas import (
    ApplianceListRequest,
    ApplianceListResponse,
    AnalysisResponse,
    AnalyzeRequest,
    BillDownloadResponse,
    BillUploadResponse,
    HealthResponse,
    HistoryAnalysis,
    RecommendationsResponse,
    RootResponse,
    SimulateRequest,
    SimulationResponse,
    WeeklyTaskUpdate,
    WeeklyTaskUpdateResponse,
)
from storage import (
    StorageError,
    get_bill_url,
    temporary_bill_file,
    upload_bill as upload_bill_to_storage,
    validate_bill_file,
)
from simulator import simulate_usage

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("savewatt")

app = FastAPI(
    title="SaveWatt API",
    description="Household energy estimates, recommendations, and saving plans.",
    version="1.0.0",
)

origins = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}
origins.update(
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
)
vercel_origin = os.getenv("VERCEL_FRONTEND_ORIGIN")
if vercel_origin:
    origins.add(vercel_origin.strip().rstrip("/"))
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUIRED_BILL_FIELDS = (
    "units",
    "amount",
    "billing_period",
    "previous_reading",
    "current_reading",
    "tariff",
)
DEFAULT_WEEKLY_PLAN = [
    "Review heater usage and choose a comfortable daily limit.",
    "Set a geyser timer for your usual routine.",
    "Close doors and curtains before heating a room.",
    "Turn off lights in rooms nobody is using.",
    "Check the geyser thermostat and adjust it if comfortable.",
    "Compare your appliance routine with the plan.",
    "Keep the changes that felt comfortable this week.",
]


def _bill_parser_result(file_path: str) -> dict:
    try:
        parser = importlib.import_module("bill_parser")
    except ModuleNotFoundError as exc:
        if exc.name == "bill_parser":
            logger.info("bill_parser.py is not present; returning editable empty bill fields")
            return {"missing_fields": list(REQUIRED_BILL_FIELDS)}
        logger.exception("Bill parser dependency is unavailable")
        raise HTTPException(status_code=422, detail="Bill parsing is unavailable.") from exc

    try:
        parsed = parser.parse_bill(file_path)
    except Exception as exc:
        logger.exception("Bill parser failed")
        raise HTTPException(status_code=422, detail="The bill file could not be parsed.") from exc

    if not isinstance(parsed, dict):
        raise HTTPException(status_code=422, detail="The bill parser returned an invalid result.")
    parsed_fields = {field: parsed.get(field) for field in REQUIRED_BILL_FIELDS}
    parsed_fields["missing_fields"] = parsed.get(
        "missing_fields",
        [field for field in REQUIRED_BILL_FIELDS if parsed_fields[field] is None],
    )
    return parsed_fields


def _calc_results(request: AnalyzeRequest) -> dict:
    appliance_results = [
        {
            "name": item.name,
            "watts": item.watts,
            "hours": item.hours,
            "quantity": item.quantity,
            "days": item.days,
            "units": calculate_energy(item.watts, item.hours, item.days, item.quantity),
        }
        for item in request.appliances
    ]
    units = round(sum(item["units"] for item in appliance_results), 2)
    return {
        "total_bill_units": request.bill_units,
        "bill_amount": request.bill_amount,
        "tariff": request.tariff,
        "estimated_appliance_units": units,
        "estimated_appliance_cost": calculate_cost(units, request.tariff),
        "appliances": appliance_results,
        "per_appliance": appliance_results,
    }


def _fallback_recommendations(request: AnalyzeRequest) -> list[dict]:
    recommendations = []
    for appliance in request.appliances:
        if appliance.hours <= 0:
            continue
        reduction = min(0.5, appliance.hours)
        recommendations.append(
            {
                "appliance": appliance.name,
                "action": "Reduce unnecessary usage by 30 minutes per day",
                "reason": "A small usage change can reduce estimated appliance energy use.",
                "suggested_hours_reduction": reduction,
            }
        )
    return recommendations[:5]


def _weekly_plan(items: list[dict] | None) -> list[dict]:
    if isinstance(items, list) and items:
        return [
            {
                "id": str(uuid.uuid4()),
                "day": str(item.get("day") or f"Day {index + 1}"),
                "task": str(item.get("task") or ""),
                "completed": False,
            }
            for index, item in enumerate(items[:7])
            if isinstance(item, dict) and item.get("task")
        ]
    return [
        {"id": str(uuid.uuid4()), "day": day, "task": task, "completed": False}
        for day, task in zip(
            ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
            DEFAULT_WEEKLY_PLAN,
        )
    ]


def _recommendations_for(
    request: AnalyzeRequest,
    calc_results: dict,
) -> tuple[list[dict], list[dict], list[str]]:
    try:
        module = importlib.import_module("gemini_ai")
        generated = module.generate_recommendations(
            {
                "bill_units": request.bill_units,
                "bill_amount": request.bill_amount,
                "tariff": request.tariff,
                "appliances": [
                    {
                        "name": item.name,
                        "watts": item.watts,
                        "hours": item.hours,
                        "quantity": item.quantity,
                        "days": item.days,
                    }
                    for item in request.appliances
                ],
                "preferences": {"winter": True, "comfort": "preserve"},
            },
            calc_results,
        )
        if not isinstance(generated, dict):
            raise ValueError("The recommendation module returned an invalid result.")
        suggestions = generated.get("recommendations", [])
        if not isinstance(suggestions, list):
            raise ValueError("The recommendation module returned invalid recommendations.")
        weekly_plan = _weekly_plan(generated.get("weekly_plan"))
        winter_tips = generated.get("winter_tips", [])
        if not isinstance(winter_tips, list):
            winter_tips = []
        winter_tips = [str(tip) for tip in winter_tips if tip]
    except ModuleNotFoundError:
        logger.info("Recommendation module or dependency is unavailable; using rule-based recommendations")
        suggestions = _fallback_recommendations(request)
        weekly_plan = _weekly_plan(None)
        winter_tips = []
    except Exception:
        logger.exception("Recommendation generation failed; using rule-based recommendations")
        suggestions = _fallback_recommendations(request)
        weekly_plan = _weekly_plan(None)
        winter_tips = []

    appliance_by_name = {item.name.casefold(): item for item in request.appliances}
    safe_recommendations = []
    for suggestion in suggestions[:10]:
        if not isinstance(suggestion, dict):
            continue
        appliance_name = str(suggestion.get("appliance") or "").strip()
        appliance = appliance_by_name.get(appliance_name.casefold())
        if appliance is None:
            continue
        try:
            reduction = float(suggestion.get("suggested_hours_reduction", 0))
        except (TypeError, ValueError):
            reduction = 0
        reduction = min(max(reduction, 0), appliance.hours)
        safe_recommendations.append(
            {
                "appliance": appliance.name,
                "action": str(suggestion.get("action") or "Use the appliance more efficiently"),
                "reason": str(suggestion.get("reason") or ""),
                "estimated_savings": calculate_savings(
                    appliance.watts,
                    reduction,
                    appliance.days,
                    appliance.quantity,
                    request.tariff,
                ),
            }
        )
    if not winter_tips:
        winter_tips = [
            "Use heating timers where practical.",
            "Close doors and curtains to retain warmth.",
            "Choose changes that remain comfortable for your household.",
        ]
    return safe_recommendations, weekly_plan, winter_tips


def _persist_analysis(
    request: AnalyzeRequest,
    result: dict,
    recommendations: list[dict],
    weekly_plan: list[dict],
) -> str:
    try:
        recommendation_rows = [
            {
                "id": str(uuid.uuid4()),
                "appliance": item["appliance"],
                "action": item["action"],
                "reason": item.get("reason"),
                "estimated_savings": item["estimated_savings"],
            }
            for item in recommendations
        ]
        weekly_rows = [
            {
                "id": item["id"],
                "day": item["day"],
                "task": item["task"],
                "completed": item["completed"],
            }
            for item in weekly_plan
        ]
        if request.analysis_id:
            updated = database.update_analysis_details(
                database.DEMO_USER_ID,
                str(request.analysis_id),
                recommendation_rows,
                weekly_rows,
            )
            if not updated:
                raise HTTPException(status_code=404, detail="Analysis not found.")
            return str(request.analysis_id)

        return database.save_analysis(
            {
                "id": str(uuid.uuid4()),
                "user_id": database.DEMO_USER_ID,
                "bill_id": str(request.bill_id) if request.bill_id else None,
                "total_units": result["total_bill_units"],
                "estimated_appliance_units": result["estimated_appliance_units"],
                "estimated_appliance_cost": result["estimated_appliance_cost"],
            },
            recommendation_rows,
            weekly_rows,
        )
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/", response_model=RootResponse)
def root() -> dict:
    return {"service": "SaveWatt API", "docs": "/docs"}


@app.get("/api/health", response_model=HealthResponse)
def health() -> dict:
    return {"status": "healthy"}


@app.post("/api/bills/upload", response_model=BillUploadResponse)
def upload_bill(file: UploadFile = File(...)) -> dict:
    data = file.file.read(5 * 1024 * 1024 + 1)
    filename = file.filename or ""
    content_type = file.content_type or ""
    try:
        validate_bill_file(filename, content_type, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    bill_id = str(uuid.uuid4())
    file_path = None
    storage_error = None
    try:
        file_path = upload_bill_to_storage(
            data,
            database.DEMO_USER_ID,
            bill_id,
            content_type,
        )
    except StorageError as exc:
        logger.error("Bill upload failed; continuing with local bill parsing: %s", exc)
        storage_error = str(exc)

    suffix = Path(filename).suffix.lower()
    with temporary_bill_file(data, suffix) as parser_path:
        parsed = _bill_parser_result(parser_path)
    bill_record = {
        "id": bill_id,
        "user_id": database.DEMO_USER_ID,
        **{field: parsed.get(field) for field in REQUIRED_BILL_FIELDS},
        "file_path": file_path,
    }
    try:
        database.save_bill(bill_record)
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"bill_id": bill_id, **parsed, "storage_error": storage_error}


@app.get("/api/bills/{bill_id}/download", response_model=BillDownloadResponse)
def bill_download(bill_id: uuid.UUID) -> dict:
    try:
        bill = database.get_bill(database.DEMO_USER_ID, str(bill_id))
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found.")
    if not bill.get("file_path"):
        raise HTTPException(status_code=409, detail="This bill has no stored file to download.")
    try:
        url = get_bill_url(bill["file_path"])
    except StorageError as exc:
        logger.exception("Private bill download URL creation failed")
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"url": url, "expires_in": 300}


@app.post("/api/appliances", response_model=ApplianceListResponse)
def save_appliance_list(payload: ApplianceListRequest) -> dict:
    records = [
        {
            "id": str(uuid.uuid4()),
            "name": item.name,
            "watts": item.watts,
            "hours": item.hours,
            "quantity": item.quantity,
            "days": item.days,
        }
        for item in payload.appliances
    ]
    try:
        database.save_appliances(database.DEMO_USER_ID, records)
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except APIError as exc:
        logger.exception("Appliance save failed in Supabase")
        if exc.code == "PGRST205":
            detail = (
                "Supabase is missing the SaveWatt database tables. "
                "Apply backend/schema.sql in the Supabase SQL Editor."
            )
        else:
            detail = "Supabase could not save appliances. Check the backend logs."
        raise HTTPException(status_code=503, detail=detail) from exc
    return {"saved": True, "appliances": records}


@app.post("/api/analyze", response_model=AnalysisResponse)
def analyze(request: AnalyzeRequest) -> dict:
    calc_results = _calc_results(request)
    recommendations, weekly_plan, _ = _recommendations_for(request, calc_results)
    result = {
        "total_bill_units": request.bill_units,
        "estimated_appliance_units": calc_results["estimated_appliance_units"],
        "estimated_appliance_cost": calc_results["estimated_appliance_cost"],
        "recommendations": recommendations,
        "weekly_plan": weekly_plan,
    }
    analysis_id = _persist_analysis(request, result, recommendations, weekly_plan)
    return {**result, "analysis_id": analysis_id}


@app.post("/api/recommendations", response_model=RecommendationsResponse)
def recommendations(request: AnalyzeRequest) -> dict:
    calc_results = _calc_results(request)
    recs, weekly_plan, winter_tips = _recommendations_for(request, calc_results)
    _persist_analysis(
        request,
        {
            "total_bill_units": request.bill_units,
            "estimated_appliance_units": calc_results["estimated_appliance_units"],
            "estimated_appliance_cost": calc_results["estimated_appliance_cost"],
        },
        recs,
        weekly_plan,
    )
    return {
        "recommendations": recs,
        "weekly_plan": weekly_plan,
        "top_consumers": sorted(
            calc_results["appliances"], key=lambda item: item["units"], reverse=True
        )[:3],
        "winter_tips": winter_tips,
    }


@app.post("/api/simulate", response_model=SimulationResponse)
def simulate(request: SimulateRequest) -> dict:
    return simulate_usage(request)


@app.patch("/api/weekly-plans/{task_id}", response_model=WeeklyTaskUpdateResponse)
def update_weekly_plan(task_id: uuid.UUID, update: WeeklyTaskUpdate) -> dict:
    try:
        updated = database.update_weekly_task(
            database.DEMO_USER_ID,
            str(task_id),
            update.completed,
        )
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Weekly plan task not found.")
    return {"updated": True}


@app.get("/api/history", response_model=list[HistoryAnalysis])
def history() -> list[dict]:
    try:
        return database.get_history(database.DEMO_USER_ID)
    except DatabaseConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
