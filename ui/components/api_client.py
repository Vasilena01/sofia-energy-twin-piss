"""Thin API client."""
from __future__ import annotations

import os

import requests

BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


def _get(path: str, **params):
    r = requests.get(f"{BASE}{path}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def _post(path: str, json: dict):
    r = requests.post(f"{BASE}{path}", json=json, timeout=120)
    r.raise_for_status()
    return r.json()


def health() -> bool:
    try:
        return _get("/health").get("status") == "ok"
    except Exception:
        return False


def list_buildings(use_type: str | None = None, limit: int = 5000) -> dict:
    params = {"limit": limit}
    if use_type:
        params["use_type"] = use_type
    return _get("/buildings", **params)


def get_building(building_id: int) -> dict:
    return _get(f"/buildings/{building_id}")


def simulate_retrofit(building_ids: list[int] | None, improvement_pct: float, unit_cost: float):
    return _post(
        "/simulate/retrofit",
        {
            "building_ids": building_ids,
            "improvement_pct": improvement_pct,
            "unit_cost_eur_per_m2": unit_cost,
        },
    )


def simulate_pv(building_ids: list[int] | None, coverage: float):
    return _post(
        "/simulate/pv",
        {"building_ids": building_ids, "roof_coverage": coverage},
    )


def optimize(budget_eur: float, objective: str, kind: str, params: dict):
    body = {"budget_eur": budget_eur, "objective": objective, "kind": kind}
    body[kind] = params
    return _post("/optimize", body)


def list_scenarios():
    return _get("/scenarios")


def create_scenario(name: str, kind: str, params: dict):
    return _post("/scenarios", {"name": name, "kind": kind, "params_json": params})


def reload_area(place: str, admin_token: str) -> dict:
    r = requests.post(
        f"{BASE}/admin/reload",
        params={"place": place},
        headers={"Authorization": f"Bearer {admin_token}"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def admin_status() -> dict:
    return _get("/admin/status")
