"""Coordination policies.

Milestone 1 implements P0: reactive direct matching without hubs.

The matching function is pure and deterministic: it consumes no randomness,
reads only material that has already been released (inspected grade, actual
quantity), and returns allocation decisions that the model then applies.
Contractor size is never used (owner decision D4).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from .config import ModelConfig
from .entities import ConstructionRequest, MaterialBatch

TOL = 1e-9


@dataclass(frozen=True)
class Allocation:
    batch_id: str
    request_id: str
    tonnes: float
    distance_km: float
    arrival_week: int
    unit_cost: float  # EUR/t delivered (handling + transport)
    explanation: dict = field(compare=False)


def distance_km(batch: MaterialBatch, request: ConstructionRequest) -> float:
    """Euclidean distance in the synthetic region (a stated simplification)."""
    return math.hypot(batch.x - request.x, batch.y - request.y)


def transport_weeks(dist: float, cfg: ModelConfig) -> int:
    return int(dist // cfg.km_per_week)


def assess(batch: MaterialBatch, request: ConstructionRequest, week: int, cfg: ModelConfig):
    """Check one batch-request pair at ``week``.

    Returns ``(reasons, details)`` where ``reasons`` is an empty list if feasible.
    Category mismatch is reported as a reason as well, for completeness.
    """
    reasons: list[str] = []
    dist = distance_km(batch, request)
    arrival = week + transport_weeks(dist, cfg)
    unit_cost = batch.handling_cost + cfg.transport_cost_per_tkm * dist
    if batch.category != request.category:
        reasons.append("category")
    if batch.inspected_grade < request.min_grade:
        reasons.append("quality")
    if dist > cfg.d_max_km + TOL:
        reasons.append("distance")
    if arrival < request.earliest_week:
        reasons.append("too_early")
    if arrival > request.deadline_week:
        reasons.append("too_late")
    if unit_cost > request.max_unit_cost + TOL:
        reasons.append("cost")
    details = {
        "distance_km": round(dist, 3),
        "arrival_week": arrival,
        "unit_cost": round(unit_cost, 3),
        "supplied_grade": batch.inspected_grade,
        "required_grade": request.min_grade,
        "window": [request.earliest_week, request.deadline_week],
        "max_unit_cost": request.max_unit_cost,
    }
    return reasons, details


def request_priority_key(request: ConstructionRequest, rule: str):
    if rule == "fifo":
        return (request.post_week, request.request_id)
    if rule == "edf":
        return (request.deadline_week, request.post_week, request.request_id)
    raise ValueError(f"unknown priority rule {rule!r}")


def reactive_match(
    week: int,
    open_requests: list[ConstructionRequest],
    available_batches: list[MaterialBatch],
    cfg: ModelConfig,
    priority: str = "fifo",
) -> list[Allocation]:
    """P0 greedy matching of released, on-site material to open requests.

    Requests are served in priority order (FIFO by posting week by default,
    ties by id). For each request, feasible batches are drawn oldest-release
    first, then lowest delivered unit cost, then batch id, until the request is
    met or no feasible material remains. Partial fulfilment is allowed.
    """
    remaining_supply = {b.batch_id: b.remaining for b in available_batches}
    by_category: dict[str, list[MaterialBatch]] = {}
    for b in available_batches:
        by_category.setdefault(b.category, []).append(b)

    allocations: list[Allocation] = []
    for req in sorted(open_requests, key=lambda r: request_priority_key(r, priority)):
        need = req.remaining
        if need <= TOL:
            continue
        candidates = []
        rejected: Counter = Counter()
        for b in by_category.get(req.category, []):
            if remaining_supply[b.batch_id] <= TOL:
                rejected["exhausted_earlier_this_week"] += 1
                continue
            reasons, details = assess(b, req, week, cfg)
            if reasons:
                rejected.update(reasons)
                continue
            candidates.append((b.actual_week, details["unit_cost"], b.batch_id, b, details))
        candidates.sort(key=lambda c: c[:3])
        n_feasible = len(candidates)
        for rank, (_, _, _, b, details) in enumerate(candidates):
            if need <= TOL:
                break
            take = min(need, remaining_supply[b.batch_id])
            remaining_supply[b.batch_id] -= take
            need -= take
            explanation = {
                "policy": "P0_reactive_direct",
                "priority_rule": priority,
                "request_priority_key": list(request_priority_key(req, priority)),
                "category": req.category,
                "criteria": details,
                "tonnes": round(take, 6),
                "request_remaining_before": round(need + take, 6),
                "supplier_rank": rank + 1,
                "n_feasible_batches": n_feasible,
                "rejected_same_category_by_reason": dict(sorted(rejected.items())),
                "supply_order_rule": "oldest release, then lowest unit cost, then id",
            }
            allocations.append(
                Allocation(
                    b.batch_id,
                    req.request_id,
                    take,
                    distance_km(b, req),  # unrounded, for accounting
                    details["arrival_week"],
                    b.handling_cost + cfg.transport_cost_per_tkm * distance_km(b, req),
                    explanation,
                )
            )
    return allocations
