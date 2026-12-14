"""/optimize endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.db import get_session
from api.models.orm import Building, Climate, Result
from api.models.schemas import (
    OptimizeItem,
    OptimizeRequest,
    OptimizeResponse,
    PvScenario,
    RetrofitScenario,
)
from api.services import optimize as opt_srv
from api.services import scenarios as scen_srv

router = APIRouter(prefix="/optimize", tags=["optimize"])


def _latest_ghi(db: Session) -> float:
    c = db.scalars(select(Climate).order_by(Climate.year.desc()).limit(1)).first()
    if c is None:
        raise HTTPException(status_code=400, detail="No climate data loaded.")
    return c.ghi_annual_kwh_m2


def _base_energy_map(db: Session) -> dict[int, float]:
    return {
        r.building_id: r.energy_kwh_y or 0.0
        for r in db.scalars(select(Result).where(Result.scenario_id.is_(None))).all()
    }


def _benefit(objective: str, saved_eur: float, saved_kwh: float, saved_co2: float) -> float:
    if objective == "saved_eur":
        return saved_eur
    if objective == "saved_kwh":
        return saved_kwh
    return saved_co2


@router.post("", response_model=OptimizeResponse)
def optimize(req: OptimizeRequest, db: Session = Depends(get_session)):
    buildings = list(db.scalars(select(Building)).all())
    if not buildings:
        raise HTTPException(status_code=404, detail="No buildings.")

    candidates: list[opt_srv.Candidate] = []

    if req.kind == "retrofit":
        params = req.retrofit or RetrofitScenario()
        base_map = _base_energy_map(db)
        for b in buildings:
            base = base_map.get(b.id, 0.0)
            r = scen_srv.apply_retrofit(
                building_id=b.id,
                base_energy_kwh_y=base,
                floor_area_m2=b.floor_area_m2 or 0.0,
                improvement_pct=params.improvement_pct,
                unit_cost_eur_per_m2=params.unit_cost_eur_per_m2,
            )
            benefit = _benefit(req.objective, r.saved_eur_y, r.saved_kwh_y, r.saved_co2_kg_y)
            candidates.append(
                opt_srv.Candidate(
                    building_id=b.id,
                    investment_eur=r.investment_eur,
                    benefit=benefit,
                )
            )
    else:
        params = req.pv or PvScenario()
        ghi = _latest_ghi(db)
        for b in buildings:
            r = scen_srv.apply_pv(
                building_id=b.id,
                roof_area_m2=b.roof_area_m2 or 0.0,
                ghi_annual_kwh_m2=ghi,
                roof_coverage=params.roof_coverage,
                panel_efficiency=params.panel_efficiency,
                performance_ratio=params.performance_ratio,
                orientation_factor=params.orientation_factor,
                unit_cost_eur_per_kwp=params.unit_cost_eur_per_kwp,
            )
            benefit = _benefit(req.objective, r.saved_eur_y, r.pv_kwh_y, r.saved_co2_kg_y)
            candidates.append(
                opt_srv.Candidate(
                    building_id=b.id,
                    investment_eur=r.investment_eur,
                    benefit=benefit,
                )
            )

    picked = opt_srv.knapsack_select(candidates, req.budget_eur)
    rank_ids = opt_srv.topsis_rank(picked)
    rank_pos = {bid: i + 1 for i, bid in enumerate(rank_ids)}

    items = [
        OptimizeItem(
            building_id=c.building_id,
            investment_eur=round(c.investment_eur, 2),
            benefit=round(c.benefit, 2),
            rank_topsis=rank_pos.get(c.building_id),
        )
        for c in picked
    ]
    items.sort(key=lambda i: (i.rank_topsis or 10**9))

    return OptimizeResponse(
        selected=items,
        total_investment_eur=round(sum(i.investment_eur for i in items), 2),
        total_benefit=round(sum(i.benefit for i in items), 2),
        objective=req.objective,
    )
