"""Load buildings for the pilot area into PostGIS.

Order:
  1) Overpass API (direct POST with retries + endpoint rotation)
  2) synthetic pseudo-realistic fallback (block grid) — demo only

No local cache — the project must run on any machine without pre-shipped data.
"""
from __future__ import annotations

import time
from typing import Iterable

import geopandas as gpd
import requests
from shapely.geometry import MultiPolygon, Polygon, box
from sqlalchemy import text

from api.core.config import settings
from api.core.db import session_scope
from api.models.orm import Typology

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def _period_for_year(year: int | None) -> str:
    if year is None:
        return "unknown"
    if year < 1960:
        return "pre-1960"
    if year < 1990:
        return "1960-1990"
    if year < 2010:
        return "1990-2010"
    return "post-2010"


def _detect_use_type(tags: dict) -> str:
    bval = str(tags.get("building") or "").lower()
    if bval in {"school", "university", "kindergarten"}:
        return "school"
    if bval in {"hospital", "clinic"}:
        return "hospital"
    if bval in {"office", "commercial", "retail"}:
        return "office"
    if bval in {"public", "government", "civic"}:
        return "public"
    return "residential"


def _floors_from(tags: dict) -> int | None:
    v = tags.get("building:levels")
    try:
        if v is not None and str(v).strip():
            return int(float(str(v).split(" ")[0]))
    except Exception:
        return None
    return None


def _height_from(tags: dict, floors: int | None) -> float:
    h = tags.get("height")
    try:
        if h is not None and str(h).strip():
            return float(str(h).split(" ")[0])
    except Exception:
        pass
    if floors:
        return float(floors) * 3.0
    return 9.0


# ---------- Geocoding ----------

def nominatim_bbox(place: str) -> tuple[float, float, float, float]:
    """Return (south, west, north, east) bbox in WGS84 for the given place."""
    r = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": place, "format": "json", "limit": 1, "polygon_geojson": 0},
        headers={"User-Agent": "urban-twin-student-project/0.1"},
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    if not data:
        raise RuntimeError(f"Nominatim: no results for '{place}'")
    bb = data[0]["boundingbox"]  # [south, north, west, east] as strings
    south, north, west, east = float(bb[0]), float(bb[1]), float(bb[2]), float(bb[3])
    return south, west, north, east


# ---------- Overpass ----------

