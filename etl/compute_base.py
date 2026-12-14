"""Precompute base (no-scenario) energy and PV results per building."""
from __future__ import annotations

from sqlalchemy import select, text

from api.core.config import settings
from api.core.db import session_scope
from api.models.orm import Building, Climate, Result
from api.services import energy as energy_srv
from api.services import pv as pv_srv


def main() -> None:
    with session_scope() as db:
        climate = db.scalars(select(Climate).order_by(Climate.year.desc()).limit(1)).first()
        if climate is None:
            print("[base] no climate data; run load_meteo first")
            return
        buildings = list(db.scalars(select(Building)).all())
        print(f"[base] computing for {len(buildings)} buildings")

        # wipe base results
        db.execute(text("DELETE FROM results WHERE scenario_id IS NULL"))

        for b in buildings:
            spec = (b.typology.spec_consumption_kwh_m2y if b.typology else 180.0)
            e = energy_srv.estimate_energy(
                energy_srv.EnergyInputs(
                    spec_consumption_kwh_m2y=spec,
                    floor_area_m2=b.floor_area_m2 or 0.0,
                    hdd_local=climate.hdd_18,
                )
            )
            pv = pv_srv.estimate_pv(
                pv_srv.PvInputs(
                    roof_area_m2=b.roof_area_m2 or 0.0,
                    ghi_annual_kwh_m2=climate.ghi_annual_kwh_m2,
                )
            )
            cost = energy_srv.cost_eur(e, settings.price_eur_per_kwh)
            co2 = energy_srv.co2_kg(e, settings.emission_factor_kg_per_kwh)
            db.add(
                Result(
                    building_id=b.id,
                    scenario_id=None,
                    energy_kwh_y=round(e, 2),
                    pv_kwh_y=round(pv, 2),
                    cost_eur_y=round(cost, 2),
                    co2_kg_y=round(co2, 2),
                )
            )
    print("[base] done")


if __name__ == "__main__":
    main()
