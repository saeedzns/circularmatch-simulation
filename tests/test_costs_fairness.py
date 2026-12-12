"""Milestone 3 preparation: two cost perspectives, reservation horizon, lock-in diagnostics."""

import dataclasses

import pytest

from circularmatch.config import ModelConfig
from circularmatch.entities import ConstructionRequest, MaterialBatch
from circularmatch.environment import Firm, Scenario
from circularmatch.metrics import COST_KEYS, attribute_costs, compute_metrics
from circularmatch.model import CircularMatchModel
from circularmatch.toy import build_toy2_scenario


def _scenario(cfg, batches, requests):
    firms_c = [Firm("C00", "contractor", "small"), Firm("C01", "contractor", "large")]
    return Scenario(None, cfg, [Firm("D00", "demolition")], firms_c, batches, requests)


def _batch(bid, week, qty, grade=3, x=0.0, cat="structural", expected=None):
    exp = week if expected is None else expected
    return MaterialBatch(bid, "D00", cat, x, 0.0, 0, exp, qty, grade, week, qty, grade, 3, 2.0)


def _req(rid, post, earliest, deadline, qty, grade=1, x=10.0, cid="C00", size="small"):
    return ConstructionRequest(
        rid, cid, size, "structural", x, 0.0, post, earliest, deadline, qty, grade, 100.0
    )


# ------------------------------------------------------------------ cost perspectives
@pytest.mark.parametrize("policy", ["P0", "P1", "P2", "P3"])
def test_toy2_cohort_costs_equal_system_costs_and_nothing_unattributed(policy):
    x = compute_metrics(CircularMatchModel(build_toy2_scenario(), policy=policy).run())
    for k in ("transport_cost", "handling_cost", "storage_cost", "tonne_km", "vehicle_km"):
        assert x[f"cohort_{k}"] == pytest.approx(x[f"sys_{k}"])
        assert x[f"unattributed_hub_{k}"] == pytest.approx(0.0, abs=1e-9)


def test_hub_lot_cost_attribution_by_hand():
    """Toy 2, P2: R3's 10 t came through H0. Attributed: leg 1 (transport 4, handling 2+1 per
    t) + storage 0.5 x 10 t x 2 weeks + leg 2 (transport 4, outbound 1 per t)."""
    m = CircularMatchModel(build_toy2_scenario(), policy="P2").run()
    att, _ = attribute_costs(m)
    r3 = att["R3"]
    assert r3["transport_cost"] == pytest.approx(40 + 40)
    assert r3["handling_cost"] == pytest.approx(30 + 10)
    assert r3["storage_cost"] == pytest.approx(10)
    assert r3["tonne_km"] == pytest.approx(800)
    assert r3["vehicle_km"] == pytest.approx(160)


def test_attribution_identity_on_random_runs(any_run):
    m = any_run
    policy = m.policy
    att, tot = attribute_costs(m)
    x = compute_metrics(m)
    for k in COST_KEYS:
        assert sum(v[k] for v in att.values()) + x[f"unattributed_hub_{k}"] == pytest.approx(
            tot[k], rel=1e-9, abs=1e-6
        )
        assert x[f"unattributed_hub_{k}"] >= -1e-6
        if policy in ("P0", "P1"):
            assert x[f"unattributed_hub_{k}"] == pytest.approx(0.0, abs=1e-6)


def test_material_discarded_at_hub_is_reported_as_unattributed():
    cfg = ModelConfig(
        warmup_weeks=0,
        eval_weeks=2,
        hub_locations=((30.0, 0.0),),
        onsite_sojourn_weeks=1,
        hub_sojourn_weeks=3,
        transport_cost_per_tkm=0.1,
        hub_storage_cost_per_t_week=0.5,
    )
    m = CircularMatchModel(_scenario(cfg, [_batch("B", 0, 10.0)], []), policy="P2").run()
    x = compute_metrics(m)
    assert x["unattributed_hub_transport_cost"] == pytest.approx(0.1 * 30 * 10)
    assert x["unattributed_hub_handling_cost"] == pytest.approx((2 + 1) * 10)
    assert x["unattributed_hub_storage_cost"] == pytest.approx(0.5 * 10 * 3)
    assert x["cohort_logistics_cost"] == 0


def test_drain_delivery_counts_in_cohort_costs_not_in_window_costs():
    """A cohort request served in the drain: its delivery and its cost are both counted in the
    cohort perspective; the fixed-window system perspective does not see that cost."""
    cfg = ModelConfig(
        warmup_weeks=0,
        eval_weeks=2,
        onsite_sojourn_weeks=3,
        hub_sojourn_weeks=4,
        transport_cost_per_tkm=0.1,
    )
    sc = _scenario(cfg, [_batch("B", 4, 10.0)], [_req("R", 1, 5, 6, 10.0)])
    x = compute_metrics(CircularMatchModel(sc, policy="P0").run())
    assert x["fulfilment_share_qty"] == 1.0
    assert x["cohort_transport_cost"] == pytest.approx(10.0)
    assert x["sys_transport_cost"] == 0.0