def overpass_fetch_buildings(bbox: tuple[float, float, float, float]) -> list[dict]:
    south, west, north, east = bbox
    query = (
        "[out:json][timeout:180];\n"
        f"(way['building']({south},{west},{north},{east});\n"
        f" relation['building']({south},{west},{north},{east}););\n"
        "out geom;"
    )

    last_err: Exception | None = None
    for ep in OVERPASS_ENDPOINTS:
        for attempt in range(1, 4):
            try:
                print(f"[osm] endpoint={ep} attempt={attempt}")
                r = requests.post(ep, data={"data": query}, timeout=180)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                    return r.json().get("elements", [])
                last_err = RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                print(f"[osm] got: {last_err}")
            except Exception as e:  # noqa: BLE001
                last_err = e
                print(f"[osm] error: {e!r}")
            wait = 10 * attempt
            print(f"[osm] sleeping {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"all overpass endpoints failed: {last_err!r}")


def elements_to_rows(elements: Iterable[dict]) -> list[dict]:
    rows = []
    for el in elements:
        if el.get("type") != "way":
            # relations: take outer rings from members
            if el.get("type") == "relation":
                outer_rings: list[list] = []
                for m in el.get("members", []):
                    if m.get("role") == "outer" and m.get("geometry"):
                        coords = [(n["lon"], n["lat"]) for n in m["geometry"]]
                        if len(coords) >= 4:
                            outer_rings.append(coords)
                polygons: list[Polygon] = []
                for ring in outer_rings:
                    if ring[0] != ring[-1]:
                        ring = ring + [ring[0]]
                    try:
                        polygons.append(Polygon(ring))
                    except Exception:
                        pass
                if not polygons:
                    continue
                geom = polygons[0] if len(polygons) == 1 else MultiPolygon(polygons)
            else:
                continue
        else:
            geom_pts = el.get("geometry") or []
            if len(geom_pts) < 4:
                continue
            coords = [(p["lon"], p["lat"]) for p in geom_pts]
            if coords[0] != coords[-1]:
                coords.append(coords[0])
            try:
                geom = Polygon(coords)
            except Exception:
                continue
        tags = el.get("tags") or {}
        rows.append({"osm_id": str(el.get("id")), "tags": tags, "geom": geom})
    return rows


# ---------- Offline fallback ----------

def synthetic_buildings(bbox: tuple[float, float, float, float], n: int = 300) -> list[dict]:
    """Generate a pseudo-realistic layout of buildings inside bbox.

    Streets form a grid; buildings sit in blocks between streets, with
    varying sizes and occasional gaps. Better than the earlier uniform grid.
    """
    import random

    rnd = random.Random(42)
    south, west, north, east = bbox
    if not (south and west and north and east) or south >= north or west >= east:
        south, west, north, east = 42.665, 23.305, 42.690, 23.345

    # Grid of streets (6x6 blocks per area)
    block_lat = (north - south) / 6.0
    block_lon = (east - west) / 6.0
    street_pad_lat = block_lat * 0.08
    street_pad_lon = block_lon * 0.08

    rows: list[dict] = []
    oid = 0
    for bi in range(6):
        for bj in range(6):
            b_south = south + bi * block_lat + street_pad_lat
            b_north = south + (bi + 1) * block_lat - street_pad_lat
            b_west = west + bj * block_lon + street_pad_lon
            b_east = west + (bj + 1) * block_lon - street_pad_lon

            # per block: variable number of buildings (4..12)
            per_block = rnd.randint(4, 12)
            cols = rnd.choice([2, 3, 4])
            rows_n = max(1, per_block // cols)
            cell_lat = (b_north - b_south) / rows_n
            cell_lon = (b_east - b_west) / cols

            for ii in range(rows_n):
                for jj in range(cols):
                    if len(rows) >= n and n > 0:
                        break
                    if rnd.random() < 0.12:  # 12% empty lots
                        continue
                    cy = b_south + (ii + 0.5) * cell_lat
                    cx = b_west + (jj + 0.5) * cell_lon
                    # jitter + variable size
                    dy = cell_lat * rnd.uniform(0.45, 0.75)
                    dx = cell_lon * rnd.uniform(0.45, 0.75)
                    cx += (rnd.random() - 0.5) * cell_lon * 0.1
                    cy += (rnd.random() - 0.5) * cell_lat * 0.1
                    poly = box(cx - dx / 2, cy - dy / 2, cx + dx / 2, cy + dy / 2)

                    # Realistic distribution of building types
                    roll = rnd.random()
                    if roll < 0.75:
                        btype = "residential"
                    elif roll < 0.85:
                        btype = "office"
                    elif roll < 0.92:
                        btype = "retail"
                    elif roll < 0.97:
                        btype = "school"
                    else:
                        btype = "public"

                    floors = rnd.choices([2, 3, 4, 5, 6, 8, 10, 12], weights=[1, 3, 4, 5, 4, 3, 2, 1])[0]
                    year = rnd.choice([1955, 1965, 1975, 1985, 1995, 2005, 2015, 2020])
                    oid += 1
                    rows.append(
                        {
                            "osm_id": f"synthetic-{oid}",
                            "tags": {
                                "building": btype,
                                "building:levels": str(floors),
                                "start_date": str(year),
                            },
                            "geom": poly,
                        }
                    )
    return rows


# ---------- Main ----------

def main() -> None:
    place = settings.pilot_place
    print(f"[osm] pilot_place={place}")

    print(f"[osm] geocoding: {place}")
    try:
        bbox = nominatim_bbox(place)
    except Exception as e:  # noqa: BLE001
        print(f"[osm] nominatim failed: {e!r}; using Sofia Lozenets bbox")
        bbox = (42.665, 23.305, 42.690, 23.345)
    print(f"[osm] bbox s,w,n,e = {bbox}")

    try:
        elements = overpass_fetch_buildings(bbox)
        raw = elements_to_rows(elements)
        if not raw:
            raise RuntimeError("no building elements returned")
        source = "overpass"
    except Exception as e:  # noqa: BLE001
        print(f"[osm] WARNING: overpass failed ({e!r}); using synthetic fallback")
        raw = synthetic_buildings(bbox, n=300)
        source = "synthetic"

    print(f"[osm] got {len(raw)} buildings (source={source})")

    # Compute metric area in EPSG:32635
    polys = [r["geom"] for r in raw]
    gdf = gpd.GeoDataFrame({"i": range(len(polys))}, geometry=polys, crs="EPSG:4326")
    metric = gdf.to_crs(epsg=32635)

    rows_out = []
    for i, r in enumerate(raw):
        tags = r["tags"]
        floors = _floors_from(tags)
        height = _height_from(tags, floors)
        if not floors:
            floors = max(1, int(round(height / 3.0)))
        use_type = _detect_use_type(tags)
        try:
            year = int(float(str(tags.get("start_date") or "0").split("-")[0])) or None
        except Exception:
            year = None
        area = float(metric.geometry.iloc[i].area)
        rows_out.append(
            {
                "osm_id": r["osm_id"],
                "wkt": r["geom"].wkt,
                "height_m": height,
                "floors": floors,
                "use_type": use_type,
                "floor_area_m2": area * floors,
                "roof_area_m2": area,
                "year_built": year,
            }
        )

    print(f"[osm] prepared {len(rows_out)} building rows")

    with session_scope() as db:
        db.execute(text("DELETE FROM results"))
        db.execute(text("DELETE FROM buildings"))
        typologies = db.query(Typology).all()
        typo_map = {(t.period, t.use_type): t.id for t in typologies}
        for r in rows_out:
            period = _period_for_year(r["year_built"])
            typo_id = (
                typo_map.get((period, r["use_type"]))
                or typo_map.get(("unknown", r["use_type"]))
                or typo_map.get((period, "residential"))
                or next(iter(typo_map.values()), None)
            )
            db.execute(
                text(
                    """
                    INSERT INTO buildings
                        (osm_id, geom, height_m, floors, use_type,
                         floor_area_m2, roof_area_m2, year_built, typology_id)
                    VALUES
                        (:osm_id, ST_GeomFromText(:geom, 4326), :height, :floors, :use_type,
                         :fa, :ra, :year, :typo)
                    """
                ),
                {
                    "osm_id": r["osm_id"],
                    "geom": r["wkt"],
                    "height": r["height_m"],
                    "floors": r["floors"],
                    "use_type": r["use_type"],
                    "fa": r["floor_area_m2"],
                    "ra": r["roof_area_m2"],
                    "year": r["year_built"],
                    "typo": typo_id,
                },
            )
    print("[osm] inserted into PostGIS")


if __name__ == "__main__":
    main()
