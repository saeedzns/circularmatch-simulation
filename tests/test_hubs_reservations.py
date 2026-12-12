"""Milestone 2: hand-calculated toy for P0-P3, equivalence, capacity and cancellation tests."""

import dataclasses
import math

import pytest

from circularmatch.config import ModelConfig
from circularmatch.entities import AnnouncedBatch, ConstructionRequest, MaterialBatch
from circularmatch.environment import Firm, Scenario, generate_scenario
from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel
from circularmatch.policies import hubs_by_distance, reservable_ship_weeks
from circularmatch.toy import build_toy2_scenario

from .conftest import DEV_TEST_SEEDS

# ----------------------------------------------------------------------- toy 2 (by hand)
EXPECTED = {
    # policy: deliveries (week, leg, batch, request, tonnes), fulfilment, small, large,
    #         tonne-km, vehicle-km, transport, handling, storage, discarded, cancelled
    "P0": (
        [(2, "direct", "B1", "R2", 10.0), (4, "direct", "B1", "R1", 10.0)],
        20 / 45,
        10 / 25,
        10 / 20,
        600,
        120,
        60,
        40,
        0,
        10,
        0,
    ),
    "P1": ([(4, "direct", "B1", "R1", 20.0)], 20 / 45, 0 / 25, 20 / 20, 600, 60, 60, 40, 0, 10, 5),
    "P2": (
        [
            (2, "direct", "B1", "R2", 10.0),
            (3, "to_hub", "B2", None, 10.0),
            (4, "direct", "B1", "R1", 10.0),
            (5, "from_hub", "B2", "R3", 10.0),
        ],
        30 / 45,
        20 / 25,
        10 / 20,
        1400,
        280,
        140,
        80,
        10,
        0,
        0,
    ),
    "P3": (
        [
            (3, "to_hub", "B2", None, 10.0),
            (4, "direct", "B1", "R1", 20.0),
            (5, "from_hub", "B2", "R3", 10.0),
        ],
        30 / 45,
        10 / 25,
        20 / 20,
        1400,
        220,
        140,
        80,
        10,
        0,
        5,
    ),
}


@pytest.mark.parametrize("policy", list(EXPECTED))
def test_toy2_hand_calculation(policy):
    (moves, ful, small, large, tkm, vkm, tc, hc, sc, disc, canc) = EXPECTED[policy]
    m = CircularMatchModel(build_toy2_scenario(), policy=policy).run()
    got = [(s.ship_week, s.leg, s.batch_id, s.request_id, s.tonnes) for s in m.shipments]
    assert got == moves
    x = compute_metrics(m)
    assert x["n_requests"] == 4 and x["requested_t"] == 45
    assert x["fulfilment_share_qty"] == pytest.approx(ful)
    assert x["groups"]["small"]["fulfilment_share_qty"] == pytest.approx(small)
    assert x["groups"]["large"]["fulfilment_share_qty"] == pytest.approx(large)
    assert x["sys_tonne_km"] == pytest.approx(tkm)
    assert x["sys_vehicle_km"] == pytest.approx(vkm)
    assert x["sys_transport_cost"] == pytest.approx(tc)
    assert x["sys_handling_cost"] == pytest.approx(hc)
    assert x["sys_storage_cost"] == pytest.approx(sc)
    assert x["sys_logistics_cost"] == pytest.approx(tc + hc + sc)
    assert m.ledger.history[-1].discarded == pytest.approx(disc)
    assert x["reservation_cancelled_t"] == pytest.approx(canc)
    if policy in ("P2", "P3"):
        assert x["hub_mean_inventory_t"] == pytest.approx(20 / 6)
        assert x["hub_mean_utilisation"] == pytest.approx(20 / 6 / 15)
    else:
        assert math.isnan(x["hub_mean_inventory_t"]) and math.isnan(x["hub_mean_utilisation"])
    if canc:
        assert x["reservation_cancelled_t_by_reason"] == {"quality": 5.0}
        assert x["reservation_cancellation_share"] == pytest.approx(5 / 25)


