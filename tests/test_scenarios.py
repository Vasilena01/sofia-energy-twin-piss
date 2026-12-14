"""Unit tests for the scenarios service."""
from __future__ import annotations

import pytest

from api.services.scenarios import apply_pv, apply_retrofit


def test_apply_retrofit_reduces_consumption():
    r = apply_retrofit(
        building_id=1,
        base_energy_kwh_y=100_000,
        floor_area_m2=1_000,
        improvement_pct=0.4,
        unit_cost_eur_per_m2=80.0,
    )
    assert r.new_energy_kwh_y == pytest.approx(60_000.0)
    assert r.saved_kwh_y == pytest.approx(40_000.0)
    assert r.investment_eur == pytest.approx(80_000.0)
    assert r.payback_years is not None


def test_apply_retrofit_zero_savings_no_payback():
    r = apply_retrofit(
        building_id=1,
        base_energy_kwh_y=0,
        floor_area_m2=1_000,
        improvement_pct=0.4,
        unit_cost_eur_per_m2=80.0,
    )
    assert r.payback_years is None


def test_apply_pv():
    r = apply_pv(
        building_id=1,
        roof_area_m2=100,
        ghi_annual_kwh_m2=1500,
        roof_coverage=0.6,
        panel_efficiency=0.2,
        performance_ratio=0.75,
        orientation_factor=1.0,
        unit_cost_eur_per_kwp=900.0,
    )
    assert r.pv_kwh_y == pytest.approx(13500.0)
    assert r.installed_kwp == pytest.approx(9.0)
    assert r.investment_eur == pytest.approx(9.0 * 900.0)
