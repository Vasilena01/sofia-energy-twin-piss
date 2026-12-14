"""/admin endpoints — reload ETL with a different pilot place."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from api.core.security import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


# Track state of the last reload so the UI can poll progress.
_state: dict = {"running": False, "last_place": None, "last_status": "idle", "last_error": None}


def _do_reload(place: str) -> None:
    """Run ETL (OSM + climate + base compute) for the given place."""
    import importlib
    import os

    os.environ["PILOT_PLACE"] = place
    _state.update({"running": True, "last_place": place, "last_status": "running", "last_error": None})
    try:
        # Reload config so load_osm picks up the new PILOT_PLACE
        from api.core import config as cfg_mod

        importlib.reload(cfg_mod)

        from etl import compute_base, load_meteo, load_osm

        importlib.reload(load_osm)
        importlib.reload(load_meteo)
        importlib.reload(compute_base)

        load_osm.main()
        load_meteo.main()
        compute_base.main()
        _state["last_status"] = "done"
    except Exception as e:  # noqa: BLE001
        _state["last_status"] = "error"
        _state["last_error"] = repr(e)
    finally:
        _state["running"] = False


@router.post("/reload", dependencies=[Depends(require_admin)])
def reload_area(
    bg: BackgroundTasks,
    place: str = Query(..., description="Place name resolvable by Nominatim, e.g. 'Mladost, Sofia, Bulgaria'"),
):
    if _state["running"]:
        raise HTTPException(status_code=409, detail="Reload already running")
    bg.add_task(_do_reload, place)
    return {"queued": True, "place": place}


@router.get("/status")
def status():
    return _state