def test_toy2_hub_lot_unit_cost_in_explanation():
    m = CircularMatchModel(build_toy2_scenario(), policy="P2").run()
    (s,) = [s for s in m.shipments if s.leg == "from_hub"]
    # sunk 2 + 1 + 0.1*40 = 7; storage 0.5*2 weeks = 1; outbound 1; leg 2: 0.1*40 = 4
    assert s.explanation["criteria"]["unit_cost"] == pytest.approx(13.0)
    assert s.explanation["criteria"]["channel"] == "hub"


# ----------------------------------------------------------------------- equivalences
def _moves(m):
    """Shipments with the policy label removed from the explanation (it differs by design)."""
    out = []
    for s in m.shipments:
        d = dict(s.__dict__)
        d["explanation"] = {k: v for k, v in s.explanation.items() if k != "policy"}
        out.append(d)
    return out


@pytest.mark.parametrize("seed", DEV_TEST_SEEDS)
@pytest.mark.parametrize(("hub_policy", "base_policy"), [("P2", "P0"), ("P3", "P1")])
def test_zero_hub_capacity_equals_no_hub_policy(seed, hub_policy, base_policy):
    sc = generate_scenario(ModelConfig(hub_capacity_tonnes=0.0), seed)
    a = CircularMatchModel(sc, policy=hub_policy).run()
    b = CircularMatchModel(sc, policy=base_policy).run()
    assert _moves(a) == _moves(b)
    assert a.ledger.history[-1].hub == 0


@pytest.mark.parametrize("seed", DEV_TEST_SEEDS)
@pytest.mark.parametrize(("res_policy", "base_policy"), [("P1", "P0"), ("P3", "P2")])
def test_announcement_at_release_makes_reservation_inert(seed, res_policy, base_policy):
    """If batches are announced only when released, nothing can be reserved in advance."""
    sc = generate_scenario(ModelConfig(), seed)
    for b in sc.batches:
        b.announce_week = b.actual_week
    a = CircularMatchModel(sc, policy=res_policy).run()
    b = CircularMatchModel(sc, policy=base_policy).run()
    assert not a.reservations
    assert _moves(a) == _moves(b)


# ----------------------------------------------------------------------- hub capacity
@pytest.mark.parametrize("policy", ["P2", "P3"])
@pytest.mark.parametrize("cap", [0.0, 15.0, 120.0])
def test_hub_capacity_never_exceeded_any_week(policy, cap):
    cfg = ModelConfig(hub_capacity_tonnes=cap)
    m = CircularMatchModel(generate_scenario(cfg, 31), policy=policy)
    for _ in range(cfg.total_weeks):
        m.step()
        for h in m.hubs.values():
            assert h.inventory + h.inbound <= cap + 1e-6


def test_unlimited_hub_capacity_routes_everything_reachable():
    cfg = ModelConfig(hub_capacity_tonnes=math.inf)
    m = CircularMatchModel(generate_scenario(cfg, 32), policy="P2").run()
    assert max(s.hub for s in m.ledger.history) > ModelConfig().hub_capacity_tonnes
    # with no capacity limit, only batches with no hub within D_max are discarded on site
    for e in m.events:
        if e["event"] == "discard" and e["location"] == "site":
            b = m.batches[e["batch_id"]]
            assert hubs_by_distance(b.x, b.y, cfg)[0][0] > cfg.d_max_km
    assert math.isnan(compute_metrics(m)["hub_mean_utilisation"])  # undefined for inf capacity


