"""CircularMatch Mesa model: weekly discrete-time simulation.

Weekly event order (docs/model_design.md):
 1 announce (information only; unused by P0)  2 post requests  3 release & inspect
 4 expire (batches past on-site sojourn; requests past deadline)
 5 reserve (P1/P3, Milestone 2)  6 match  7 route to hub (P2/P3, Milestone 2)
 8 ship & deliver  9 record stocks and check identities
"""

from __future__ import annotations

import math
from collections import defaultdict

import mesa

from .agents import ConstructionContractor, DemolitionCompany, MatchingCoordinator
from .entities import Shipment
from .environment import Scenario
from .stocks import StockLedger

TOL = 1e-9


class CircularMatchModel(mesa.Model):
    def __init__(self, scenario: Scenario, policy: str = "P0", priority: str = "fifo"):
        # The model RNG is seeded for completeness but never used: all randomness
        # lives in the pre-generated scenario.
        super().__init__(rng=scenario.seed)
        self.scenario = scenario.fresh_copy()
        self.cfg = self.scenario.config
        self.policy = policy
        self.priority = priority
        self.week = 0
        self.ledger = StockLedger()
        self.shipments: list[Shipment] = []
        self.events: list[dict] = []
        self._pending_arrivals: dict[int, list[Shipment]] = defaultdict(list)

        self.batches = {b.batch_id: b for b in self.scenario.batches}
        self.requests = {r.request_id: r for r in self.scenario.requests}
        by_supplier = defaultdict(list)
        for b in self.scenario.batches:
            by_supplier[b.supplier_id].append(b)
        by_contractor = defaultdict(list)
        for r in self.scenario.requests:
            by_contractor[r.contractor_id].append(r)
        self.demolition_agents = [
            DemolitionCompany(self, f.firm_id, by_supplier[f.firm_id])
            for f in self.scenario.demolition_firms
        ]
        self.contractor_agents = [
            ConstructionContractor(self, f.firm_id, f.size_group, by_contractor[f.firm_id])
            for f in self.scenario.contractors
        ]
        self.coordinator = MatchingCoordinator(self, policy, priority)
        self.on_site: dict[str, object] = {}  # released, not closed batches
        self.open_requests: dict[str, object] = {}

    # ------------------------------------------------------------------------
    def _log(self, kind: str, tonnes: float, **kw) -> None:
        self.events.append({"week": self.week, "event": kind, "tonnes": tonnes, **kw})

    def step(self) -> None:
        t = self.week
        # 2 post
        for agent in self.contractor_agents:
            for r in agent.post(t):
                self.open_requests[r.request_id] = r
                self.ledger.post(r.quantity)
                self._log("post", r.quantity, request_id=r.request_id)
        # 3 release
        for agent in self.demolition_agents:
            for b in agent.release(t):
                self.on_site[b.batch_id] = b
                self.ledger.release(b.actual_quantity)
                self._log("release", b.actual_quantity, batch_id=b.batch_id)
        # 4 expire
        for bid in sorted(self.on_site):
            b = self.on_site[bid]
            if t >= b.expiry_week:
                if b.remaining > TOL:
                    self.ledger.discard_from_site(b.remaining)
                    self._log("discard", b.remaining, batch_id=bid)
                b.remaining = 0.0
                b.closed = True
                del self.on_site[bid]
        for rid in sorted(self.open_requests):
            r = self.open_requests[rid]
            if t > r.deadline_week:
                if r.remaining > TOL:
                    r.unmet = r.remaining
                    self.ledger.close_unmet(r.remaining)
                    self._log("unmet", r.remaining, request_id=rid)
                r.remaining = 0.0
                r.closed = True
                del self.open_requests[rid]
        # 6 match (only released, unexpired material is visible)
        available = [self.on_site[k] for k in sorted(self.on_site)]
        requests = [self.open_requests[k] for k in sorted(self.open_requests)]
        allocations = self.coordinator.match(t, requests, available)
        # 8 ship & deliver
        for a in allocations:
            self._ship(a)
        for s in self._pending_arrivals.pop(t, []):
            self.ledger.arrive(s.tonnes)
            self._log("arrive", s.tonnes, shipment_id=s.shipment_id)
        for rid in [k for k, r in self.open_requests.items() if r.remaining <= TOL]:
            r = self.open_requests.pop(rid)
            r.remaining = 0.0
            r.closed = True
        for bid in [k for k, b in self.on_site.items() if b.remaining <= TOL]:
            b = self.on_site.pop(bid)
            b.remaining = 0.0
            b.closed = True
        # 9 report
        self.ledger.snapshot(t)
        self.week += 1

    def _ship(self, a) -> None:
        b = self.batches[a.batch_id]
        r = self.requests[a.request_id]
        if a.tonnes > b.remaining + 1e-6 or a.tonnes > r.remaining + 1e-6:
            raise AssertionError(f"over-allocation {a}")
        b.remaining = max(0.0, b.remaining - a.tonnes)
        r.remaining = max(0.0, r.remaining - a.tonnes)
        trips = math.ceil(a.tonnes / self.cfg.payload_tonnes - 1e-9)
        s = Shipment(
            shipment_id=len(self.shipments),
            batch_id=b.batch_id,
            request_id=r.request_id,
            tonnes=a.tonnes,
            distance_km=a.distance_km,
            ship_week=self.week,
            arrival_week=a.arrival_week,
            tonne_km=a.tonnes * a.distance_km,
            vehicle_trips=trips,
            vehicle_km=trips * a.distance_km * (1.0 + self.cfg.empty_return_factor),
            transport_cost=self.cfg.transport_cost_per_tkm * a.tonnes * a.distance_km,
            handling_cost=b.handling_cost * a.tonnes,
            explanation=a.explanation,
        )
        self.shipments.append(s)
        self.ledger.ship_from_site(a.tonnes)
        self._log(
            "ship",
            a.tonnes,
            shipment_id=s.shipment_id,
            batch_id=b.batch_id,
            request_id=r.request_id,
        )
        self._pending_arrivals[a.arrival_week].append(s)

    def run(self, weeks: int | None = None) -> CircularMatchModel:
        for _ in range(self.cfg.total_weeks if weeks is None else weeks):
            self.step()
        return self
