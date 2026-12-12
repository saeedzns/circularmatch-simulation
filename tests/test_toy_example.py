"""Hand-calculated toy example; derivation in docs/toy_example.md."""

import pytest

from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel
from circularmatch.toy import build_toy_scenario


@pytest.fixture
def toy():
    return CircularMatchModel(build_toy_scenario()).run(6)


def test_toy_allocations(toy):
    got = [(s.ship_week, s.batch_id, s.request_id, s.tonnes) for s in toy.shipments]
    assert got == [(1, "B1", "R1", 20.0), (1, "B1", "R2", 10.0)]


def test_toy_event_timing(toy):
    ev = {
        (e["event"], e.get("batch_id") or e.get("request_id")): (e["week"], e["tonnes"])
        for e in toy.events
        if e["event"] in ("discard", "unmet")
    }
    assert ev == {
        ("unmet", "R3"): (3, 15.0),
        ("discard", "B2"): (4, 10.0),
        ("unmet", "R2"): (5, 10.0),
    }


def test_toy_metrics(toy):
    m = compute_metrics(toy)
    assert m["requested_t"] == 55.0
    assert m["delivered_t"] == 30.0
    assert m["fulfilment_share_qty"] == pytest.approx(30 / 55)
    assert m["full_fill_share"] == pytest.approx(1 / 3)
    assert m["unmet_t"] == 25.0
    assert m["discarded_t"] == 10.0
    assert m["sys_tonne_km"] == pytest.approx(1300.0)
    assert m["sys_vehicle_km"] == pytest.approx(160.0)
    assert m["sys_transport_cost"] == pytest.approx(130.0)
    assert m["sys_handling_cost"] == pytest.approx(150.0)
    assert m["mean_wait_weeks_per_tonne"] == pytest.approx(20 / 30)
    assert m["groups"]["small"]["fulfilment_share_qty"] == pytest.approx(20 / 35)
    assert m["groups"]["large"]["fulfilment_share_qty"] == pytest.approx(0.5)
    assert m["abs_disparity_fulfilment_share_qty"] == pytest.approx(20 / 35 - 0.5)


def test_toy_explanation_records_rejection(toy):
    # R3 (interior, grade>=3) never received B2 (grade 2): no shipment and unmet booked.
    assert all(s.request_id != "R3" for s in toy.shipments)
    first = toy.shipments[0].explanation
    assert first["criteria"]["distance_km"] == 50.0
    assert first["criteria"]["unit_cost"] == 10.0
    assert first["priority_rule"] == "fifo"
