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


# --------------------------------------------------------------------------- Milestone 2 toy
TOY2_CONFIG = ModelConfig(
    warmup_weeks=0,
    eval_weeks=6,  # cohort = requests posted in weeks 0-5 (all four); covers all movements
    d_max_km=40.0,
    onsite_sojourn_weeks=3,
    transport_cost_per_tkm=0.10,
    km_per_week=1000.0,
    payload_tonnes=25.0,
    empty_return_factor=1.0,
    post_lead_range=(0, 2),
    window_length_range=(0, 4),
    hub_locations=((40.0, 0.0),),
    hub_capacity_tonnes=15.0,
    hub_sojourn_weeks=6,
    hub_inbound_handling_per_t=1.0,
    hub_outbound_handling_per_t=1.0,
    hub_storage_cost_per_t_week=0.5,
)


def build_toy2_scenario() -> Scenario:
    """Two batches, four requests, one hub. Expected results: docs/toy_example.md, part 2."""

    def batch(bid, cat, week, qty, announced_grade, inspected_grade):
        return MaterialBatch(
            bid,
            "D00",
            cat,
            0.0,
            0.0,
            0,
            week,
            qty,
            announced_grade,
            week,
            qty,
            inspected_grade,
            TOY2_CONFIG.onsite_sojourn_weeks,
            2.0,
        )

    batches = [
        batch("B1", "structural", 2, 20.0, 3, 3),
        batch("B2", "envelope", 1, 10.0, 3, 2),  # announced 3, inspected 2
    ]

    def req(rid, cid, size, cat, x, y, post, earliest, deadline, qty, grade):
        return ConstructionRequest(
            rid, cid, size, cat, x, y, post, earliest, deadline, qty, grade, 30.0
        )

    requests = [
        req("R1", "C01", "large", "structural", 30.0, 0.0, 0, 4, 8, 20.0, 2),
        req("R2", "C00", "small", "structural", 0.0, 30.0, 2, 2, 3, 10.0, 1),
        req("R3", "C00", "small", "envelope", 80.0, 0.0, 0, 5, 7, 10.0, 2),
        req("R4", "C00", "small", "envelope", 10.0, 0.0, 0, 1, 2, 5.0, 3),
    ]
    firms_d = [Firm("D00", "demolition")]
    firms_c = [Firm("C00", "contractor", "small"), Firm("C01", "contractor", "large")]
    return Scenario(None, TOY2_CONFIG, firms_d, firms_c, batches, requests)
