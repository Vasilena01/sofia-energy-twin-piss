"""Unit tests for the optimize service (skipped if CBC solver unavailable)."""
from __future__ import annotations

import pytest

from api.services.optimize import Candidate, knapsack_select, topsis_rank


def _has_cbc() -> bool:
    try:
        import pyomo.environ as pyo

        return pyo.SolverFactory("cbc").available(exception_flag=False)
    except Exception:
        return False


@pytest.mark.skipif(not _has_cbc(), reason="CBC solver not available in this env")
def test_knapsack_picks_best_under_budget():
    cands = [
        Candidate(building_id=1, investment_eur=100, benefit=10),
        Candidate(building_id=2, investment_eur=200, benefit=30),
        Candidate(building_id=3, investment_eur=150, benefit=20),
    ]
    picked = knapsack_select(cands, budget_eur=300)
    ids = sorted(c.building_id for c in picked)
    assert ids == [2, 3]


def test_topsis_rank_orders_by_ratio_fallback():
    # topsis_rank falls back to benefit/investment when skcriteria unavailable
    cands = [
        Candidate(building_id=1, investment_eur=100, benefit=10),  # 0.10
        Candidate(building_id=2, investment_eur=100, benefit=50),  # 0.50
        Candidate(building_id=3, investment_eur=100, benefit=25),  # 0.25
    ]
    rank = topsis_rank(cands)
    assert rank[0] == 2
    assert rank[-1] == 1
