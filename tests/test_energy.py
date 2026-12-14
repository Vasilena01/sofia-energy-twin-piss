"""Unit tests for the energy service."""
from __future__ import annotations

import pytest

from api.services.energy import (
    EnergyInputs,
    climate_factor,
    co2_kg,
    cost_eur,
    estimate_energy,
)


def test_climate_factor_default_when_missing():
    assert climate_factor(None) == 1.0
    assert climate_factor(0) == 1.0


def test_climate_factor_scales():
    # 2500 == reference -> 1.0
    assert climate_factor(2500) == pytest.approx(1.0)
    # 5000 -> 2.0
    assert climate_factor(5000) == pytest.approx(2.0)


def test_estimate_energy_basic():
    e = estimate_energy(
        EnergyInputs(spec_consumption_kwh_m2y=200, floor_area_m2=100, hdd_local=2500)
    )
    assert e == pytest.approx(20_000.0)


def test_estimate_energy_scales_with_climate():
    cold = estimate_energy(
        EnergyInputs(spec_consumption_kwh_m2y=200, floor_area_m2=100, hdd_local=5000)
    )
    assert cold == pytest.approx(40_000.0)


def test_cost_and_co2():
    assert cost_eur(1000, 0.12) == pytest.approx(120.0)
    assert co2_kg(1000, 0.42) == pytest.approx(420.0)


def test_zero_area_safe():
    e = estimate_energy(
        EnergyInputs(spec_consumption_kwh_m2y=200, floor_area_m2=0, hdd_local=2500)
    )
    assert e == 0.0