def test_relaxed_rule_uses_second_hub_when_nearest_is_full():
    cfg = ModelConfig(
        warmup_weeks=0,
        eval_weeks=4,
        hub_locations=((10.0, 0.0), (20.0, 0.0)),
        hub_capacity_tonnes=5.0,
        onsite_sojourn_weeks=1,
        d_max_km=50,
    )
    b = MaterialBatch("B", "D00", "interior", 0, 0, 0, 0, 8.0, 2, 0, 8.0, 2, 1, 1.0)
    sc = Scenario(None, cfg, [Firm("D00", "demolition")], [], [b], [])
    relaxed = CircularMatchModel(sc, policy="P2").run(2)
    assert [(s.hub_id, s.tonnes) for s in relaxed.shipments] == [("H0", 5.0), ("H1", 3.0)]
    strict_cfg = dataclasses.replace(cfg, hub_rule="strict")
    sc_strict = Scenario(None, strict_cfg, sc.demolition_firms, [], [b], [])
    strict = CircularMatchModel(sc_strict, policy="P2").run(2)
    assert [(s.hub_id, s.tonnes) for s in strict.shipments] == [("H0", 5.0)]
    assert strict.ledger.history[-1].discarded == pytest.approx(3.0)


def test_hub_extends_spatial_reach_via_two_legs():
    """Direct distance 80 km > D_max 40, but 40 + 40 km via the hub is feasible (toy 2, R3)."""
    p0 = CircularMatchModel(build_toy2_scenario(), policy="P0").run()
    p2 = CircularMatchModel(build_toy2_scenario(), policy="P2").run()
    assert p0.requests["R3"].unmet == 10.0
    assert p2.requests["R3"].unmet == 0.0


# ----------------------------------------------------------------------- reservations
def _scenario(cfg, batches, requests):
    firms_c = [Firm("C00", "contractor", "small"), Firm("C01", "contractor", "large")]
    return Scenario(None, cfg, [Firm("D00", "demolition")], firms_c, batches, requests)


CFG_R = ModelConfig(warmup_weeks=0, eval_weeks=10, d_max_km=100, onsite_sojourn_weeks=3)


def _batch(bid, expected, announced_q, actual_week, actual_q, ann_grade=3, insp_grade=3):
    return MaterialBatch(
        bid,
        "D00",
        "structural",
        0,
        0,
        0,
        expected,
        announced_q,
        ann_grade,
        actual_week,
        actual_q,
        insp_grade,
        3,
        1.0,
    )


def _req(rid, post, earliest, deadline, qty, grade=1, cid="C00", size="small"):
    return ConstructionRequest(
        rid, cid, size, "structural", 10, 0, post, earliest, deadline, qty, grade, 100.0
    )


def test_quantity_shortfall_cancels_latest_reservation_first():
    sc = _scenario(
        CFG_R,
        [_batch("B", 2, 30.0, 2, 20.0)],
        [_req("Ra", 0, 2, 6, 15.0), _req("Rb", 1, 2, 6, 15.0)],
    )
    m = CircularMatchModel(sc, policy="P1").run()
    cancels = [
        (e["request_id"], e["reason"], e["tonnes"]) for e in m.events if e["event"] == "cancel"
    ]
    assert cancels == [("Rb", "quantity", 10.0)]
    got = sorted((s.request_id, s.tonnes, s.reservation_id is not None) for s in m.shipments)
    assert got == [("Ra", 15.0, True), ("Rb", 5.0, True)]


def test_cancelled_demand_reopens_and_is_served_reactively_same_week():
    """Reserved batch B1 turns out grade 1 (< 3): reservation cancelled at release; the
    re-opened need is served the same week from another released batch B2."""
    sc = _scenario(
        CFG_R,
        [
            _batch("B1", 2, 10.0, 2, 10.0, ann_grade=3, insp_grade=1),
            _batch("B2", 9, 10.0, 2, 10.0, ann_grade=3, insp_grade=3),
        ],
        [_req("R", 0, 2, 5, 10.0, grade=3)],
    )
    sc.batches[1].announce_week = 2  # B2 unannounced until it is released
    m = CircularMatchModel(sc, policy="P1").run()
    assert [(e["week"], e["reason"]) for e in m.events if e["event"] == "cancel"] == [
        (2, "quality")
    ]
    assert [(s.ship_week, s.batch_id, s.reservation_id) for s in m.shipments] == [(2, "B2", None)]


