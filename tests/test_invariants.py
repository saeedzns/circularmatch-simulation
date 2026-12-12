"""Implementation verification on generated scenarios (configs x seeds x policies)."""

from collections import defaultdict

import pytest

from circularmatch.environment import generate_scenario
from circularmatch.metrics import cohort_requests
from circularmatch.model import CircularMatchModel
from circularmatch.policies import nearest_hub
from circularmatch.stocks import MASS_STOCKS, TOL

from .conftest import CONFIG_VARIANTS, POLICY_NAMES, run

DELIVERY_LEGS = ("direct", "from_hub")


def test_stock_identities_every_week(any_run):
    assert len(any_run.ledger.history) == any_run.cfg.total_weeks
    for s in any_run.ledger.history:
        for name in (
            *MASS_STOCKS,
            "open_demand",
            "unmet",
            "reserved_announced",
            "reserved_on_site",
        ):
            assert getattr(s, name) >= -TOL
        mass = sum(getattr(s, n) for n in MASS_STOCKS)
        assert mass == pytest.approx(s.released_cum)
        assert s.open_demand + s.in_transit + s.delivered + s.unmet == pytest.approx(s.posted_cum)
        assert s.reserved_on_site <= s.on_site + 1e-6


def test_agent_events_match_stocks(any_run):
    m = any_run
    tot = defaultdict(float)
    for e in m.events:
        key = e["event"]
        if key == "ship":
            key = f"ship_{e['leg']}"
        if key == "discard":
            key = "discard_site" if e["location"] == "site" else "discard_hub"
        tot[key] += e["tonnes"]
    last = m.ledger.history[-1]
    assert tot["release"] == pytest.approx(last.released_cum)
    assert tot["post"] == pytest.approx(last.posted_cum)
    assert tot["arrive"] == pytest.approx(last.delivered)
    assert tot["discard_site"] + tot["discard_hub"] == pytest.approx(last.discarded)
    assert tot["unmet"] == pytest.approx(last.unmet)
    assert tot["ship_direct"] + tot["ship_from_hub"] - tot["arrive"] == pytest.approx(
        last.in_transit, abs=1e-6
    )
    assert tot["ship_to_hub"] - tot["arrive_hub"] == pytest.approx(last.to_hub, abs=1e-6)
    assert tot["arrive_hub"] - tot["ship_from_hub"] - tot["discard_hub"] == pytest.approx(
        last.hub, abs=1e-6
    )
    assert sum(b.remaining for b in m.batches.values()) == pytest.approx(last.on_site, abs=1e-6)
    assert sum(h.inventory for h in m.hubs.values()) == pytest.approx(last.hub, abs=1e-6)
    if not m.hubs:
        assert tot["ship_to_hub"] == 0 and last.hub == 0
    if not m.coordinator.uses_reservation:
        assert not m.reservations


def test_no_over_allocation_or_duplicates(any_run):
    m = any_run
    ids = [s.shipment_id for s in m.shipments]
    assert len(ids) == len(set(ids))
    leave_site, to_hub, from_hub, per_req = (defaultdict(float) for _ in range(4))
    for s in m.shipments:
        assert s.tonnes > 0
        if s.leg in ("direct", "to_hub"):
            leave_site[s.batch_id] += s.tonnes
        if s.leg == "to_hub":
            to_hub[s.batch_id] += s.tonnes
        if s.leg == "from_hub":
            from_hub[s.batch_id] += s.tonnes
        if s.leg in DELIVERY_LEGS:
            per_req[s.request_id] += s.tonnes
    for bid, t in leave_site.items():
        assert t <= m.batches[bid].actual_quantity + 1e-6
    for bid, t in from_hub.items():
        assert t <= to_hub[bid] + 1e-6
    for rid, t in per_req.items():
        assert t <= m.requests[rid].quantity + 1e-6


