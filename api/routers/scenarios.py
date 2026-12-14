"""/scenarios CRUD (saving / loading what-if definitions)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.db import get_session
from api.models.orm import Scenario
from api.models.schemas import ScenarioCreate, ScenarioOut

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioOut])
def list_scenarios(db: Session = Depends(get_session)):
    return list(db.scalars(select(Scenario).order_by(Scenario.created_at.desc())).all())


@router.post("", response_model=ScenarioOut, status_code=201)
def create_scenario(req: ScenarioCreate, db: Session = Depends(get_session)):
    s = Scenario(name=req.name, kind=req.kind, params_json=req.params_json)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/{scenario_id}", status_code=204)
def delete_scenario(scenario_id: int, db: Session = Depends(get_session)):
    s = db.get(Scenario, scenario_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    db.delete(s)
    db.commit()
