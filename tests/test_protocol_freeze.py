"""Milestone 3 pre-freeze checks: owner decisions of 2026-12-13 and final-run guards."""

import json
import math
import subprocess

import numpy as np
import pytest

from circularmatch import analysis as A
from circularmatch import experiments as E
from circularmatch.config import ModelConfig
from circularmatch.environment import generate_scenario
from circularmatch.metrics import compute_metrics


# ------------------------------------------------------------------ owner decisions in code
def test_warmup_is_24_weeks_with_52_week_evaluation():
    cfg = ModelConfig()
    assert (cfg.warmup_weeks, cfg.eval_weeks) == (24, 52)
    assert cfg.total_weeks == 24 + 52 + cfg.drain_weeks
    assert ModelConfig.from_toml("configs/default.toml") == cfg


def test_reservation_horizon_levels():
    levels = sorted(
        v[2]["reservation_horizon_weeks"]
        for v in E.SCENARIOS.values()
        if v[0] == "reservation_horizon"
    )
    assert levels == [2, 4, 6]


def test_demand_shock_lies_inside_evaluation_window():
    cfg, _ = E.scenario_config("stress_shock_delay")
    a, b = cfg.demand_shock_weeks
    assert (a, b) == (cfg.eval_start + 20, cfg.eval_start + 32)
    assert cfg.eval_start <= a < b <= cfg.eval_end


def test_expected_tonnes_per_project():
    cfg = ModelConfig()
    assert cfg.expected_supply_t_per_project == pytest.approx(100.0)
    # P(small) = 6 / (6 + 12) = 1/3: E[multiplier] = 0.6/3 + 1.4*2/3 = 1.1333
    assert cfg.expected_demand_t_per_project == pytest.approx(100.0 * (0.6 / 3 + 1.4 * 2 / 3))


@pytest.mark.parametrize("ratio", [0.5, 1.0, 1.5])
def test_supply_demand_ratio_is_a_ratio_of_expected_tonnes(ratio):
    """Pooled over 40 seeds, generated supply tonnes / requested tonnes matches the setting."""
    cfg = ModelConfig(supply_demand_ratio=ratio)
    sup = dem = 0.0
    for seed in range(1, 41):
        sc = generate_scenario(cfg, seed)
        sup += sum(b.actual_quantity for b in sc.batches)
        dem += sum(r.quantity for r in sc.requests)
    assert sup / dem == pytest.approx(ratio, rel=0.05)


# ------------------------------------------------------------------ unattributed hub split
def test_unattributed_split_identity(any_run):
    x = compute_metrics(any_run)
    for k in ("transport_cost", "handling_cost", "storage_cost", "tonne_km", "vehicle_km"):
        assert x[f"unattributed_hub_discarded_{k}"] + x[f"unattributed_hub_end_of_run_{k}"] == (
            pytest.approx(x[f"unattributed_hub_{k}"], rel=1e-9, abs=1e-6)
        )


def test_unattributed_split_discarded_vs_end_of_run():
    from circularmatch.model import CircularMatchModel
    from tests.test_costs_fairness import _batch, _scenario

    def run(hub_sojourn, eval_weeks):
        cfg = ModelConfig(
            warmup_weeks=0,
            eval_weeks=eval_weeks,
            hub_locations=((30.0, 0.0),),
            onsite_sojourn_weeks=1,
            hub_sojourn_weeks=hub_sojourn,
            hub_storage_cost_per_t_week=0.5,
        )
        m = CircularMatchModel(_scenario(cfg, [_batch("B", 0, 10.0)], []), policy="P2")
        return compute_metrics(m.run(6)), cfg  # weeks 0-5

    # helper batch: on-site sojourn 3 -> routed in week 2, arrives at the hub in week 2
    x, _ = run(3, 2)  # discarded at the hub in week 5 after 3 charged weeks
    assert x["unattributed_hub_discarded_storage_cost"] == pytest.approx(0.5 * 10 * 3)
    assert x["unattributed_hub_end_of_run_logistics_cost"] == pytest.approx(0.0)
    y, _ = run(10, 2)  # still at the hub at the end: charged weeks 2, 3, 4, 5
    assert y["unattributed_hub_end_of_run_storage_cost"] == pytest.approx(0.5 * 10 * 4)
    assert y["unattributed_hub_discarded_logistics_cost"] == pytest.approx(0.0)


# ------------------------------------------------------------------ practical threshold
@pytest.mark.parametrize(
    ("lo", "hi", "label"),
    [
        (0.012, 0.03, "positive, exceeds practical threshold"),
        (0.002, 0.008, "positive, smaller than practical threshold"),
        (0.002, 0.02, "positive, size relative to threshold unclear"),
        (-0.03, -0.011, "negative, exceeds practical threshold"),
        (-0.008, -0.001, "negative, smaller than practical threshold"),
        (-0.02, -0.001, "negative, size relative to threshold unclear"),
        (
            -0.004,
            0.006,
            "no clear direction; small (CI within +/- threshold; not formal equivalence)",
        ),
        (-0.02, 0.004, "inconclusive"),
        (math.nan, 0.1, "undefined"),
    ],
)
def test_interpretation_relative_to_zero_and_one_point(lo, hi, label):
    assert A.SESOI == 0.01
    assert A.interpret_ci(lo, hi) == label