# ------------------------------------------------------------------ reservation horizon
@pytest.mark.parametrize(
    ("horizon", "created"), [(None, [0]), (8, [2]), (6, [4]), (4, []), (2, [])]
)
def test_reservation_horizon(horizon, created):
    """Batch announced in week 0, expected (and released) in week 6, on-site 5 weeks; the
    request needs it from week 10. The earliest believed feasible ship week is 10, so a
    reservation in week t needs 10 - t <= horizon. Released material cannot be reserved, so
    with horizon 4 or 2 no reservation is ever made (the batch is matched reactively)."""
    cfg = ModelConfig(
        warmup_weeks=0,
        eval_weeks=10,
        reservation_horizon_weeks=horizon,
        onsite_sojourn_weeks=5,
        hub_sojourn_weeks=8,
    )
    b = _batch("B", 6, 10.0)
    b.onsite_sojourn = 5
    sc = _scenario(cfg, [b], [_req("R", 0, 10, 12, 10.0)])
    m = CircularMatchModel(sc, policy="P1").run()
    assert [r.created_week for r in m.reservations.values()] == created
    assert m.requests["R"].unmet == 0  # served either way


def test_reservation_horizon_rejection_is_explained():
    cfg = ModelConfig(warmup_weeks=0, eval_weeks=10, reservation_horizon_weeks=2)
    from circularmatch.entities import AnnouncedBatch
    from circularmatch.policies import assess_reservation

    b = _batch("B", 6, 10.0)
    b.onsite_sojourn = 5
    reasons, _, _ = assess_reservation(AnnouncedBatch.of(b), _req("R", 0, 10, 12, 10.0), 0, cfg)
    assert reasons == ["beyond_reservation_horizon"]


# ------------------------------------------------------------------ lock-in diagnostics
def test_toy2_lockin_is_binding_for_r2_under_reservation():
    p1 = compute_metrics(CircularMatchModel(build_toy2_scenario(), policy="P1").run())
    p0 = compute_metrics(CircularMatchModel(build_toy2_scenario(), policy="P0").run())
    assert p1["lockin_binding_events"] == 2  # weeks 2 and 3, B1 reserved for R1
    assert p1["lockin_blocked_t_weeks"] == pytest.approx(20.0)
    assert p1["lockin_requests"] == 1 and p1["lockin_requests_with_unmet"] == 1
    assert p1["groups"]["small"]["lockin_requests"] == 1
    assert p1["groups"]["large"]["lockin_requests"] == 0
    assert p0["lockin_binding_events"] == 0 and p0["lockin_requests"] == 0


def test_reserved_material_that_fails_quality_is_not_counted_as_lockin():
    cfg = ModelConfig(warmup_weeks=0, eval_weeks=10)
    sc = _scenario(
        cfg,
        [_batch("B", 2, 10.0, grade=2)],
        [_req("Ra", 0, 4, 6, 10.0, grade=1), _req("Rb", 1, 2, 5, 10.0, grade=3)],
    )
    x = compute_metrics(CircularMatchModel(sc, policy="P1").run())
    assert x["lockin_binding_events"] == 0
    assert x["reserved_elsewhere_infeasible_by_reason"].get("quality", 0) >= 1


def test_signed_disparity_is_small_minus_large():
    x = compute_metrics(CircularMatchModel(build_toy2_scenario(), policy="P1").run())
    assert x["signed_disparity_fulfilment_share_qty"] == pytest.approx(0.0 - 1.0)
    assert x["abs_disparity_fulfilment_share_qty"] == pytest.approx(1.0)
    assert x["groups"]["small"]["n_requests"] == 3 and x["groups"]["large"]["n_requests"] == 1


def test_lockin_diagnostic_does_not_change_decisions(monkeypatch):
    base = CircularMatchModel(build_toy2_scenario(), policy="P3").run()
    monkeypatch.setattr(CircularMatchModel, "_detect_lockin", lambda self, t: None)
    off = CircularMatchModel(build_toy2_scenario(), policy="P3").run()
    assert [s.__dict__ for s in base.shipments] == [s.__dict__ for s in off.shipments]


def test_horizon_none_equals_large_horizon_on_random_scenario():
    from circularmatch.environment import generate_scenario

    a = CircularMatchModel(generate_scenario(ModelConfig(), 7), policy="P1").run()
    cfg = dataclasses.replace(ModelConfig(), reservation_horizon_weeks=10_000)
    b = CircularMatchModel(generate_scenario(cfg, 7), policy="P1").run()
    assert [(s.batch_id, s.request_id, s.tonnes, s.ship_week) for s in a.shipments] == [
        (s.batch_id, s.request_id, s.tonnes, s.ship_week) for s in b.shipments
    ]
