"""Implementation verification on generated scenarios (several seeds and configs)."""

from collections import defaultdict

import pytest

from circularmatch.environment import generate_scenario
from circularmatch.metrics import cohort_requests
from circularmatch.stocks import TOL

from .conftest import CONFIG_VARIANTS, run


def test_stock_identities_every_week(any_run):
    assert len(any_run.ledger.history) == any_run.cfg.total_weeks
    for s in any_run.ledger.history:
        for name in (
            "on_site",
            "hub",
            "in_transit",
            "delivered",
            "discarded",
            "open_demand",
            "unmet",
        ):
            assert getattr(s, name) >= -TOL
        assert s.on_site + s.hub + s.in_transit + s.delivered + s.discarded == pytest.approx(
            s.released_cum
        )
        assert s.open_demand + s.in_transit + s.delivered + s.unmet == pytest.approx(s.posted_cum)


def test_agent_events_match_stocks(any_run):
    totals = defaultdict(float)
    for e in any_run.events:
        totals[e["event"]] += e["tonnes"]
    last = any_run.ledger.history[-1]
    assert totals["release"] == pytest.approx(last.released_cum)
    assert totals["post"] == pytest.approx(last.posted_cum)
    assert totals["arrive"] == pytest.approx(last.delivered)
    assert totals["discard"] == pytest.approx(last.discarded)
    assert totals["unmet"] == pytest.approx(last.unmet)
    assert totals["ship"] - totals["arrive"] == pytest.approx(last.in_transit)
    assert sum(b.remaining for b in any_run.batches.values()) == pytest.approx(last.on_site)


def test_no_over_allocation_or_duplicates(any_run):
    ids = [s.shipment_id for s in any_run.shipments]
    assert len(ids) == len(set(ids))
    per_batch, per_req = defaultdict(float), defaultdict(float)
    for s in any_run.shipments:
        assert s.tonnes > 0
        per_batch[s.batch_id] += s.tonnes
        per_req[s.request_id] += s.tonnes
    for bid, t in per_batch.items():
        assert t <= any_run.batches[bid].actual_quantity + 1e-6
    for rid, t in per_req.items():
        assert t <= any_run.requests[rid].quantity + 1e-6
    # each batch-request pair at most once per week
    keys = [(s.ship_week, s.batch_id, s.request_id) for s in any_run.shipments]
    assert len(keys) == len(set(keys))


def test_every_allocation_feasible(any_run):
    cfg = any_run.cfg
    for s in any_run.shipments:
        b, r = any_run.batches[s.batch_id], any_run.requests[s.request_id]
        assert b.category == r.category
        assert b.inspected_grade >= r.min_grade
        assert s.distance_km <= cfg.d_max_km + 1e-9
        assert r.earliest_week <= s.arrival_week <= r.deadline_week
        assert b.actual_week <= s.ship_week < b.expiry_week
        assert r.post_week <= s.ship_week
        unit = b.handling_cost + cfg.transport_cost_per_tkm * s.distance_km
        assert unit <= r.max_unit_cost + 1e-9


def test_cohort_requests_resolved_by_end(any_run):
    for r in cohort_requests(any_run):
        assert r.closed, r.request_id
        delivered = sum(s.tonnes for s in any_run.shipments if s.request_id == r.request_id)
        assert delivered + r.unmet == pytest.approx(r.quantity)
        arrived_late = [
            s
            for s in any_run.shipments
            if s.request_id == r.request_id and s.arrival_week >= any_run.week
        ]
        assert not arrived_late


def test_expired_material_never_allocated_and_discarded_on_time(any_run):
    for e in any_run.events:
        if e["event"] == "discard":
            b = any_run.batches[e["batch_id"]]
            assert e["week"] == b.expiry_week


@pytest.mark.parametrize("variant", list(CONFIG_VARIANTS))
def test_deterministic_reproducibility(variant):
    cfg = CONFIG_VARIANTS[variant]
    a, b = run(cfg, 7), run(cfg, 7)
    assert [s.__dict__ for s in a.shipments] == [s.__dict__ for s in b.shipments]
    assert a.ledger.history_records() == b.ledger.history_records()
    assert generate_scenario(cfg, 7).fingerprint() == generate_scenario(cfg, 7).fingerprint()
    assert generate_scenario(cfg, 7).fingerprint() != generate_scenario(cfg, 8).fingerprint()


def test_running_a_policy_does_not_mutate_scenario():
    sc = generate_scenario(CONFIG_VARIANTS["default"], 5)
    fp = sc.fingerprint()
    from circularmatch.model import CircularMatchModel

    CircularMatchModel(sc).run()
    assert sc.fingerprint() == fp
    assert all(not b.released for b in sc.batches)