def test_delay_beyond_deadline_cancels_and_frees_material():
    # expected week 2 but actually released week 8 > deadline 4: request closes at week 5
    sc = _scenario(CFG_R, [_batch("B", 2, 10.0, 8, 10.0)], [_req("R", 0, 2, 4, 10.0)])
    m = CircularMatchModel(sc, policy="P1").run()
    assert [(e["week"], e["reason"]) for e in m.events if e["event"] == "cancel"] == [
        (5, "deadline")
    ]
    assert m.requests["R"].unmet == 10.0
    assert m.batches["B"].reserved == 0.0


def test_late_release_inside_horizon_cancels_on_timing():
    # released week 5 > deadline 4 while the request is still... closed at week 5 first:
    # use a later deadline so the request is open but the window cannot be met by shipping
    sc = _scenario(CFG_R, [_batch("B", 2, 10.0, 5, 10.0)], [_req("R", 0, 2, 4, 10.0)])
    sc.requests[0].deadline_week = 5
    sc.config = dataclasses.replace(CFG_R, km_per_week=5.0)  # 10 km -> 2 weeks in transit
    m = CircularMatchModel(sc, policy="P1").run()
    assert [(e["week"], e["reason"]) for e in m.events if e["event"] == "cancel"] == [(5, "timing")]


def test_reservation_blocks_others_from_reserved_tonnes():
    """Owner Q3: reserved material is unavailable to a later, more urgent request."""
    sc = _scenario(
        CFG_R,
        [_batch("B", 2, 10.0, 2, 10.0)],
        [_req("Rlate", 0, 4, 6, 10.0, cid="C01", size="large"), _req("Rurgent", 1, 2, 3, 10.0)],
    )
    p0 = CircularMatchModel(sc, policy="P0").run()
    p1 = CircularMatchModel(sc, policy="P1").run()
    assert {s.request_id for s in p0.shipments} == {"Rurgent"}
    assert {s.request_id for s in p1.shipments} == {"Rlate"}


def test_reservation_tags_bounded_every_week():
    cfg = ModelConfig(grade_misclassification_prob=0.4, mean_supply_delay_weeks=3.0)
    m = CircularMatchModel(generate_scenario(cfg, 41), policy="P3")
    for _ in range(cfg.total_weeks):
        m.step()
        for b in m.batches.values():
            assert -1e-9 <= b.reserved
            if b.released:
                assert b.reserved <= b.remaining + 1e-6
            else:
                assert b.reserved <= b.announced_quantity + 1e-6
        for r in m.requests.values():
            assert -1e-9 <= r.reserved <= r.remaining + 1e-6
    assert any(e["event"] == "cancel" for e in m.events)


def test_overdue_announced_batch_is_believed_to_release_from_now_on():
    """Expected week 2 has passed without release (actual week 9). At week 6 the coordinator
    believes ship weeks 6..8 are possible, not 2..4, so a request for weeks 6-7 is reserved."""
    view = AnnouncedBatch.of(_batch("B", 2, 10.0, 9, 10.0))
    assert list(reservable_ship_weeks(view, 6)) == [6, 7, 8]
    assert list(reservable_ship_weeks(view, 1)) == [2, 3, 4]
    sc = _scenario(CFG_R, [_batch("B", 2, 10.0, 9, 10.0)], [_req("R", 6, 6, 7, 10.0)])
    m = CircularMatchModel(sc, policy="P1").run()
    assert [(r.created_week, r.status, r.cancel_reason) for r in m.reservations.values()] == [
        (6, "cancelled", "deadline")
    ]
