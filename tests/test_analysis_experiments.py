"""Milestone 3 preparation: contrasts, paired bootstrap, replication planning, runner guards."""

import math
import os
import stat

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from circularmatch import analysis as A
from circularmatch import experiments as E
from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel
from circularmatch.toy import build_toy2_scenario


def _df(values_by_seed, metric=A.PRIMARY, scenario="s"):
    rows = []
    for seed, vals in values_by_seed.items():
        for p, v in zip(A.POLICIES, vals, strict=True):
            rows.append({"scenario": scenario, "seed": seed, "policy": p, metric: v})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ contrasts by hand
def test_contrasts_hand_calculated():
    wide, excl = A.paired_wide(_df({1: (0.4, 0.5, 0.6, 0.9), 2: (0.5, 0.5, 0.5, 0.5)}), "s")
    c = A.contrasts(wide)
    assert excl == []
    assert c.loc[1].tolist() == pytest.approx([0.2, 0.3, 0.2])  # ((.1)+(.3))/2, ((.2)+(.4))/2
    assert c.loc[2].tolist() == pytest.approx([0.0, 0.0, 0.0])


def test_contrasts_on_toy2_match_docs():
    vals = [
        compute_metrics(CircularMatchModel(build_toy2_scenario(), policy=p).run())[A.PRIMARY]
        for p in A.POLICIES
    ]
    c = A.contrasts(A.paired_wide(_df({0: vals}), "s")[0])
    assert c.loc[0].tolist() == pytest.approx([0.0, 10 / 45, 0.0])


# ------------------------------------------------------------------ pairing and exclusions
def test_duplicate_policy_rows_are_an_error():
    df = _df({1: (0.1, 0.2, 0.3, 0.4)})
    with pytest.raises(ValueError):
        A.paired_wide(pd.concat([df, df.iloc[[0]]]), "s")


def test_missing_policy_and_undefined_outcome_exclude_whole_environment():
    df = _df({1: (0.1, 0.2, 0.3, 0.4), 2: (0.1, math.nan, 0.3, 0.4), 3: (0.1, 0.2, 0.3, 0.4)})
    df = df[~((df.seed == 3) & (df.policy == "P2"))]
    wide, excl = A.paired_wide(df, "s")
    assert list(wide.index) == [1]
    assert {e["seed"]: e["reason"][:7] for e in excl} == {2: "undefin", 3: "missing"}
    t, _, _ = A.effect_table(df, "s", 0.95, n_boot=200)
    assert set(t["n_valid"]) == {1} and set(t["n_excluded"]) == {2}


# ------------------------------------------------------------------ bootstrap
def test_bootstrap_constant_data_gives_degenerate_interval():
    b = A.paired_bootstrap(np.full((30, 3), 0.25), 0.95, n_boot=500)
    assert b["lo"] == pytest.approx([0.25] * 3) and b["hi"] == pytest.approx([0.25] * 3)


def test_bootstrap_resamples_environments_jointly():
    x = np.random.default_rng(1).normal(size=40)
    b = A.paired_bootstrap(np.column_stack([x, x, -x]), 0.95, n_boot=500)
    bm = b["boot_means"]
    assert np.allclose(bm[:, 0], bm[:, 1]) and np.allclose(bm[:, 0], -bm[:, 2])


def test_bootstrap_is_reproducible_with_fixed_seed():
    x = np.random.default_rng(2).normal(size=(25, 3))
    a, b = A.paired_bootstrap(x, 0.95, 1000, seed=7), A.paired_bootstrap(x, 0.95, 1000, seed=7)
    assert np.array_equal(a["lo"], b["lo"]) and np.array_equal(a["hi"], b["hi"])


def test_bootstrap_matches_normal_theory_for_large_n():
    x = np.random.default_rng(3).normal(0.02, 0.05, size=2000)
    b = A.paired_bootstrap(x, A.CONFIRMATORY_CONF, n_boot=4000)
    z = stats.norm.ppf(1 - (1 - A.CONFIRMATORY_CONF) / 2)
    half = z * x.std(ddof=1) / math.sqrt(len(x))
    assert (b["hi"][0] - b["lo"][0]) / 2 == pytest.approx(half, rel=0.06)


def test_bootstrap_coverage_on_known_distribution():
    """Nominal **90%** (not 98.333%) percentile intervals for the mean of skewed data
    (exponential, n = 60) cover the true mean in roughly 90% of 400 synthetic datasets.
    The confirmatory level is checked in test_protocol_freeze.py."""
    rng = np.random.default_rng(4)
    hits = 0
    for i in range(400):
        x = rng.exponential(1.0, size=60)
        b = A.paired_bootstrap(x, 0.90, n_boot=1000, seed=i)
        hits += b["lo"][0] <= 1.0 <= b["hi"][0]
    assert 0.84 <= hits / 400 <= 0.95


def test_confidence_levels():
    assert A.CONFIRMATORY_CONF == pytest.approx(1 - 0.05 / 3)
    assert 100 * A.CONFIRMATORY_CONF == pytest.approx(98.3333, abs=1e-3)
    x = np.random.default_rng(5).normal(size=(80, 1))

    def width(conf):
        b = A.paired_bootstrap(x, conf, 3000)
        return b["hi"][0] - b["lo"][0]

    w95, w98 = width(0.95), width(A.CONFIRMATORY_CONF)
    assert w98 > w95


