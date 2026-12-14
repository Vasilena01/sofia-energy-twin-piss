"""Energy consumption estimation.

Formula:
    E_year = spec_kWh_m2y(typology) * floor_area_m2 * climate_factor
    climate_factor = HDD_local / HDD_ref   (HDD_ref = Sofia 2500 base-18)
"""
from __future__ import annotations

from dataclasses import dataclass

HDD_REFERENCE = 2500.0  # Sofia reference HDD base 18°C


@dataclass
class EnergyInputs:
    spec_consumption_kwh_m2y: float
    floor_area_m2: float
    hdd_local: float | None = None


def climate_factor(hdd_local: float | None) -> float:
    if hdd_local is None or hdd_local <= 0:
        return 1.0
    return hdd_local / HDD_REFERENCE


def estimate_energy(inputs: EnergyInputs) -> float:
    """Return annual consumption in kWh/year."""
    cf = climate_factor(inputs.hdd_local)
    area = max(inputs.floor_area_m2 or 0.0, 0.0)
    return float(inputs.spec_consumption_kwh_m2y * area * cf)


def cost_eur(energy_kwh_y: float, price_eur_per_kwh: float) -> float:
    return energy_kwh_y * price_eur_per_kwh


def co2_kg(energy_kwh_y: float, emission_factor_kg_per_kwh: float) -> float:
    return energy_kwh_y * emission_factor_kg_per_kwh
