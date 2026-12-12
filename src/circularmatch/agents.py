"""Mesa agents. All behaviour is explicit and rule-based; no agent learns."""

from __future__ import annotations

from typing import TYPE_CHECKING

import mesa

from .entities import AnnouncedBatch, ConstructionRequest, HubLot, MaterialBatch
from .policies import (
    POLICIES,
    Allocation,
    ReservationDecision,
    RouteDecision,
    SupplySource,
    reactive_match,
    reserve,
    route_to_hubs,
)

if TYPE_CHECKING:
    from .model import CircularMatchModel


class DemolitionCompany(mesa.Agent):
    """Releases its batches at their realised release week (rule: no strategic withholding)."""

    def __init__(self, model: CircularMatchModel, firm_id: str, batches: list[MaterialBatch]):
        super().__init__(model)
        self.firm_id = firm_id
        self.batches = sorted(batches, key=lambda b: (b.actual_week, b.batch_id))

    def release(self, week: int) -> list[MaterialBatch]:
        out = []
        for b in self.batches:
            if b.actual_week == week and not b.released:
                b.released = True
                b.remaining = b.actual_quantity
                out.append(b)
        return out


class ConstructionContractor(mesa.Agent):
    """Posts requests at their posting week and accepts any allocation meeting all criteria."""

    def __init__(
        self,
        model: CircularMatchModel,
        firm_id: str,
        size_group: str,
        requests: list[ConstructionRequest],
    ):
        super().__init__(model)
        self.firm_id = firm_id
        self.size_group = size_group
        self.requests = sorted(requests, key=lambda r: (r.post_week, r.request_id))

    def post(self, week: int) -> list[ConstructionRequest]:
        out = []
        for r in self.requests:
            if r.post_week == week and not r.posted:
                r.posted = True
                r.remaining = r.quantity
                out.append(r)
        return out


class StorageHub(mesa.Agent):
    """Regional hub with finite capacity (on-hand plus inbound tonnes)."""

    def __init__(self, model: CircularMatchModel, hub_id: str, x: float, y: float, capacity: float):
        super().__init__(model)
        self.hub_id = hub_id
        self.x, self.y = x, y
        self.capacity = capacity
        self.lots: dict[str, HubLot] = {}
        self.inbound = 0.0

    @property
    def inventory(self) -> float:
        return sum(lot.remaining for lot in self.lots.values())

    @property
    def spare(self) -> float:
        return max(0.0, self.capacity - self.inventory - self.inbound)


class MatchingCoordinator(mesa.Agent):
    """Applies the configured policy's rules to the information it is given."""

    def __init__(self, model: CircularMatchModel, policy: str, priority: str):
        super().__init__(model)
        if policy not in POLICIES:
            raise ValueError(f"unknown policy {policy!r}")
        self.policy = policy
        self.priority = priority
        self.uses_reservation, self.uses_hubs = POLICIES[policy]

    def reserve(
        self, week: int, requests: list[ConstructionRequest], announced: list[AnnouncedBatch]
    ) -> list[ReservationDecision]:
        cfg = self.model.cfg
        return reserve(week, requests, announced, cfg, self.priority, self.policy)

    def match(
        self, week: int, requests: list[ConstructionRequest], sources: list[SupplySource]
    ) -> list[Allocation]:
        cfg = self.model.cfg
        return reactive_match(week, requests, sources, cfg, self.priority, self.policy)

    def route(self, week: int, due, spare: dict[str, float]) -> list[RouteDecision]:
        return route_to_hubs(week, due, spare, self.model.cfg)
