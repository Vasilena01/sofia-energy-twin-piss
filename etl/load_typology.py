"""Load TABULA/НСИ-style typology from CSV into Postgres."""
from __future__ import annotations

import csv
from pathlib import Path

from api.core.db import session_scope
from api.models.orm import Typology

DATA = Path("/app/data/typology.csv")


def main() -> None:
    if not DATA.exists():
        # Fallback: local relative path (when run outside Docker)
        alt = Path(__file__).resolve().parent.parent / "data" / "typology.csv"
        if alt.exists():
            path = alt
        else:
            raise FileNotFoundError(f"typology.csv not found at {DATA} or {alt}")
    else:
        path = DATA

    rows: list[dict] = []
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    with session_scope() as db:
        # upsert by (period, use_type)
        existing = {(t.period, t.use_type): t for t in db.query(Typology).all()}
        for r in rows:
            key = (r["period"], r["use_type"])
            t = existing.get(key) or Typology(period=r["period"], use_type=r["use_type"])
            t.spec_consumption_kwh_m2y = float(r["spec_consumption_kwh_m2y"])
            t.u_wall = float(r["u_wall"]) if r.get("u_wall") else None
            t.u_roof = float(r["u_roof"]) if r.get("u_roof") else None
            t.u_window = float(r["u_window"]) if r.get("u_window") else None
            t.notes = r.get("notes") or None
            db.add(t)
    print(f"[typology] loaded {len(rows)} rows")


if __name__ == "__main__":
    main()