def test_every_delivery_feasible(any_run):
    m, cfg = any_run, any_run.cfg
    to_hub_by_id = {s.shipment_id: s for s in m.shipments if s.leg == "to_hub"}
    for s in m.shipments:
        assert s.distance_km <= cfg.d_max_km + 1e-9  # every leg, both hub legs included
        b = m.batches[s.batch_id]
        if s.leg in ("direct", "to_hub"):
            assert b.actual_week <= s.ship_week < b.expiry_week
        if s.leg == "to_hub":
            assert s.ship_week == b.expiry_week - 1  # routing rule: last on-site week
            if cfg.hub_rule == "strict":
                assert s.hub_id == nearest_hub(b.x, b.y, cfg)
            continue
        r = m.requests[s.request_id]
        assert b.category == r.category
        assert b.inspected_grade >= r.min_grade
        assert r.earliest_week <= s.arrival_week <= r.deadline_week
        assert r.post_week <= s.ship_week
        if s.leg == "direct":
            unit = b.handling_cost + cfg.transport_cost_per_tkm * s.distance_km
        else:
            lot_ship = to_hub_by_id[int(s.explanation["source_id"].split(":")[2])]
            hub_arrival = lot_ship.arrival_week
            assert hub_arrival <= s.ship_week < hub_arrival + cfg.hub_sojourn_weeks
            sunk = (lot_ship.handling_cost + lot_ship.transport_cost) / lot_ship.tonnes
            unit = (
                sunk
                + cfg.hub_storage_cost_per_t_week * (s.ship_week - hub_arrival)
                + cfg.hub_outbound_handling_per_t
                + cfg.transport_cost_per_tkm * s.distance_km
            )
            if cfg.hub_rule == "strict":
                assert s.hub_id == nearest_hub(r.x, r.y, cfg)
        assert unit <= r.max_unit_cost + 1e-6


def test_cohort_requests_resolved_by_end(any_run):
    for r in cohort_requests(any_run):
        assert r.closed, r.request_id
        assert r.reserved == pytest.approx(0.0, abs=1e-9)
        delivered = sum(
            s.tonnes
            for s in any_run.shipments
            if s.request_id == r.request_id and s.arrival_week < any_run.week
        )
        assert delivered + r.unmet == pytest.approx(r.quantity)


def test_expiry_exact(any_run):
    m = any_run
    for e in m.events:
        if e["event"] == "discard" and e["location"] == "site":
            assert e["week"] == m.batches[e["batch_id"]].expiry_week
        if e["event"] == "discard" and e["location"] != "site":
            to_hub_shipment_id = int(e["lot_id"].split(":")[2])
            ship = m.shipments[to_hub_shipment_id]
            assert e["week"] == ship.arrival_week + m.cfg.hub_sojourn_weeks


def test_reservations_close_consistently(any_run):
    m = any_run
    for res in m.reservations.values():
        assert res.status in ("fulfilled", "cancelled", "active")
        if res.status != "active":
            assert res.tonnes == 0
        shipped = sum(s.tonnes for s in m.shipments if s.reservation_id == res.reservation_id)
        cancelled = sum(
            e["tonnes"]
            for e in m.events
            if e["event"] == "cancel" and e["reservation_id"] == res.reservation_id
        )
        assert shipped + cancelled + res.tonnes == pytest.approx(res.original_tonnes)


@pytest.mark.parametrize("policy", POLICY_NAMES)
@pytest.mark.parametrize("variant", ["default", "slow_transport"])
def test_deterministic_reproducibility(variant, policy):
    cfg = CONFIG_VARIANTS[variant]
    a, b = run(cfg, 7, policy), run(cfg, 7, policy)
    assert [s.__dict__ for s in a.shipments] == [s.__dict__ for s in b.shipments]
    assert a.ledger.history_records() == b.ledger.history_records()


def test_scenario_fingerprints():
    cfg = CONFIG_VARIANTS["default"]
    assert generate_scenario(cfg, 7).fingerprint() == generate_scenario(cfg, 7).fingerprint()
    assert generate_scenario(cfg, 7).fingerprint() != generate_scenario(cfg, 8).fingerprint()


@pytest.mark.parametrize("policy", POLICY_NAMES)
def test_running_a_policy_does_not_mutate_scenario(policy):
    sc = generate_scenario(CONFIG_VARIANTS["default"], 5)
    fp = sc.fingerprint()
    CircularMatchModel(sc, policy=policy).run()
    assert sc.fingerprint() == fp
    assert all(not b.released and b.reserved == 0 for b in sc.batches)
