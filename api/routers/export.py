"""/export endpoint — CSV or GeoJSON of base results."""
from __future__ import annotations

import csv
import io
import json

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.core.db import get_session
from api.models.orm import Building, Result

router = APIRouter(prefix="/export", tags=["export"])


@router.get("", summary="Export base results")
def export(
    format: str = Query("csv", pattern="^(csv|geojson)$"),
    db: Session = Depends(get_session),
):
    rows = db.execute(
        select(
            Building.id,
            Building.use_type,
            Building.floors,
            Building.floor_area_m2,
            Building.roof_area_m2,
            Building.year_built,
            Result.energy_kwh_y,
            Result.pv_kwh_y,
            Result.cost_eur_y,
            Result.co2_kg_y,
            func.ST_AsGeoJSON(Building.geom).label("geom_json"),
        )
        .join(Result, Result.building_id == Building.id, isouter=True)
        .where((Result.scenario_id.is_(None)) | (Result.id.is_(None)))
    ).all()

    if format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(
            [
                "id",
                "use_type",
                "floors",
                "floor_area_m2",
                "roof_area_m2",
                "year_built",
                "energy_kwh_y",
                "pv_kwh_y",
                "cost_eur_y",
                "co2_kg_y",
            ]
        )
        for r in rows:
            w.writerow(
                [
                    r.id,
                    r.use_type,
                    r.floors,
                    r.floor_area_m2,
                    r.roof_area_m2,
                    r.year_built,
                    r.energy_kwh_y,
                    r.pv_kwh_y,
                    r.cost_eur_y,
                    r.co2_kg_y,
                ]
            )
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=urban_twin_export.csv"},
        )

    features = []
    for r in rows:
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(r.geom_json) if r.geom_json else None,
                "properties": {
                    "id": r.id,
                    "use_type": r.use_type,
                    "floors": r.floors,
                    "floor_area_m2": r.floor_area_m2,
                    "roof_area_m2": r.roof_area_m2,
                    "year_built": r.year_built,
                    "energy_kwh_y": r.energy_kwh_y,
                    "pv_kwh_y": r.pv_kwh_y,
                    "cost_eur_y": r.cost_eur_y,
                    "co2_kg_y": r.co2_kg_y,
                },
            }
        )
    fc = {"type": "FeatureCollection", "features": features}
    return Response(
        content=json.dumps(fc),
        media_type="application/geo+json",
        headers={"Content-Disposition": "attachment; filename=urban_twin_export.geojson"},
    )
