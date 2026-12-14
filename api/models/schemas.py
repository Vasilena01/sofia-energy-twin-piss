"""Pydantic schemas for request/response bodies."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BuildingBase(BaseModel):
    id: int
    osm_id: str | None = None
    height_m: float | None = None
    floors: int | None = None
    use_type: str | None = None
    floor_area_m2: float | None = None
    roof_area_m2: float | None = None
    year_built: int | None = None
    typology_id: int | None = None


class BuildingDetail(BuildingBase):
    energy_kwh_y: float | None = None
    pv_kwh_y: float | None = None
    cost_eur_y: float | None = None
    co2_kg_y: float | None = None
    centroid_lon: float | None = None
    centroid_lat: float | None = None


class RetrofitScenario(BaseModel):
    building_ids: list[int] | None = Field(default=None, description="If omitted, run for all buildings.")
    improvement_pct: float = Field(0.35, ge=0.0, le=0.9, description="Fraction of energy saved (0–0.9).")
    unit_cost_eur_per_m2: float = Field(80.0, description="Investment per m2 of floor area.")


class PvScenario(BaseModel):
    building_ids: list[int] | None = None
    roof_coverage: float = Field(0.6, ge=0.0, le=1.0)
    panel_efficiency: float = Field(0.18, ge=0.05, le=0.3)
    performance_ratio: float = Field(0.75, ge=0.3, le=0.95)
    orientation_factor: float = Field(0.9, ge=0.5, le=1.0)
    unit_cost_eur_per_kwp: float = Field(900.0)


class ScenarioResult(BaseModel):
    building_id: int
    base_energy_kwh_y: float
    new_energy_kwh_y: float
    saved_kwh_y: float
    saved_eur_y: float
    saved_co2_kg_y: float
    investment_eur: float
    payback_years: float | None


class PvScenarioResult(BaseModel):
    building_id: int
    pv_kwh_y: float
    installed_kwp: float
    saved_eur_y: float
    saved_co2_kg_y: float
    investment_eur: float
    payback_years: float | None


class OptimizeRequest(BaseModel):
    budget_eur: float = Field(..., gt=0)
    objective: Literal["saved_eur", "saved_kwh", "saved_co2"] = "saved_eur"
    kind: Literal["retrofit", "pv"] = "retrofit"
    retrofit: RetrofitScenario | None = None
    pv: PvScenario | None = None


class OptimizeItem(BaseModel):
    building_id: int
    investment_eur: float
    benefit: float
    rank_topsis: int | None = None


class OptimizeResponse(BaseModel):
    selected: list[OptimizeItem]
    total_investment_eur: float
    total_benefit: float
    objective: str


class ScenarioCreate(BaseModel):
    name: str
    kind: Literal["retrofit", "pv"]
    params_json: dict


class ScenarioOut(BaseModel):
    id: int
    name: str
    kind: str
    params_json: dict
    created_at: datetime

    class Config:
        from_attributes = True
