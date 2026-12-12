"""Extreme-condition and degenerate tests (Sargent 2013, PDF p5)."""

import math

import pytest

from circularmatch.config import ModelConfig
from circularmatch.entities import ConstructionRequest, MaterialBatch
from circularmatch.environment import Firm, Scenario, generate_scenario
from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel


def _run(sc):
    m = CircularMatchModel(sc).run()
    return m, compute_metrics(m)


def test_zero_supply():
    sc = generate_scenario(ModelConfig(), 21)
    sc.batches = []
    m, met = _run(sc)
    assert met["delivered_t"] == 0
    assert met["unmet_t"] == pytest.approx(met["requested_t"])
    assert met["fulfilment_share_qty"] == 0.0
    assert math.isnan(met["discard_share"])  # no released supply: undefined, not 0


def test_zero_demand():
    sc = generate_scenario(ModelConfig(), 22)
    sc.requests = []
    m, met = _run(sc)
    assert met["n_requests"] == 0
    assert math.isnan(met["fulfilment_share_qty"])
    assert math.isnan(met["abs_disparity_fulfilment_share_qty"])
    last = m.ledger.history[-1]
    assert last.delivered == 0
    assert last.discarded + last.on_site == pytest.approx(last.released_cum)


def test_no_feasible_matches_quality():
    sc = generate_scenario(ModelConfig(), 23)
    for b in sc.batches:
        b.inspected_grade = 1
    for r in sc.requests:
        r.min_grade = 3
    m, met = _run(sc)
    assert m.shipments == []
    assert met["discard_share"] == pytest.approx(1.0)


def test_zero_transport_distance_allowed_means_no_matches():
    m, met = _run(generate_scenario(ModelConfig(d_max_km=0.0), 24))
    assert m.shipments == []


def test_perfect_compatibility_full_fulfilment():
    cfg = ModelConfig(warmup_weeks=0, eval_weeks=1, d_max_km=1e9, onsite_sojourn_weeks=10)
    batches = [MaterialBatch("B", "D00", "structural", 0, 0, 0, 0, 100.0, 3, 0, 100.0, 3, 10, 1.0)]
    reqs = [
        ConstructionRequest(f"R{i}", "C00", "small", "structural", 5, 5, 0, 0, 4, 20.0, 1, 1e9)
        for i in range(3)
    ]
    sc = Scenario(
        None, cfg, [Firm("D00", "demolition")], [Firm("C00", "contractor", "small")], batches, reqs
    )
    m, met = _run(sc)
    assert met["fulfilment_share_qty"] == pytest.approx(1.0)
    assert met["full_fill_share"] == 1.0
    assert met["groups"]["small"]["n_requests"] == 3
    assert met["groups"]["large"]["n_requests"] == 0
    assert math.isnan(met["abs_disparity_fulfilment_share_qty"])  # missing group
    assert m.ledger.history[-1].discarded == pytest.approx(40.0)
