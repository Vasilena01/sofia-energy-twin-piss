"""Rooftop PV potential estimation (PVGIS-style simplified formula).

    E_pv = GHI * A_roof_usable * eta * PR * f_orient
    installed_kWp = A_roof_usable * 0.15   (rule of thumb, ~150 Wp per m2)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PvInputs:
    roof_area_m2: float
    ghi_annual_kwh_m2: float
    roof_coverage: float = 0.6
    panel_efficiency: float = 0.18
    performance_ratio: float = 0.75
    orientation_factor: float = 0.9


def estimate_pv(inputs: PvInputs) -> float:
    """Return annual PV output in kWh/year."""
    a_usable = max(inputs.roof_area_m2 or 0.0, 0.0) * inputs.roof_coverage
    return float(
        inputs.ghi_annual_kwh_m2
        * a_usable
        * inputs.panel_efficiency
        * inputs.performance_ratio
        * inputs.orientation_factor
    )


def installed_kwp(roof_area_m2: float, roof_coverage: float = 0.6) -> float:
    """Approximate installed capacity (kWp)."""
    a_usable = max(roof_area_m2 or 0.0, 0.0) * roof_coverage
    return a_usable * 0.15  # ~150 Wp / m2
