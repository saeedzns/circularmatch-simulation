"""Hand-calculable toy scenario (expected results derived in docs/toy_example.md)."""

from __future__ import annotations

from .config import ModelConfig
from .entities import ConstructionRequest, MaterialBatch
from .environment import Firm, Scenario

TOY_CONFIG = ModelConfig(
    warmup_weeks=0,
    eval_weeks=3,
    d_max_km=50.0,
    onsite_sojourn_weeks=2,
    transport_cost_per_tkm=0.10,
    km_per_week=1000.0,
    payload_tonnes=25.0,
    empty_return_factor=1.0,
    post_lead_range=(0, 1),
    window_length_range=(0, 3),
)


def _batch(bid, cat, x, y, week, qty, grade, handling):
    return MaterialBatch(
        bid,
        "D00",
        cat,
        x,
        y,
        max(0, week - 1),
        week,
        qty,
        grade,
        week,
        qty,
        grade,
        TOY_CONFIG.onsite_sojourn_weeks,
        handling,
    )


def build_toy_scenario() -> Scenario:
    batches = [
        _batch("B1", "structural", 0.0, 0.0, 1, 30.0, 3, 5.0),
        _batch("B2", "interior", 10.0, 0.0, 2, 10.0, 2, 4.0),
    ]
    requests = [
        ConstructionRequest("R1", "C00", "small", "structural", 30.0, 40.0, 0, 0, 3, 20.0, 2, 15.0),
        ConstructionRequest("R2", "C01", "large", "structural", 0.0, 30.0, 1, 1, 4, 20.0, 3, 10.0),
        ConstructionRequest("R3", "C00", "small", "interior", 10.0, 10.0, 1, 2, 2, 15.0, 3, 20.0),
    ]
    firms_d = [Firm("D00", "demolition")]
    firms_c = [Firm("C00", "contractor", "small"), Firm("C01", "contractor", "large")]
    return Scenario(None, TOY_CONFIG, firms_d, firms_c, batches, requests)
