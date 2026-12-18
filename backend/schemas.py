"""Validated API request and response models."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApplianceInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    watts: float = Field(gt=0, le=30000)
    hours: float = Field(ge=0, le=24)
    quantity: int = Field(default=1, ge=1, le=100)
    days: int = Field(default=30, ge=1, le=31)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("Appliance name must not be blank")
        return value


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bill_units: float = Field(ge=0, le=10_000_000)
    bill_amount: float = Field(ge=0, le=100_000_000)
    tariff: float = Field(ge=0, le=100_000)
    bill_id: Optional[UUID] = None
    analysis_id: Optional[UUID] = None
    appliances: list[ApplianceInput] = Field(min_length=1, max_length=100)


class SimulatedAppliance(ApplianceInput):
    original_hours: Optional[float] = Field(default=None, ge=0, le=24)


class SimulateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bill_units: Optional[float] = Field(default=None, ge=0, le=10_000_000)
    bill_amount: Optional[float] = Field(default=None, ge=0, le=100_000_000)
    tariff: float = Field(ge=0, le=100_000)
    appliances: list[SimulatedAppliance] = Field(min_length=1, max_length=100)


class ApplianceListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    appliances: list[ApplianceInput] = Field(min_length=1, max_length=100)


class ApplianceRecord(ApplianceInput):
    id: str


class ApplianceListResponse(BaseModel):
    saved: bool
    appliances: list[ApplianceRecord]


class Recommendation(BaseModel):
    appliance: str
    action: str
    estimated_savings: float
    reason: Optional[str] = None


class WeeklyPlanItem(BaseModel):
    id: Optional[str] = None
    day: str
    task: str
    completed: bool = False


class WeeklyTaskUpdate(BaseModel):
    completed: bool


class WeeklyTaskUpdateResponse(BaseModel):
    updated: bool


class AnalysisResponse(BaseModel):
    analysis_id: Optional[str] = None
    total_bill_units: float
    estimated_appliance_units: float
    estimated_appliance_cost: float
    recommendations: list[Recommendation]
    weekly_plan: list[WeeklyPlanItem]


class ApplianceCalculation(BaseModel):
    name: str
    watts: float
    hours: float
    quantity: int
    days: int
    units: float


class SimulationResponse(BaseModel):
    estimated_appliance_units: float
    estimated_appliance_cost: float
    estimated_savings: float


class BillUploadResponse(BaseModel):
    bill_id: str
    units: Optional[float] = None
    amount: Optional[float] = None
    billing_period: Optional[str] = None
    previous_reading: Optional[float] = None
    current_reading: Optional[float] = None
    tariff: Optional[float] = None
    missing_fields: list[str]
    storage_error: Optional[str] = None


class BillDownloadResponse(BaseModel):
    url: str
    expires_in: int


class RecommendationsResponse(BaseModel):
    recommendations: list[Recommendation]
    weekly_plan: list[WeeklyPlanItem]
    top_consumers: list[ApplianceCalculation]
    winter_tips: list[str]


class RootResponse(BaseModel):
    service: str
    docs: str


class HealthResponse(BaseModel):
    status: str


class HistoryAnalysis(BaseModel):
    id: str
    user_id: str
    bill_id: Optional[str] = None
    total_units: float
    estimated_appliance_units: float
    estimated_appliance_cost: float
    created_at: Optional[datetime] = None
    recommendations: list[Recommendation] = Field(default_factory=list)
    weekly_plans: list[WeeklyPlanItem] = Field(default_factory=list)
