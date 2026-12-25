"""Checks of the option models against known values. Run: pytest"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models import aligned_steps, black_scholes_call, esop_hull_white_lattice, esop_monte_carlo  # noqa: E402

BASE = dict(S=100, K=100, T=7, vesting_years=3, r=0.065, sigma=0.35, q=0.01)


def tree(**changes):
    p = {**BASE, "early_exercise_multiple": 2.0, **changes}
    steps = aligned_steps(p["S"], p["K"], p["T"], p["vesting_years"], p["sigma"], p["early_exercise_multiple"])
    return esop_hull_white_lattice(**p, steps=steps)


def test_base_case_matches_the_value_from_a_separate_grid_method():
    assert tree()["fair_value"] == pytest.approx(40.63, abs=0.02)


def test_leaving_before_vesting_changes_the_count_not_the_fair_value():
    few, many = tree(pre_vesting_forfeiture_rate=0.0), tree(pre_vesting_forfeiture_rate=0.20)
    assert few["fair_value"] == many["fair_value"]
    assert many["expected_cost_per_grant"] == pytest.approx(many["fair_value"] * math.exp(-0.6), abs=0.01)


def test_without_early_exercise_the_tree_gives_black_scholes():
    value = tree(early_exercise_multiple=1e6, post_vesting_turnover_rate=0.0)["fair_value"]
    assert value == pytest.approx(black_scholes_call(100, 100, 7, 0.065, 0.35, 0.01), abs=0.10)


@pytest.mark.parametrize("multiple", [1.5, 2.0, 2.5, 3.0])
def test_aligned_steps_put_a_tree_price_on_the_exercise_level(multiple):
    steps = aligned_steps(100, 100, 7, 3, 0.35, multiple)
    moves = math.log(multiple) / (0.35 * math.sqrt(7 / steps))
    assert moves == pytest.approx(round(moves), abs=0.05) and steps >= 290


def test_simulation_agrees_with_the_tree():
    result = esop_monte_carlo(**BASE)
    assert abs(result["fair_value"] - tree()["fair_value"]) < 3 * result["standard_error"]
    shares = [v for k, v in result.items() if k.endswith("_pct")]
    assert len(shares) == 6 and sum(shares) == pytest.approx(100, abs=0.05)
