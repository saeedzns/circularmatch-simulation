"""Milestone 4 explanations: observe-only audit, protected seeds, consistent summaries."""

import math

import pytest

from circularmatch import explain as X
from circularmatch import presentation as P
from circularmatch.config import ModelConfig
from circularmatch.environment import generate_scenario
from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel

SEED = X.INTERACTIVE_SEED_START


@pytest.fixture(scope="module")
def audited():
    return X.run_audited(seed=SEED, policy="P3")


@pytest.mark.parametrize("policy", ["P0", "P1", "P2", "P3"])
def test_audit_does_not_change_decisions(policy):
    sc = generate_scenario(ModelConfig(), SEED + 1)
    a = X.AuditedModel(sc, policy=policy).run()
    b = CircularMatchModel(sc, policy=policy).run()
    assert [s.__dict__ for s in a.shipments] == [s.__dict__ for s in b.shipments]
    assert a.events == b.events
    ma, mb = compute_metrics(a), compute_metrics(b)
    assert {k for k in ma if str(ma[k]) != str(mb[k])} == set()


@pytest.mark.parametrize("seed", [10001, 10100, 10200])
def test_protected_seeds_refused(seed):
    with pytest.raises(ValueError, match="protected"):
        X.check_interactive_seed(seed)
    with pytest.raises(ValueError):
        X.run_audited(seed=seed)
    with pytest.raises(ValueError):
        X.compare_policies(seeds=[1, seed])


def test_interactive_default_seeds_not_protected():
    assert X.INTERACTIVE_SEED_START not in P.PROTECTED_SEEDS
    for s in (1, 50, 10000, 10201, 900001):
        assert X.check_interactive_seed(s) == s


def test_request_explanation_reconciles(audited):
    for rid in sorted(audited.requests)[:60]:
        e = X.explain_request(audited, rid)
        r = audited.requests[rid]
        shipped = sum(a["tonnes"] for a in e["allocations"])
        if r.closed:  # every closed request: shipped + unmet = requested
            assert shipped + r.unmet == pytest.approx(r.quantity, abs=1e-6)
        for c in e["cancellations"]:
            assert c["reason"] in X.CANCEL_TEXT
        for k in e["rejection_counts"]:
            assert k in X.REASON_TEXT
        text = X.explanation_text(e)
        assert text[0].startswith(f"Request {rid}")


def test_examples_cover_outcome_types(audited):
    ex = X.example_requests(audited)
    assert {"fully met", "not met at all", "reservation cancelled"} <= set(ex)
    for ids in ex.values():
        assert X.explain_request(audited, ids[0])["request"]["request_id"] == ids[0]


def test_lockin_summary_matches_metrics(audited):
    s = X.lockin_summary(audited)
    recs = audited.lockin_records
    assert s["binding_events"] == sum(1 for x in recs if x["binding"])
    assert s["binding_events"] + s["reserved_elsewhere_but_infeasible_events"] == len(recs)
    assert "not measure how much" in s["caveat"]


def test_cancellation_table_sums(audited):
    t = X.cancellation_table(audited)
    m = compute_metrics(audited)
    cancelled_all = sum(e["tonnes"] for e in audited.events if e["event"] == "cancel")
    assert t.cancelled_t.sum() == pytest.approx(cancelled_all)
    assert set(t.index) <= set(X.CANCEL_TEXT)
    assert m["reservation_cancelled_t"] <= cancelled_all + 1e-9


def test_policy_effect_summary_is_frozen():
    s = X.policy_effect_summary().set_index("contrast")
    e = P.effects_table()
    e = e[e.scenario == "reference"].set_index("contrast")
    for c in P.CONTRASTS:
        assert s.loc[c, "estimate_pp"] == e.loc[c, "estimate"]
        assert s.loc[c, "ci_low_pp"] == e.loc[c, "ci_low"]
    assert "CI describes the mean" in s.loc["hub", "statement"]


def test_tradeoff_table_differences():
    t = X.tradeoff_table()
    row = t.loc["Fulfilment share (quantity)"]
    assert row["P2 − P0"] == pytest.approx(row["P2"] - row["P0"])
    assert round(row["P0"], 3) == 0.472 and round(row["P2"], 3) == 0.529


def test_group_summary_frozen_values():
    g = X.group_summary_frozen()
    assert round(g.loc["P0", "signed disparity small − large (pp)"], 2) == 8.85
    assert (g["envs with both groups"] == 200).all()


def test_compare_policies_small_run():
    df = X.compare_policies(seeds=[SEED, SEED + 1])
    assert len(df) == 8 and set(df.policy) == {"P0", "P1", "P2", "P3"}
    c = X.paired_contrasts(df)
    assert len(c) == 2 and not c.isna().any().any()
    w = df.pivot(index="seed", columns="policy", values="fulfilment_share_qty")
    assert math.isclose(
        c.loc[SEED, "interaction"], w.P3[SEED] - w.P2[SEED] - w.P1[SEED] + w.P0[SEED]
    )


def test_no_recommendation_wording():
    assert "No policy is recommended" in X.NO_RECOMMENDATION
    assert "inconclusive" in X.FAIRNESS_CAVEAT
