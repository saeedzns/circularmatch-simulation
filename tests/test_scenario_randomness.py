"""Milestone 3 preparation: keyed random streams, prefix preservation, common random numbers."""

import dataclasses
import math

import pytest

from circularmatch.config import ModelConfig
from circularmatch.environment import _EXOGENOUS_POLICY_FREE, generate_scenario
from circularmatch.model import CircularMatchModel

SEEDS = (101, 102, 103)
BASE = ModelConfig()


def _by_id(items, key):
    return {getattr(x, key): dataclasses.asdict(x) for x in items}


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize(
    "change", [{"hub_sojourn_weeks": 18}, {"hub_sojourn_weeks": 24}, {"eval_weeks": 60}]
)
def test_longer_horizon_preserves_existing_events(seed, change):
    """Extending the horizon (longer drain or evaluation) keeps every earlier project."""
    short = generate_scenario(BASE, seed)
    long = generate_scenario(dataclasses.replace(BASE, **change), seed)
    assert long.prefix_fingerprint(BASE.total_weeks) == short.fingerprint()
    assert len(long.requests) >= len(short.requests)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("field_name", sorted(_EXOGENOUS_POLICY_FREE))
def test_policy_side_parameters_do_not_change_exogenous_events(seed, field_name):
    value = getattr(BASE, field_name)
    if field_name == "hub_rule":
        new = "strict"
    elif field_name == "hub_locations":
        new = ((50.0, 50.0),)
    elif field_name == "reservation_horizon_weeks":
        new = 2
    else:
        new = value * 2 + 1
    cfg = dataclasses.replace(BASE, **{field_name: new})
    assert cfg.total_weeks == BASE.total_weeks
    assert generate_scenario(cfg, seed).fingerprint() == generate_scenario(BASE, seed).fingerprint()


@pytest.mark.parametrize("seed", SEEDS)
def test_forecast_error_scale_reuses_the_same_random_numbers(seed):
    s0 = generate_scenario(
        dataclasses.replace(BASE, quantity_error_sigma=0.0, mean_supply_delay_weeks=0.0), seed
    )
    s1 = generate_scenario(BASE, seed)
    s2 = generate_scenario(
        dataclasses.replace(BASE, quantity_error_sigma=0.4, mean_supply_delay_weeks=2.0), seed
    )
    assert [r.request_id for r in s0.requests] == [r.request_id for r in s1.requests]
    for b0, b1, b2 in zip(s0.batches, s1.batches, s2.batches, strict=True):
        assert b0.batch_id == b1.batch_id == b2.batch_id
        assert b0.announced_quantity == b1.announced_quantity == b2.announced_quantity
        assert b0.actual_quantity == b0.announced_quantity and b0.actual_week == b0.expected_week
        assert b1.actual_week <= b2.actual_week  # same uniform, larger mean -> no shorter delay
        if b1.announced_quantity > 1:  # same normal deviate z scaled by sigma (up to rounding)
            z1 = (math.log(b1.actual_quantity / b1.announced_quantity) + 0.02) / 0.2
            z2 = (math.log(b2.actual_quantity / b2.announced_quantity) + 0.08) / 0.4
            assert z1 == pytest.approx(z2, abs=0.05)


@pytest.mark.parametrize("seed", SEEDS)
def test_quality_error_levels_are_nested(seed):
    def wrong(p):
        sc = generate_scenario(dataclasses.replace(BASE, grade_misclassification_prob=p), seed)
        return {b.batch_id for b in sc.batches if b.inspected_grade != b.announced_grade}

    assert wrong(0.0) == set()
    assert wrong(0.15) <= wrong(0.30)


@pytest.mark.parametrize("seed", SEEDS)
def test_more_demand_adds_projects_without_changing_existing_ones(seed):
    low = generate_scenario(BASE, seed)
    high = generate_scenario(dataclasses.replace(BASE, supply_demand_ratio=0.5), seed)
    lo, hi = _by_id(low.requests, "request_id"), _by_id(high.requests, "request_id")
    assert set(lo) <= set(hi) and len(hi) > len(lo)
    assert all(hi[k] == v for k, v in lo.items())
    assert low.batches == high.batches  # supply untouched


@pytest.mark.parametrize("seed", SEEDS)
def test_demand_shock_only_adds_projects_inside_the_shock(seed):
    cfg = dataclasses.replace(BASE, demand_shock_weeks=(30, 42), demand_shock_multiplier=2.0)
    base, shock = generate_scenario(BASE, seed), generate_scenario(cfg, seed)
    b, s = _by_id(base.requests, "request_id"), _by_id(shock.requests, "request_id")
    assert set(b) <= set(s)
    assert all(s[k] == v for k, v in b.items())
    assert all(30 <= s[k]["project_week"] < 42 for k in set(s) - set(b))


@pytest.mark.parametrize("seed", SEEDS)
def test_all_policies_see_identical_exogenous_events_and_cannot_alter_them(seed):
    sc = generate_scenario(BASE, seed)
    before = sc.fingerprint()
    for policy in ("P0", "P1", "P2", "P3"):
        m = CircularMatchModel(sc, policy=policy).run()
        assert sc.fingerprint() == before
        # the model's own copies carry the same exogenous attributes as the scenario
        assert [
            (b.batch_id, b.actual_quantity, b.actual_week, b.inspected_grade)
            for b in m.batches.values()
        ] == [(b.batch_id, b.actual_quantity, b.actual_week, b.inspected_grade) for b in sc.batches]


def test_config_hash_changes_with_any_parameter():
    assert BASE.config_hash() == ModelConfig().config_hash()
    assert BASE.config_hash() != dataclasses.replace(BASE, hub_capacity_tonnes=1.0).config_hash()
