"""Information availability: decisions must not depend on unrevealed information."""

import dataclasses

import pytest

from circularmatch import agents
from circularmatch.entities import AnnouncedBatch
from circularmatch.environment import generate_scenario
from circularmatch.model import CircularMatchModel

from .conftest import CONFIG_VARIANTS, POLICY_NAMES


@pytest.mark.parametrize("policy", POLICY_NAMES)
def test_coordinator_inputs_are_information_views(monkeypatch, policy):
    weeks = {"match": [], "reserve": []}
    model_ref = {}
    orig_match, orig_reserve = agents.reactive_match, agents.reserve

    def spy_match(week, requests, sources, cfg, priority, pol):
        m = model_ref["m"]
        for s in sources:
            b = m.batches[s.batch_id]
            assert b.released and b.actual_week <= week
            if s.kind == "site":
                assert week < b.expiry_week
        for r in requests:
            assert r.posted and r.post_week <= week <= r.deadline_week
        weeks["match"].append(week)
        return orig_match(week, requests, sources, cfg, priority, pol)

    def spy_reserve(week, requests, announced, cfg, priority, pol):
        m = model_ref["m"]
        for v in announced:
            assert type(v) is AnnouncedBatch
            assert not hasattr(v, "actual_quantity") and not hasattr(v, "inspected_grade")
            b = m.batches[v.batch_id]
            assert b.announce_week <= week and not b.released
        weeks["reserve"].append(week)
        return orig_reserve(week, requests, announced, cfg, priority, pol)

    monkeypatch.setattr(agents, "reactive_match", spy_match)
    monkeypatch.setattr(agents, "reserve", spy_reserve)
    m = CircularMatchModel(generate_scenario(CONFIG_VARIANTS["default"], 11), policy=policy)
    model_ref["m"] = m
    m.run()
    assert weeks["match"] == list(range(m.cfg.total_weeks))
    expected_reserve = list(range(m.cfg.total_weeks)) if policy in ("P1", "P3") else []
    assert weeks["reserve"] == expected_reserve


@pytest.mark.parametrize("policy", POLICY_NAMES)
@pytest.mark.parametrize("cutoff", [20, 40])
def test_perturbing_future_realisations_does_not_change_past_decisions(policy, cutoff):
    """Change information not yet revealed at ``cutoff``: realised values of batches
    released at or after ``cutoff``, announcements made at or after ``cutoff`` and
    requests posted at or after ``cutoff``. Every decision before ``cutoff``
    (shipments and reservations) must be identical (no look-ahead)."""
    base = generate_scenario(CONFIG_VARIANTS["default"], 13)
    pert = base.fresh_copy()
    for b in pert.batches:
        if b.actual_week >= cutoff:
            b.actual_quantity *= 0.3
            b.inspected_grade = 1
            b.actual_week += 2
        if b.announce_week >= cutoff:
            b.announced_quantity *= 3.0
            b.announced_grade = 3
    for i, r in enumerate(pert.requests):
        if r.post_week >= cutoff:
            pert.requests[i] = dataclasses.replace(r, quantity=r.quantity * 2.0, min_grade=1)
    a = CircularMatchModel(base, policy=policy).run()
    b = CircularMatchModel(pert, policy=policy).run()

    def ships(m):
        return [s.__dict__ for s in m.shipments if s.ship_week < cutoff]

    def reservations(m):
        return [
            r.__dict__ | {"tonnes": None, "status": None, "cancel_reason": None}
            for r in m.reservations.values()
            if r.created_week < cutoff
        ]

    assert ships(a) == ships(b)
    assert reservations(a) == reservations(b)
    assert len(ships(a)) > 0
    if policy in ("P1", "P3"):
        assert len(reservations(a)) > 0