def test_bootstrap_coverage_at_confirmatory_level():
    """Nominal 98.333% percentile intervals, n = 200 roughly normal paired effects (as in the
    development contrasts): coverage over 200 synthetic datasets is close to nominal."""
    rng = np.random.default_rng(11)
    hits = 0
    for i in range(200):
        x = rng.normal(0.02, 0.025, size=200)
        b = A.paired_bootstrap(x, A.CONFIRMATORY_CONF, n_boot=1000, seed=i)
        hits += b["lo"][0] <= 0.02 <= b["hi"][0]
    assert hits / 200 >= 0.95


# ------------------------------------------------------------------ final-run guards
def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def frozen_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "configs").mkdir()
    (repo / "docs" / "experiment_protocol.md").write_text("# P\n\n**Status: FROZEN**\n")
    spec = E.build_final_spec(200)
    (repo / E.FINAL_SPEC_PATH).write_text(json.dumps(spec))
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "freeze")
    _git(repo, "tag", E.FROZEN_TAG)
    return repo, spec


def _check(repo, spec, **kw):
    seeds = kw.pop("seeds", spec["seeds"])
    scen = kw.pop("scenarios", list(spec["scenarios"]))
    return E.check_final_allowed(seeds, scen, True, repo=repo, out_root=repo / "results", **kw)


def test_final_guard_accepts_exact_frozen_commit(frozen_repo):
    repo, spec = frozen_repo
    assert _check(repo, spec)["n_replications"] == 200
    assert spec["seeds"] == list(range(10001, 10201))
    assert spec["bootstrap"] == {
        "n_boot": 20000,
        "seed": 5000001,
        "confirmatory_conf": 1 - 0.05 / 3,
        "exploratory_conf": 0.95,
    }


def test_final_guard_refuses_descendant_commit(frozen_repo):
    repo, spec = frozen_repo
    (repo / "later.txt").write_text("x")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "later")
    with pytest.raises(PermissionError, match="not the frozen commit"):
        _check(repo, spec)


def test_final_guard_refuses_dirty_tree(frozen_repo):
    repo, spec = frozen_repo
    (repo / "docs" / "experiment_protocol.md").write_text("**Status: FROZEN** edited\n")
    with pytest.raises(PermissionError, match="uncommitted"):
        _check(repo, spec)


def test_final_guard_refuses_other_seeds_or_scenarios(frozen_repo):
    repo, spec = frozen_repo
    with pytest.raises(ValueError, match="seeds"):
        _check(repo, spec, seeds=spec["seeds"][:-1] + [20000])
    with pytest.raises(ValueError, match="scenarios"):
        _check(repo, spec, scenarios=["reference"])


def test_final_guard_refuses_changed_scenario_configs(frozen_repo, monkeypatch):
    repo, spec = frozen_repo
    patched = dict(E.SCENARIOS)
    fam, lev, ov, pr = patched["hubcap_x2"]
    patched["hubcap_x2"] = (fam, lev, {**ov, "hub_capacity_tonnes": 700.0}, pr)
    monkeypatch.setattr(E, "SCENARIOS", patched)
    with pytest.raises(ValueError, match="config hashes"):
        _check(repo, spec)


def test_final_guard_refuses_second_run_of_same_frozen_commit(frozen_repo):
    repo, spec = frozen_repo
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True
    ).stdout.strip()
    old = repo / "results" / "final" / "earlier"
    old.mkdir(parents=True)
    (old / "manifest.json").write_text(json.dumps({"provenance": {"git_commit": head}}))
    with pytest.raises(PermissionError, match="already exists"):
        _check(repo, spec)


def test_final_guard_refuses_unfrozen_spec(frozen_repo):
    repo, spec = frozen_repo
    (repo / E.FINAL_SPEC_PATH).write_text(json.dumps({**spec, "status": "DRAFT"}))
    _git(repo, "commit", "-qam", "x")
    _git(repo, "tag", "-f", E.FROZEN_TAG)
    with pytest.raises(PermissionError, match="spec is not frozen"):
        _check(repo, spec)


def test_committed_final_spec_matches_registry_and_analysis_settings():
    """The frozen spec, the scenario registry and the analysis constants correspond."""
    with open(E.FINAL_SPEC_PATH) as fh:
        committed = json.load(fh)
    assert committed == json.loads(json.dumps(E.build_final_spec(committed["n_replications"])))
    assert committed["n_replications"] == 200
    assert committed["seeds"] == list(range(10001, 10201))
