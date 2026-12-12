"""Coordination rules (all pure, deterministic and size-blind).

Policies (2x2 factorial):

==========  ===========  =============
Policy      Reservation  Regional hubs
==========  ===========  =============
P0          no           no
P1          yes          no
P2          no           yes
P3          yes          yes
==========  ===========  =============

* :func:`reactive_match` allocates *released* material (on site or at hubs).
* :func:`reserve` commits *announced, unreleased* batches to requests using only
  the :class:`~circularmatch.entities.AnnouncedBatch` information view.
* :func:`route_to_hubs` moves unmatched on-site material to hubs when its
  on-site sojourn is about to end.

None of these functions consume randomness or read contractor size.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from .config import ModelConfig
from .entities import AnnouncedBatch, ConstructionRequest

TOL = 1e-9

POLICIES: dict[str, tuple[bool, bool]] = {
    # name: (early reservation, regional hubs)
    "P0": (False, False),
    "P1": (True, False),
    "P2": (False, True),
    "P3": (True, True),
}


# --------------------------------------------------------------------------- helpers
def dist(ax: float, ay: float, bx: float, by: float) -> float:
    """Euclidean distance in the synthetic region (a stated simplification)."""
    return math.hypot(ax - bx, ay - by)


def transport_weeks(d: float, cfg: ModelConfig) -> int:
    return int(d // cfg.km_per_week)


def hubs_by_distance(x: float, y: float, cfg: ModelConfig) -> list[tuple[float, str]]:
    """Hubs sorted by (distance, hub id)."""
    return sorted(
        (dist(x, y, hx, hy), hid)
        for hid, (hx, hy) in zip(cfg.hub_ids, cfg.hub_locations, strict=True)
    )


def nearest_hub(x: float, y: float, cfg: ModelConfig) -> str | None:
    ranked = hubs_by_distance(x, y, cfg)
    return ranked[0][1] if ranked else None


def request_priority_key(request: ConstructionRequest, rule: str):
    if rule == "fifo":
        return (request.post_week, request.request_id)
    if rule == "edf":
        return (request.deadline_week, request.post_week, request.request_id)
    raise ValueError(f"unknown priority rule {rule!r}")


# --------------------------------------------------------------------------- supply view
@dataclass(frozen=True)
class SupplySource:
    """Released material that can be shipped this week: an on-site batch or a hub lot.

    ``base_unit_cost`` is everything per tonne except the final transport leg:
    origin handling for a site; for a hub lot, sunk cost + storage so far +
    outbound handling.
    """

    source_id: str
    kind: str  # "site" | "hub"
    batch_id: str
    hub_id: str | None
    category: str
    grade: int
    x: float
    y: float
    available: float  # unreserved physical tonnes
    release_week: int
    base_unit_cost: float


@dataclass(frozen=True)
class Allocation:
    source_id: str
    kind: str
    batch_id: str
    hub_id: str | None
    request_id: str
    tonnes: float
    distance_km: float
    arrival_week: int
    unit_cost: float  # EUR/t delivered, all-in
    explanation: dict = field(compare=False)


def assess(src: SupplySource, req: ConstructionRequest, week: int, cfg: ModelConfig):
    """Check one source-request pair at ``week``. Returns ``(reasons, details)``.

    ``reasons`` is empty when the pair is feasible.
    """
    reasons: list[str] = []
    d = dist(src.x, src.y, req.x, req.y)
    arrival = week + transport_weeks(d, cfg)
    unit_cost = src.base_unit_cost + cfg.transport_cost_per_tkm * d
    if src.category != req.category:
        reasons.append("category")
    if src.grade < req.min_grade:
        reasons.append("quality")
    if d > cfg.d_max_km + TOL:
        reasons.append("distance")
    if arrival < req.earliest_week:
        reasons.append("too_early")
    if arrival > req.deadline_week:
        reasons.append("too_late")
    if unit_cost > req.max_unit_cost + TOL:
        reasons.append("cost")
    strict = cfg.hub_rule == "strict"
    if src.kind == "hub" and strict and nearest_hub(req.x, req.y, cfg) != src.hub_id:
        reasons.append("strict_hub_rule")
    details = {
        "channel": "hub" if src.kind == "hub" else "direct",
        "hub_id": src.hub_id,
        "distance_km": round(d, 3),
        "arrival_week": arrival,
        "unit_cost": round(unit_cost, 3),
        "supplied_grade": src.grade,
        "required_grade": req.min_grade,
        "window": [req.earliest_week, req.deadline_week],
        "max_unit_cost": req.max_unit_cost,
    }
    return reasons, details, d, unit_cost


# --------------------------------------------------------------------------- matching
def reactive_match(
    week: int,
    open_requests: list[ConstructionRequest],
    sources: list[SupplySource],
    cfg: ModelConfig,
    priority: str = "fifo",
    policy: str = "P0",
) -> list[Allocation]:
    """Greedy matching of released material to the unreserved need of open requests.

    Requests are served in priority order (FIFO by posting week by default,
    ties by id). For each request, feasible sources are drawn oldest release
    first, then lowest delivered unit cost, then source id, until the request
    is met or no feasible material remains. Partial fulfilment is allowed.
    """
    remaining = {s.source_id: s.available for s in sources}
    by_category: dict[str, list[SupplySource]] = {}
    for s in sources:
        by_category.setdefault(s.category, []).append(s)

    allocations: list[Allocation] = []
    for req in sorted(open_requests, key=lambda r: request_priority_key(r, priority)):
        need = req.unreserved_need
        if need <= TOL:
            continue
        candidates = []
        rejected: Counter = Counter()
        for s in by_category.get(req.category, []):
            if remaining[s.source_id] <= TOL:
                rejected["exhausted_earlier_this_week"] += 1
                continue
            reasons, details, d, unit_cost = assess(s, req, week, cfg)
            if reasons:
                rejected.update(reasons)
                continue
            candidates.append((s.release_week, unit_cost, s.source_id, s, details, d))
        candidates.sort(key=lambda c: c[:3])
        n_feasible = len(candidates)
        for rank, (_, unit_cost, _, s, details, d) in enumerate(candidates):
            if need <= TOL:
                break
            take = min(need, remaining[s.source_id])
            remaining[s.source_id] -= take
            need -= take
            explanation = {
                "policy": policy,
                "decision": "reactive_match",
                "source_id": s.source_id,
                "priority_rule": priority,
                "request_priority_key": list(request_priority_key(req, priority)),
                "category": req.category,
                "criteria": details,
                "tonnes": round(take, 6),
                "request_unreserved_need_before": round(need + take, 6),
                "supplier_rank": rank + 1,
                "n_feasible_sources": n_feasible,
                "rejected_same_category_by_reason": dict(sorted(rejected.items())),
                "supply_order_rule": "oldest release, then lowest unit cost, then id",
            }
            allocations.append(
                Allocation(
                    s.source_id,
                    s.kind,
                    s.batch_id,
                    s.hub_id,
                    req.request_id,
                    take,
                    d,
                    details["arrival_week"],
                    unit_cost,
                    explanation,
                )
            )
    return allocations


# --------------------------------------------------------------------------- reservation
@dataclass(frozen=True)
class ReservationDecision:
    batch_id: str
    request_id: str
    tonnes: float
    explanation: dict = field(compare=False)


def reservable_ship_weeks(view: AnnouncedBatch, week: int) -> range:
    """Ship weeks the coordinator *believes* possible, from announced information only.

    Believed release = max(current week, expected week): if the expected week has
    passed without release, the coordinator knows only that release is later.
    """
    believed = max(week, view.expected_week)
    return range(believed, believed + view.onsite_sojourn)


def assess_reservation(view: AnnouncedBatch, req: ConstructionRequest, week: int, cfg):
    reasons: list[str] = []
    d = dist(view.x, view.y, req.x, req.y)
    tau = transport_weeks(d, cfg)
    unit_cost = view.handling_cost + cfg.transport_cost_per_tkm * d
    if view.category != req.category:
        reasons.append("category")
    if view.announced_grade < req.min_grade:
        reasons.append("announced_quality")
    if d > cfg.d_max_km + TOL:
        reasons.append("distance")
    if unit_cost > req.max_unit_cost + TOL:
        reasons.append("cost")
    ship_weeks = [
        s
        for s in reservable_ship_weeks(view, week)
        if req.earliest_week <= s + tau <= req.deadline_week
    ]
    if not ship_weeks:
        reasons.append("expected_timing")
    elif (
        cfg.reservation_horizon_weeks is not None
        and ship_weeks[0] - week > cfg.reservation_horizon_weeks
    ):
        # Reservation horizon: material may be locked only if it is expected to leave the
        # site within the horizon (earliest believed feasible ship week <= week + horizon).
        reasons.append("beyond_reservation_horizon")
    details = {
        "distance_km": round(d, 3),
        "expected_week": view.expected_week,
        "believed_ship_weeks": [ship_weeks[0], ship_weeks[-1]] if ship_weeks else None,
        "unit_cost": round(unit_cost, 3),
        "announced_grade": view.announced_grade,
        "required_grade": req.min_grade,
        "window": [req.earliest_week, req.deadline_week],
    }
    return reasons, details, unit_cost


def reserve(
    week: int,
    open_requests: list[ConstructionRequest],
    announced: list[AnnouncedBatch],
    cfg: ModelConfig,
    priority: str = "fifo",
    policy: str = "P1",
) -> list[ReservationDecision]:
    """Reserve announced, unreleased supply for the unreserved need of open requests.

    Uses only announcement information (forecast quantity, announced grade,
    expected week). Reservations are for direct delivery from the origin site.
    Supply order: earliest believed release, then lowest unit cost, then id.
    """
    free = {v.batch_id: max(0.0, v.announced_quantity - v.reserved) for v in announced}
    decisions: list[ReservationDecision] = []
    for req in sorted(open_requests, key=lambda r: request_priority_key(r, priority)):
        need = req.unreserved_need
        if need <= TOL:
            continue
        candidates, rejected = [], Counter()
        for v in announced:
            if v.category != req.category:
                continue
            if free[v.batch_id] <= TOL:
                rejected["fully_reserved"] += 1
                continue
            reasons, details, unit_cost = assess_reservation(v, req, week, cfg)
            if reasons:
                rejected.update(reasons)
                continue
            believed = max(week, v.expected_week)
            candidates.append((believed, unit_cost, v.batch_id, details))
        candidates.sort(key=lambda c: c[:3])
        for rank, (_, _, bid, details) in enumerate(candidates):
            if need <= TOL:
                break
            take = min(need, free[bid])
            free[bid] -= take
            need -= take
            decisions.append(
                ReservationDecision(
                    bid,
                    req.request_id,
                    take,
                    {
                        "policy": policy,
                        "decision": "reserve",
                        "information_used": "announcement only (forecast quantity, "
                        "announced grade, expected week)",
                        "priority_rule": priority,
                        "criteria": details,
                        "tonnes": round(take, 6),
                        "supplier_rank": rank + 1,
                        "n_feasible_announcements": len(candidates),
                        "rejected_same_category_by_reason": dict(sorted(rejected.items())),
                    },
                )
            )
    return decisions


# --------------------------------------------------------------------------- hub routing
@dataclass(frozen=True)
class RouteDecision:
    batch_id: str
    hub_id: str
    tonnes: float
    distance_km: float
    explanation: dict = field(compare=False)


def route_to_hubs(
    week: int,
    due: list[tuple[str, float, float, float, int]],
    spare: dict[str, float],
    cfg: ModelConfig,
) -> list[RouteDecision]:
    """Route unreserved on-site material whose on-site sojourn ends next week.

    ``due`` items are ``(batch_id, x, y, tonnes, release_week)``. ``spare`` is
    each hub's spare capacity (capacity - on hand - inbound). Relaxed rule:
    fill hubs within D_max in order of distance. Strict rule: only the nearest
    hub, if within D_max. Material that does not fit stays on site and expires.
    """
    spare = dict(spare)
    out: list[RouteDecision] = []
    for batch_id, x, y, tonnes, _ in sorted(due, key=lambda d: (d[4], d[0])):
        ranked = hubs_by_distance(x, y, cfg)
        if cfg.hub_rule == "strict":
            ranked = ranked[:1]
        left = tonnes
        considered = []
        for d, hid in ranked:
            considered.append(
                {"hub_id": hid, "distance_km": round(d, 3), "spare_t": round(spare[hid], 6)}
            )
            if left <= TOL:
                break
            if d > cfg.d_max_km + TOL or spare[hid] <= TOL:
                continue
            take = min(left, spare[hid])
            spare[hid] -= take
            left -= take
            out.append(
                RouteDecision(
                    batch_id,
                    hid,
                    take,
                    d,
                    {
                        "decision": "route_to_hub",
                        "trigger": "on-site sojourn ends next week; material unmatched "
                        "and unreserved",
                        "hub_rule": cfg.hub_rule,
                        "hubs_considered": considered.copy(),
                        "tonnes": round(take, 6),
                        "left_on_site_after": round(left, 6),
                    },
                )
            )
    return out
