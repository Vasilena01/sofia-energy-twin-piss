"""Unit tests for the PV service."""
from __future__ import annotations

import pytest

from api.services.pv import PvInputs, estimate_pv, installed_kwp


def test_estimate_pv_basic():
    pv = estimate_pv(
        PvInputs(
            roof_area_m2=100,
            ghi_annual_kwh_m2=1500,
            roof_coverage=0.6,
            panel_efficiency=0.2,
            performance_ratio=0.75,
            orientation_factor=1.0,
        )
    )
    # 100*0.6*1500*0.2*0.75*1.0 = 13500
    assert pv == pytest.approx(13500.0)


def test_installed_kwp():
    assert installed_kwp(100, 0.6) == pytest.approx(9.0)  # 60 * 0.15


def test_zero_roof_safe():
    assert estimate_pv(
        PvInputs(roof_area_m2=0, ghi_annual_kwh_m2=1500)
    ) == 0.0
