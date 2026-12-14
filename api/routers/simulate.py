"""/simulate/* endpoints (what-if retrofit, pv)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.db import get_session
from api.models.orm import Building, Climate, Result
from api.models.schemas import (
    PvScenario,
    PvScenarioResult,
    RetrofitScenario,
    ScenarioResult,
)
from api.services import scenarios as scen_srv

router = APIRouter(prefix="/simulate", tags=["simulate"])


def _buildings(db: Session, ids: list[int] | None) -> list[Building]:
    q = select(Building)
    if ids:
        q = q.where(Building.id.in_(ids))
    return list(db.scalars(q).all())


def _base_energy_map(db: Session) -> dict[int, float]:
    return {
        r.building_id: r.energy_kwh_y or 0.0
        for r in db.scalars(select(Result).where(Result.scenario_id.is_(None))).all()
    }


def _latest_ghi(db: Session) -> float:
    c = db.scalars(select(Climate).order_by(Climate.year.desc()).limit(1)).first()
    if c is None:
        raise HTTPException(status_code=400, detail="No climate data loaded.")
    return c.ghi_annual_kwh_m2


@router.post("/retrofit", response_model=list[ScenarioResult])
def simulate_retrofit(req: RetrofitScenario, db: Session = Depends(get_session)):
    buildings = _buildings(db, req.building_ids)
    if not buildings:
        raise HTTPException(status_code=404, detail="No buildings found.")
    base_map = _base_energy_map(db)
    out: list[ScenarioResult] = []
    for b in buildings:
        base = base_map.get(b.id, 0.0)
        out.append(
            scen_srv.apply_retrofit(
                building_id=b.id,
                base_energy_kwh_y=base,
                floor_area_m2=b.floor_area_m2 or 0.0,
                improvement_pct=req.improvement_pct,
                unit_cost_eur_per_m2=req.unit_cost_eur_per_m2,
            )
        )
    return out


@router.post("/pv", response_model=list[PvScenarioResult])
def simulate_pv(req: PvScenario, db: Session = Depends(get_session)):
    buildings = _buildings(db, req.building_ids)
    if not buildings:
        raise HTTPException(status_code=404, detail="No buildings found.")
    ghi = _latest_ghi(db)
    out: list[PvScenarioResult] = []
    for b in buildings:
        out.append(
            scen_srv.apply_pv(
                building_id=b.id,
                roof_area_m2=b.roof_area_m2 or 0.0,
                ghi_annual_kwh_m2=ghi,
                roof_coverage=req.roof_coverage,
                panel_efficiency=req.panel_efficiency,
                performance_ratio=req.performance_ratio,
                orientation_factor=req.orientation_factor,
                unit_cost_eur_per_kwp=req.unit_cost_eur_per_kwp,
            )
        )
    return out
