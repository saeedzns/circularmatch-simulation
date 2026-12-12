"""Information availability: decisions must not depend on unrevealed information."""

import dataclasses

import pytest

from circularmatch import agents
from circularmatch.environment import generate_scenario
from circularmatch.model import CircularMatchModel

from .conftest import CONFIG_VARIANTS


def test_matcher_only_sees_released_material_and_posted_requests(monkeypatch):
    seen = []
    original = agents.reactive_match

    def spy(week, requests, batches, cfg, priority):
        for b in batches:
            assert b.released and b.actual_week <= week < b.expiry_week
        for r in requests:
            assert r.posted and r.post_week <= week <= r.deadline_week
        seen.append(week)
        return original(week, requests, batches, cfg, priority)

    monkeypatch.setattr(agents, "reactive_match", spy)
    model = CircularMatchModel(generate_scenario(CONFIG_VARIANTS["default"], 11)).run()
    assert seen == list(range(model.cfg.total_weeks))


@pytest.mark.parametrize("cutoff", [20, 40])
def test_perturbing_future_realisations_does_not_change_past_decisions(cutoff):
    """Change every batch released, and request posted, at or after ``cutoff``.
    Shipments decided before ``cutoff`` must be identical (no look-ahead)."""
    base = generate_scenario(CONFIG_VARIANTS["default"], 13)
    pert = base.fresh_copy()
    for b in pert.batches:
        if b.actual_week >= cutoff:
            b.actual_quantity *= 3.0
            b.inspected_grade = 3
            b.announced_quantity *= 0.1  # forecasts also changed
    for i, r in enumerate(pert.requests):
        if r.post_week >= cutoff:
            pert.requests[i] = dataclasses.replace(r, quantity=r.quantity * 2.0, min_grade=1)
    a = CircularMatchModel(base).run()
    b = CircularMatchModel(pert).run()
    before = lambda m: [s.__dict__ for s in m.shipments if s.ship_week < cutoff]  # noqa: E731
    assert before(a) == before(b)
    assert len(before(a)) > 0
