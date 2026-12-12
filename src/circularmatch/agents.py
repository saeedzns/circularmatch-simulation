"""Mesa agents. All behaviour is explicit and rule-based; no agent learns."""

from __future__ import annotations

from typing import TYPE_CHECKING

import mesa

from .entities import ConstructionRequest, MaterialBatch
from .policies import Allocation, reactive_match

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


class MatchingCoordinator(mesa.Agent):
    """Applies the configured allocation rule to the information it is given."""

    def __init__(self, model: CircularMatchModel, policy: str, priority: str):
        super().__init__(model)
        if policy != "P0":
            raise NotImplementedError("Only P0 is implemented in Milestone 1")
        self.policy = policy
        self.priority = priority

    def match(
        self,
        week: int,
        open_requests: list[ConstructionRequest],
        released_batches: list[MaterialBatch],
    ) -> list[Allocation]:
        return reactive_match(week, open_requests, released_batches, self.model.cfg, self.priority)