# ------------------------------------------------------------------ replication planning
def test_required_replications_formula():
    z = stats.norm.ppf(1 - (1 - A.CONFIRMATORY_CONF) / 2)
    assert z == pytest.approx(2.3940, abs=1e-4)
    assert A.required_replications(0.05) == math.ceil((z * 0.05 / 0.01) ** 2) == 144
    assert A.required_replications(0.0) == 0


def test_sd_upper_bound_exceeds_point_estimate():
    assert A.sd_upper_bound(0.05, 50, 0.90) > 0.05
    assert A.sd_upper_bound(0.05, 50, 0.90) == pytest.approx(
        0.05 * math.sqrt(49 / stats.chi2.ppf(0.10, 49))
    )


@pytest.mark.parametrize(("sd", "expected"), [(0.01, 200), (0.06, None), (0.5, 1000)])
def test_replication_plan_is_clamped_to_min_and_max(sd, expected):
    pilot = pd.DataFrame(np.random.default_rng(6).normal(0, 1, (50, 3)), columns=A.CONTRASTS)
    pilot = (pilot - pilot.mean()) / pilot.std(ddof=1) * sd
    plan = A.plan_replications(pilot)
    n = plan.attrs["n_proposed"]
    if expected is None:
        assert 200 < n < 1000 and n == plan["n_required_upper"].max()
    else:
        assert n == expected
    assert plan.attrs["target_reachable"] == (plan["n_required_upper"].max() <= 1000)


# ------------------------------------------------------------------ runner
def test_runner_writes_versioned_readonly_paired_results(tmp_path):
    out = E.run_experiment(
        "dev", "t", ["reference", "hubcap_x0"], [1, 2], out_root=tmp_path, run_id="r1"
    )
    df = pd.read_csv(out / "replications.csv.gz")
    assert df.groupby(["scenario", "seed", "policy"]).size().eq(1).all()
    assert (df.groupby(["scenario", "seed"]).size() == 4).all()
    assert df.groupby(["scenario", "seed"])["scenario_fingerprint"].nunique().eq(1).all()
    for name in ("manifest.json", "replications.csv.gz", "requests.csv.gz", "failures.csv"):
        assert not os.stat(out / name).st_mode & stat.S_IWUSR
    with pytest.raises(FileExistsError):
        E.run_experiment("dev", "t", ["reference"], [1], out_root=tmp_path, run_id="r1")


def test_runner_is_reproducible(tmp_path):
    a = E.run_experiment("dev", "a", ["reference"], [3], out_root=tmp_path, run_id="a")
    b = E.run_experiment("dev", "b", ["reference"], [3], out_root=tmp_path, run_id="b", workers=2)
    da, db = (pd.read_csv(p / "replications.csv.gz") for p in (a, b))
    timing = ["generation_s", "runtime_s"]
    pd.testing.assert_frame_equal(da.drop(columns=timing), db.drop(columns=timing))


def test_same_environment_across_scenarios_that_change_policy_side_only(tmp_path):
    out = E.run_experiment(
        "dev", "t", ["reference", "hub_strict", "dmax_x0.5"], [4], out_root=tmp_path, run_id="x"
    )
    df = pd.read_csv(out / "replications.csv.gz")
    assert df["scenario_fingerprint"].nunique() == 1


def test_failures_are_recorded_not_dropped(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(E, "generate_scenario", boom)
    res = E.run_environment("reference", 1)
    assert res["rows"] == [] and "synthetic failure" in res["failure"]["error"]


def test_dev_stage_refuses_final_seeds(tmp_path):
    with pytest.raises(ValueError):
        E.run_experiment("dev", "t", ["reference"], [10001], out_root=tmp_path)


def test_final_stage_refuses_without_frozen_protocol(tmp_path):
    with pytest.raises(PermissionError):
        E.run_experiment("final", "t", ["reference"], [10001], out_root=tmp_path)
    with pytest.raises(PermissionError):
        E.run_experiment(
            "final", "t", ["reference"], [10001], out_root=tmp_path, confirm_final=True
        )
    assert not (tmp_path / "final").exists()


def test_every_scenario_config_is_valid():
    for name in E.SCENARIOS:
        cfg, priority = E.scenario_config(name)
        assert priority in ("fifo", "edf") and cfg.total_weeks > cfg.eval_end


def test_analyse_run_end_to_end(tmp_path):
    run = E.run_experiment(
        "dev", "t", ["reference", "hub_strict"], [1, 2, 3], out_root=tmp_path, run_id="e2e"
    )
    out = A.analyse_run(run)
    eff = pd.read_csv(out / "effects.csv")
    ref = eff[eff.scenario == "reference"]
    assert set(ref["ci_conf"]) == {A.CONFIRMATORY_CONF} and set(ref["n_valid"]) == {3}
    assert set(eff[eff.scenario == "hub_strict"]["ci_conf"]) == {0.95}
    for f in (
        "summary.md",
        "sensitivity.png",
        "cost_reuse_tradeoff.png",
        "group_fulfilment.png",
        "cancellation_reasons.png",
        "contrast_distributions.png",
        "replication_plan.csv",
        "fairness_stratified.csv",
        "runtime.csv",
    ):
        assert (out / f).exists(), f
    assert "NOT results" in (out / "summary.md").read_text()
    with pytest.raises(FileExistsError):
        A.analyse_run(run)


def test_analyse_run_without_reference_scenario(tmp_path):
    run = E.run_experiment(
        "dev", "t", ["hub_strict", "dmax_x0.5"], [1, 2], out_root=tmp_path, run_id="noref"
    )
    out = A.analyse_run(run)
    assert (out / "sensitivity.png").exists() and (out / "effects.csv").exists()
    assert not (out / "replication_plan.csv").exists()
