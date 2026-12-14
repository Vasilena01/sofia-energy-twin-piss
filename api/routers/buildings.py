"""/buildings endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.core.db import get_session
from api.models.orm import Building, Climate, Result
from api.models.schemas import BuildingDetail

router = APIRouter(prefix="/buildings", tags=["buildings"])


def _latest_climate(db: Session) -> Climate | None:
    return db.scalars(select(Climate).order_by(Climate.year.desc()).limit(1)).first()


@router.get("", summary="List buildings as GeoJSON")
def list_buildings(
    use_type: str | None = Query(default=None),
    limit: int = Query(default=5000, ge=1, le=20000),
    db: Session = Depends(get_session),
):
    """Return a GeoJSON FeatureCollection of buildings with their latest base results."""
    q = select(
        Building.id,
        Building.osm_id,
        Building.use_type,
        Building.floors,
        Building.height_m,
        Building.floor_area_m2,
        Building.roof_area_m2,
        Building.year_built,
        func.ST_AsGeoJSON(Building.geom).label("geom_json"),
    )
    if use_type:
        q = q.where(Building.use_type == use_type)
    q = q.limit(limit)
    rows = db.execute(q).all()

    # latest base result per building
    base_results = {
        r.building_id: r
        for r in db.scalars(
            select(Result).where(Result.scenario_id.is_(None))
        ).all()
    }

    import json

    features = []
    for r in rows:
        br = base_results.get(r.id)
        props = {
            "id": r.id,
            "osm_id": r.osm_id,
            "use_type": r.use_type,
            "floors": r.floors,
            "height_m": r.height_m,
            "floor_area_m2": r.floor_area_m2,
            "roof_area_m2": r.roof_area_m2,
            "year_built": r.year_built,
            "energy_kwh_y": getattr(br, "energy_kwh_y", None),
            "pv_kwh_y": getattr(br, "pv_kwh_y", None),
            "cost_eur_y": getattr(br, "cost_eur_y", None),
            "co2_kg_y": getattr(br, "co2_kg_y", None),
        }
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(r.geom_json),
                "properties": props,
            }
        )
    return {"type": "FeatureCollection", "features": features}


@router.get("/{building_id}", response_model=BuildingDetail, summary="Building detail")
def get_building(building_id: int, db: Session = Depends(get_session)):
    b: Building | None = db.get(Building, building_id)
    if b is None:
        raise HTTPException(status_code=404, detail="Building not found")
    br = db.scalars(
        select(Result)
        .where(Result.building_id == building_id, Result.scenario_id.is_(None))
        .limit(1)
    ).first()
    centroid = db.scalar(func.ST_AsGeoJSON(func.ST_Centroid(b.geom)))
    lon = lat = None
    if centroid:
        import json

        g = json.loads(centroid)
        lon, lat = g["coordinates"]

    return BuildingDetail(
        id=b.id,
        osm_id=b.osm_id,
        height_m=b.height_m,
        floors=b.floors,
        use_type=b.use_type,
        floor_area_m2=b.floor_area_m2,
        roof_area_m2=b.roof_area_m2,
        year_built=b.year_built,
        typology_id=b.typology_id,
        energy_kwh_y=getattr(br, "energy_kwh_y", None),
        pv_kwh_y=getattr(br, "pv_kwh_y", None),
        cost_eur_y=getattr(br, "cost_eur_y", None),
        co2_kg_y=getattr(br, "co2_kg_y", None),
        centroid_lon=lon,
        centroid_lat=lat,
    )
