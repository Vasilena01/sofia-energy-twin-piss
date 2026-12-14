"""0/1 knapsack (Pyomo) + multi-criteria ranking (scikit-criteria TOPSIS)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pyomo.environ as pyo


@dataclass
class Candidate:
    building_id: int
    investment_eur: float
    benefit: float  # kWh saved / EUR saved / CO2 saved


def knapsack_select(candidates: list[Candidate], budget_eur: float) -> list[Candidate]:
    """Solve 0/1 knapsack: maximize sum(benefit * x) s.t. sum(invest * x) <= budget."""
    if not candidates:
        return []

    model = pyo.ConcreteModel()
    n = len(candidates)
    model.I = pyo.RangeSet(0, n - 1)
    model.x = pyo.Var(model.I, domain=pyo.Binary)

    invest = {i: max(c.investment_eur, 0.0) for i, c in enumerate(candidates)}
    benefit = {i: max(c.benefit, 0.0) for i, c in enumerate(candidates)}

    model.obj = pyo.Objective(
        expr=sum(benefit[i] * model.x[i] for i in model.I),
        sense=pyo.maximize,
    )
    model.budget = pyo.Constraint(
        expr=sum(invest[i] * model.x[i] for i in model.I) <= budget_eur
    )

    solver = pyo.SolverFactory("cbc")
    solver.solve(model, tee=False)

    picked: list[Candidate] = []
    for i in model.I:
        if pyo.value(model.x[i]) is not None and pyo.value(model.x[i]) > 0.5:
            picked.append(candidates[i])
    return picked


def topsis_rank(candidates: list[Candidate], weights: dict[str, float] | None = None) -> list[int]:
    """Return list of building_ids sorted best->worst using TOPSIS.

    Criteria:
        - benefit (max)
        - investment (min)
    """
    if not candidates:
        return []

    try:
        from skcriteria import mkdm
        from skcriteria.madm import simple
    except Exception:
        # Fallback: simple benefit/cost ratio ranking
        ranked = sorted(
            candidates,
            key=lambda c: (c.benefit / c.investment_eur) if c.investment_eur > 0 else 0.0,
            reverse=True,
        )
        return [c.building_id for c in ranked]

    w = weights or {"benefit": 0.6, "investment": 0.4}
    matrix = np.array(
        [[c.benefit, c.investment_eur] for c in candidates],
        dtype=float,
    )
    dm = mkdm(
        matrix=matrix,
        objectives=["max", "min"],
        weights=[w["benefit"], w["investment"]],
        criteria=["benefit", "investment"],
        alternatives=[str(c.building_id) for c in candidates],
    )
    try:
        from skcriteria.madm.similarity import TOPSIS

        dec = TOPSIS()
    except Exception:
        dec = simple.WeightedSumModel()
    rank = dec.evaluate(dm)
    order = rank.rank_
    pairs = sorted(zip(order, candidates), key=lambda p: p[0])
    return [c.building_id for _, c in pairs]
