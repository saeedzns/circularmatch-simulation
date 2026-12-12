import math

import pytest

from circularmatch.config import ModelConfig
from circularmatch.entities import ConstructionRequest, MaterialBatch
from circularmatch.environment import Firm, Scenario
from circularmatch.metrics import compute_metrics
from circularmatch.model import CircularMatchModel


def test_shipment_cost_and_vehicle_accounting():
    cfg = ModelConfig(
        warmup_weeks=0,
        eval_weeks=1,
        transport_cost_per_tkm=0.2,
        payload_tonnes=25.0,
        empty_return_factor=0.5,
    )
    b = MaterialBatch("B", "D00", "envelope", 0, 0, 0, 0, 30.0, 2, 0, 30.0, 2, 2, 4.0)
    r = ConstructionRequest("R", "C00", "large", "envelope", 3, 4, 0, 0, 1, 30.0, 2, 100.0)
    sc = Scenario(
        None, cfg, [Firm("D00", "demolition")], [Firm("C00", "contractor", "large")], [b], [r]
    )
    m = CircularMatchModel(sc).run(3)
    (s,) = m.shipments
    assert s.distance_km == pytest.approx(5.0)
    assert s.tonne_km == pytest.approx(150.0)
    assert s.vehicle_trips == 2  # ceil(30 / 25)
    assert s.vehicle_km == pytest.approx(2 * 5.0 * 1.5)
    assert s.transport_cost == pytest.approx(0.2 * 150.0)
    assert s.handling_cost == pytest.approx(4.0 * 30.0)
    met = compute_metrics(m)
    assert met["sys_illustrative_co2e_kg_tkm_based"] == pytest.approx(150.0 * 0.1)


def test_transport_time_delays_arrival_and_respects_window():
    cfg = ModelConfig(warmup_weeks=0, eval_weeks=1, km_per_week=10.0, d_max_km=100)
    b = MaterialBatch("B", "D00", "interior", 0, 0, 0, 0, 5.0, 3, 0, 5.0, 3, 5, 1.0)
    r = ConstructionRequest("R", "C00", "small", "interior", 25, 0, 0, 0, 3, 5.0, 1, 100.0)
    sc = Scenario(
        None, cfg, [Firm("D00", "demolition")], [Firm("C00", "contractor", "small")], [b], [r]
    )
    m = CircularMatchModel(sc).run(6)
    (s,) = m.shipments
    assert (s.ship_week, s.arrival_week) == (0, 2)  # floor(25/10) = 2 weeks in transit
    assert m.ledger.history[1].in_transit == pytest.approx(5.0)
    assert m.ledger.history[2].delivered == pytest.approx(5.0)


def test_drain_covers_latest_cohort_deadline():
    cfg = ModelConfig()
    latest_close = cfg.eval_end - 1 + cfg.post_lead_range[1] + cfg.window_length_range[1] + 1
    assert latest_close < cfg.total_weeks


def test_default_toml_loads_and_rejects_unknown_keys(tmp_path):
    assert ModelConfig.from_toml("configs/default.toml") == ModelConfig()
    cfg = ModelConfig.from_toml("configs/default.toml")
    assert cfg.eval_weeks == 52
    bad = tmp_path / "bad.toml"
    bad.write_text("not_a_parameter = 1\n")
    with pytest.raises(ValueError):
        ModelConfig.from_toml(bad)


def test_metric_cohort_uses_posting_week():
    cfg = ModelConfig(warmup_weeks=2, eval_weeks=2)
    reqs = [
        ConstructionRequest(f"R{w}", "C00", "small", "interior", 0, 0, w, w, w + 1, 1.0, 1, 1.0)
        for w in range(6)
    ]
    sc = Scenario(None, cfg, [], [Firm("C00", "contractor", "small")], [], reqs)
    met = compute_metrics(CircularMatchModel(sc).run())
    assert met["n_requests"] == 2  # post weeks 2 and 3 only
    assert met["requested_t"] == 2.0
    assert not math.isnan(met["fulfilment_share_qty"])


@pytest.mark.parametrize(
    "bad",
    [
        {"hub_rule": "nearest"},
        {"hub_capacity_tonnes": -1.0},
        {"d_max_km": -5.0},
        {"hub_sojourn_weeks": 4, "onsite_sojourn_weeks": 4},
    ],
)
def test_config_rejects_invalid_hub_settings(bad):
    with pytest.raises(ValueError):
        ModelConfig(**bad)
