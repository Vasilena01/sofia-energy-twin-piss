"""Orchestrate full ETL: schema -> typology -> OSM -> meteo -> base results."""
from __future__ import annotations

import time

from etl import compute_base, create_schema, load_meteo, load_osm, load_typology


def _retry(fn, attempts: int = 10, delay: float = 2.0, label: str = ""):
    last = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"[{label}] attempt {i+1}/{attempts} failed: {e!r}")
            time.sleep(delay)
    raise last  # type: ignore[misc]


def main() -> None:
    _retry(create_schema.main, label="schema")
    load_typology.main()
    load_osm.main()
    load_meteo.main()
    compute_base.main()
    print("[run_all] done.")


if __name__ == "__main__":
    main()
