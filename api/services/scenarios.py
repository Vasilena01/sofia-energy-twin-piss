"""What-if scenarios: retrofit and PV."""
from __future__ import annotations

from api.core.config import settings
from api.models.schemas import PvScenarioResult, ScenarioResult
from api.services import pv as pv_srv


def payback(investment_eur: float, annual_savings_eur: float) -> float | None:
    if annual_savings_eur <= 0:
        return None
    return round(investment_eur / annual_savings_eur, 2)


def apply_retrofit(
    building_id: int,
    base_energy_kwh_y: float,
    floor_area_m2: float,
    improvement_pct: float,
    unit_cost_eur_per_m2: float,
) -> ScenarioResult:
    improvement_pct = max(0.0, min(improvement_pct, 0.9))
    new_energy = base_energy_kwh_y * (1.0 - improvement_pct)
    saved_kwh = base_energy_kwh_y - new_energy
    saved_eur = saved_kwh * settings.price_eur_per_kwh
    saved_co2 = saved_kwh * settings.emission_factor_kg_per_kwh
    investment = (floor_area_m2 or 0.0) * unit_cost_eur_per_m2
    return ScenarioResult(
        building_id=building_id,
        base_energy_kwh_y=round(base_energy_kwh_y, 2),
        new_energy_kwh_y=round(new_energy, 2),
        saved_kwh_y=round(saved_kwh, 2),
        saved_eur_y=round(saved_eur, 2),
        saved_co2_kg_y=round(saved_co2, 2),
        investment_eur=round(investment, 2),
        payback_years=payback(investment, saved_eur),
    )


def apply_pv(
    building_id: int,
    roof_area_m2: float,
    ghi_annual_kwh_m2: float,
    roof_coverage: float,
    panel_efficiency: float,
    performance_ratio: float,
    orientation_factor: float,
    unit_cost_eur_per_kwp: float,
) -> PvScenarioResult:
    inputs = pv_srv.PvInputs(
        roof_area_m2=roof_area_m2 or 0.0,
        ghi_annual_kwh_m2=ghi_annual_kwh_m2,
        roof_coverage=roof_coverage,
        panel_efficiency=panel_efficiency,
        performance_ratio=performance_ratio,
        orientation_factor=orientation_factor,
    )
    pv_kwh = pv_srv.estimate_pv(inputs)
    kwp = pv_srv.installed_kwp(roof_area_m2 or 0.0, roof_coverage)
    saved_eur = pv_kwh * settings.price_eur_per_kwh
    saved_co2 = pv_kwh * settings.emission_factor_kg_per_kwh
    investment = kwp * unit_cost_eur_per_kwp
    return PvScenarioResult(
        building_id=building_id,
        pv_kwh_y=round(pv_kwh, 2),
        installed_kwp=round(kwp, 2),
        saved_eur_y=round(saved_eur, 2),
        saved_co2_kg_y=round(saved_co2, 2),
        investment_eur=round(investment, 2),
        payback_years=payback(investment, saved_eur),
    )
