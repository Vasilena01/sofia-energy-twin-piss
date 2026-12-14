"""Fetch yearly climate (GHI, Tavg, HDD, CDD) for the pilot area centroid from Open-Meteo."""
from __future__ import annotations

import datetime as dt

import requests
from sqlalchemy import select

from api.core.config import settings
from api.core.db import session_scope
from api.models.orm import Building, Climate

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def _centroid_from_buildings(db) -> tuple[float, float] | None:
    from sqlalchemy import func

    row = db.execute(
        select(
            func.ST_X(func.ST_Centroid(func.ST_Collect(Building.geom))).label("lon"),
            func.ST_Y(func.ST_Centroid(func.ST_Collect(Building.geom))).label("lat"),
        )
    ).first()
    if row and row.lon is not None and row.lat is not None:
        return float(row.lon), float(row.lat)
    return None


def fetch_year(lon: float, lat: float, year: int) -> dict:
    start = f"{year}-01-01"
    end = f"{year}-12-31"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "daily": ",".join(
            [
                "shortwave_radiation_sum",
                "temperature_2m_mean",
            ]
        ),
        "timezone": "Europe/Sofia",
    }
    r = requests.get(ARCHIVE_URL, params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def main() -> None:
    year = settings.pilot_year
    with session_scope() as db:
        c = _centroid_from_buildings(db)
        if c is None:
            # fallback — Sofia center
            lon, lat = 23.3219, 42.6977
            print("[meteo] no buildings, using Sofia center fallback")
        else:
            lon, lat = c
        print(f"[meteo] fetching year={year} at ({lon:.4f}, {lat:.4f})")

        try:
            data = fetch_year(lon, lat, year)
        except Exception as e:
            print(f"[meteo] WARNING: fetch failed ({e!r}); using Sofia defaults")
            # Sofia reference year fallback
            ghi_annual = 1450.0  # kWh/m2/yr
            t_avg = 11.0
            hdd = 2500.0
            cdd = 400.0
        else:
            daily = data.get("daily", {})
            swr = daily.get("shortwave_radiation_sum", []) or []  # MJ/m2 per day
            tmean = daily.get("temperature_2m_mean", []) or []
            # MJ/m2 -> kWh/m2 : divide by 3.6
            ghi_annual = round(sum(swr) / 3.6, 2) if swr else 1450.0
            t_avg = round(sum(tmean) / len(tmean), 2) if tmean else 11.0
            hdd = round(sum(max(18 - t, 0) for t in tmean), 2) if tmean else 2500.0
            cdd = round(sum(max(t - 26, 0) for t in tmean), 2) if tmean else 400.0

        existing = db.scalars(
            select(Climate).where(Climate.year == year).limit(1)
        ).first()
        if existing is None:
            existing = Climate(lon=lon, lat=lat, year=year)
        existing.lon = lon
        existing.lat = lat
        existing.ghi_annual_kwh_m2 = ghi_annual
        existing.t_avg_c = t_avg
        existing.hdd_18 = hdd
        existing.cdd_26 = cdd
        db.add(existing)

    print(f"[meteo] stored year={year}: GHI={ghi_annual}, Tavg={t_avg}, HDD={hdd}, CDD={cdd}")


if __name__ == "__main__":
    main()
