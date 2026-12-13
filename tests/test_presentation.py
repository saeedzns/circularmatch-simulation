"""Presentation layer v1: frozen results unchanged, presented numbers equal the originals."""

import json
import math

import pandas as pd
import pytest

from circularmatch import presentation as P


def test_frozen_result_files_unchanged():
    assert P.verify_checksums() == []
    assert P.verify_manifest_hashes() == []


def test_frozen_run_identity():
    m = P.load_manifest()
    assert m["provenance"]["git_commit"] == P.FROZEN_COMMIT
    assert m["provenance"]["git_dirty"] is False
    assert m["stage"] == "final" and m["n_failures"] == 0
    assert m["seeds"] == list(P.PROTECTED_SEEDS)


def test_presented_estimates_equal_frozen():
    assert P.verify_against_frozen() == []


def test_confirmatory_values_as_reported():
    e = P.effects_table().set_index(["scenario", "contrast"])
    expect = {"reservation": (-2.74, -3.05, -2.44), "hub": (4.86, 4.48, 5.26)}
    expect["interaction"] = (-1.59, -1.88, -1.31)
    for c, (est, lo, hi) in expect.items():
        r = e.loc[("reference", c)]
        assert round(r.estimate, 2) == est
        assert round(r.ci_low, 2) == lo and round(r.ci_high, 2) == hi
        assert r.ci_level_pct == pytest.approx(98.3333, abs=1e-3)
        assert r.interpretation.endswith("exceeds practical threshold")


def test_threshold_only_for_share_metrics():
    s = P.secondary_effects_table()
    level = s[s.metric.isin(["cohort_logistics_cost_per_delivered_t", "cohort_tonne_km"])]
    assert len(level) == 6
    assert level.interpretation.str.contains("no practical threshold defined").all()
    assert level.original_interpretation.str.contains("exceeds practical threshold").all()
    assert set(level.unit) == {"EUR/t (synthetic)", "tonne-km"}
    shares = s[~s.index.isin(level.index)]
    assert (shares.interpretation == shares.original_interpretation).all()
    assert (shares.unit == "pp").all()


@pytest.mark.parametrize(
    "lo,hi,word",
    [(0.1, 0.2, "positive (CI"), (-0.2, -0.1, "negative (CI"), (-0.1, 0.1, "no clear")],
)
def test_interpret_level_metric(lo, hi, word):
    assert P.interpret("cohort_tonne_km", lo, hi).startswith(word)
    assert P.interpret("cohort_tonne_km", math.nan, 1.0) == "undefined"


def test_every_scenario_has_labels():
    e = P.effects_table()
    assert e.scenario.nunique() == 39 and len(e) == 117
    assert e.factor_label.notna().all()
    assert e.loc[e.scenario == "forecast_x0", "note"].str.contains("misclassification").all()


def test_level_sort_is_numeric():
    lv = ["8 weeks", "2 weeks", "4 weeks (x)", "unrestricted", "0.5x", "1x"]
    assert sorted(lv, key=P.level_sort_key) == [
        "0.5x",
        "1x",
        "2 weeks",
        "4 weeks (x)",
        "8 weeks",
        "unrestricted",
    ]


def test_cost_perspectives_match_replications():
    reps = P.load_replications()
    t = P.cost_perspectives("reference", reps)
    ref = reps[reps.scenario == "reference"]
    for pol in P.POLICIES:
        mean = ref[ref.policy == pol].sys_logistics_cost.mean()
        assert t.loc["Fixed-window system cost (evaluation weeks, by ship week)", pol] == (
            pytest.approx(mean)
        )
    split = (
        t.loc["  of which: material later discarded"]
        + t.loc["  of which: inventory left at end of run"]
    )
    assert split.values == pytest.approx(t.loc["Unattributed hub cost, whole run"].values)
    assert (t.loc["Unattributed hub cost, whole run", ["P0", "P1"]] == 0).all()


def test_presentation_version_committed_and_consistent():
    d = P.PRESENTATION_DIR
    m = json.loads((d / "MANIFEST.json").read_text())
    assert m["source_commit"] == P.FROZEN_COMMIT
    for name, digest in m["source_files_sha256"].items():
        src = P.FINAL_RUN / name if name.endswith(".gz") else P.FINAL_ANALYSIS / name
        assert P.sha256(src) == digest
    pres = pd.read_csv(d / "effects_presented.csv")
    live = P.effects_table()
    assert (pres.estimate - live.estimate).abs().max() < 1e-9


def test_build_never_overwrites(tmp_path):
    with pytest.raises(FileExistsError):
        P.build(tmp_path)
