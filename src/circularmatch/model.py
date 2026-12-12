"""CircularMatch Mesa model: weekly discrete-time simulation of policies P0-P3.

Weekly event order (docs/model_design.md §2):
 1 announce (information view only)   2 post requests
 3 release & inspect; reconcile reservations against realised batches
 4 expire (on-site batches, hub lots, requests past deadline)
 5 reserve (P1/P3)   6 fulfil reservations, then reactive matching
 7 route unmatched material to hubs (P2/P3)   8 arrivals
 9 storage cost, stock snapshot and identity checks
"""

from __future__ import annotations

import math
from collections import defaultdict

import mesa

from .agents import ConstructionContractor, DemolitionCompany, MatchingCoordinator, StorageHub
from .entities import AnnouncedBatch, HubLot, Reservation, Shipment
from .environment import Scenario
from .policies import SupplySource, assess, dist, transport_weeks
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
        self.reservations: dict[int, Reservation] = {}
        self.storage_cost_by_week: dict[int, float] = {}
        self._pending_arrivals: dict[int, list[Shipment]] = defaultdict(list)
        self._pending_hub_arrivals: dict[int, list[Shipment]] = defaultdict(list)

        self.batches = {b.batch_id: b for b in self.scenario.batches}
        self.requests = {r.request_id: r for r in self.scenario.requests}
        by_supplier, by_contractor = defaultdict(list), defaultdict(list)
        for b in self.scenario.batches:
            by_supplier[b.supplier_id].append(b)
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
        self.lockin_records: list[dict] = []  # diagnostics, see _detect_lockin
        self.hubs: dict[str, StorageHub] = {}
        if self.coordinator.uses_hubs:
            for hid, (hx, hy) in zip(self.cfg.hub_ids, self.cfg.hub_locations, strict=True):
                self.hubs[hid] = StorageHub(self, hid, hx, hy, self.cfg.hub_capacity_tonnes)
        self.on_site: dict[str, object] = {}  # released, not closed batches
        self.open_requests: dict[str, object] = {}

    # ------------------------------------------------------------------ utilities
    def _log(self, kind: str, tonnes: float, **kw) -> None:
        self.events.append({"week": self.week, "event": kind, "tonnes": tonnes, **kw})

    def _active_reservations(self, *, batch_id=None, request_id=None) -> list[Reservation]:
        out = [
            r
            for r in self.reservations.values()
            if r.status == "active"
            and (batch_id is None or r.batch_id == batch_id)
            and (request_id is None or r.request_id == request_id)
        ]
        return sorted(out, key=lambda r: (r.created_week, r.reservation_id))

    def _cancel(self, res: Reservation, tonnes: float, reason: str) -> None:
        tonnes = min(tonnes, res.tonnes)
        if tonnes <= TOL:
            return
        res.tonnes -= tonnes
        self.batches[res.batch_id].reserved -= tonnes
        self.requests[res.request_id].reserved -= tonnes
        self._log(
            "cancel",
            tonnes,
            reservation_id=res.reservation_id,
            batch_id=res.batch_id,
            request_id=res.request_id,
            reason=reason,
        )
        if res.tonnes <= TOL:
            res.tonnes = 0.0
            res.status = "cancelled"
            res.cancel_reason = reason

    def announced_view(self) -> list[AnnouncedBatch]:
        """Information available at the current week: announced, unreleased batches."""
        t = self.week
        return [
            AnnouncedBatch.of(b)
            for b in sorted(self.batches.values(), key=lambda b: b.batch_id)
            if b.announce_week <= t and not b.released
        ]

    def _feasible_ship_weeks(self, batch, request) -> list[int]:
        """Actual ship weeks from now until on-site expiry that land inside the window."""
        tau = transport_weeks(dist(batch.x, batch.y, request.x, request.y), self.cfg)
        return [
            s
            for s in range(self.week, batch.expiry_week)
            if request.earliest_week <= s + tau <= request.deadline_week
        ]

    # ------------------------------------------------------------------ steps
    def step(self) -> None:
        t = self.week
        self._post(t)
        self._release(t)
        self._expire(t)
        if self.coordinator.uses_reservation:
            self._reserve(t)
        self._fulfil_reservations(t)
        self._reactive_match(t)
        if self.coordinator.uses_reservation:
            self._detect_lockin(t)
        if self.coordinator.uses_hubs:
            self._route(t)
        self._arrivals(t)
        self._report(t)
        self.week += 1

    def _post(self, t: int) -> None:
        for agent in self.contractor_agents:
            for r in agent.post(t):
                self.open_requests[r.request_id] = r
                self.ledger.post(r.quantity)
                self._log("post", r.quantity, request_id=r.request_id)

    def _release(self, t: int) -> None:
        for agent in self.demolition_agents:
            for b in agent.release(t):
                self.on_site[b.batch_id] = b
                self.ledger.release(b.actual_quantity)
                self._log("release", b.actual_quantity, batch_id=b.batch_id)
                self._reconcile(b)

    def _reconcile(self, b) -> None:
        """Check reservations against the realised batch; cancel what cannot hold."""
        for res in self._active_reservations(batch_id=b.batch_id):
            req = self.requests[res.request_id]
            if req.closed:
                self._cancel(res, res.tonnes, "request_closed")
            elif b.inspected_grade < req.min_grade:
                self._cancel(res, res.tonnes, "quality")
            elif not self._feasible_ship_weeks(b, req):
                self._cancel(res, res.tonnes, "timing")
        excess = b.reserved - b.actual_quantity
        for res in reversed(self._active_reservations(batch_id=b.batch_id)):
            if excess <= TOL:
                break
            cut = min(excess, res.tonnes)
            self._cancel(res, cut, "quantity")
            excess -= cut

    def _expire(self, t: int) -> None:
        for bid in sorted(self.on_site):
            b = self.on_site[bid]
            if t >= b.expiry_week:
                for res in self._active_reservations(batch_id=bid):
                    self._cancel(res, res.tonnes, "onsite_expiry")
                if b.remaining > TOL:
                    self.ledger.discard(b.remaining, from_hub=False)
                    self._log("discard", b.remaining, batch_id=bid, location="site")
                b.remaining = 0.0
                b.closed = True
                del self.on_site[bid]
        for hub in self.hubs.values():
            for lot_id in sorted(hub.lots):
                lot = hub.lots[lot_id]
                if t >= lot.expiry_week:
                    if lot.remaining > TOL:
                        self.ledger.discard(lot.remaining, from_hub=True)
                        self._log(
                            "discard",
                            lot.remaining,
                            batch_id=lot.batch_id,
                            location=hub.hub_id,
                            lot_id=lot_id,
                        )
                    lot.remaining = 0.0
                    lot.closed = True
                    del hub.lots[lot_id]
        for rid in sorted(self.open_requests):
            r = self.open_requests[rid]
            if t > r.deadline_week:
                for res in self._active_reservations(request_id=rid):
                    self._cancel(res, res.tonnes, "deadline")
                if r.remaining > TOL:
                    r.unmet = r.remaining
                    self.ledger.close_unmet(r.remaining)
                    self._log("unmet", r.remaining, request_id=rid)
                r.remaining = 0.0
                r.closed = True
                del self.open_requests[rid]

    def _open_request_list(self):
        return [self.open_requests[k] for k in sorted(self.open_requests)]

    def _reserve(self, t: int) -> None:
        for d in self.coordinator.reserve(t, self._open_request_list(), self.announced_view()):
            rid = len(self.reservations)
            self.reservations[rid] = Reservation(
                rid, d.batch_id, d.request_id, d.tonnes, t, d.tonnes
            )
            self.batches[d.batch_id].reserved += d.tonnes
            self.requests[d.request_id].reserved += d.tonnes
            self._log(
                "reserve",
                d.tonnes,
                reservation_id=rid,
                batch_id=d.batch_id,
                request_id=d.request_id,
                explanation=d.explanation,
            )

    def _fulfil_reservations(self, t: int) -> None:
        for res in self._active_reservations():
            b = self.batches[res.batch_id]
            if not b.released or b.closed:
                continue
            req = self.requests[res.request_id]
            d = dist(b.x, b.y, req.x, req.y)
            arrival = t + transport_weeks(d, self.cfg)
            if arrival < req.earliest_week:
                continue  # wait on site until the window opens
            if arrival > req.deadline_week:
                self._cancel(res, res.tonnes, "timing")
                continue
            take = min(res.tonnes, b.remaining, req.remaining)
            res.tonnes -= take
            b.reserved -= take
            req.reserved -= take
            if res.tonnes <= TOL:
                res.tonnes = 0.0
                res.status = "fulfilled"
            explanation = {
                "policy": self.policy,
                "decision": "fulfil_reservation",
                "reservation_id": res.reservation_id,
                "reserved_in_week": res.created_week,
                "criteria": {
                    "channel": "direct",
                    "distance_km": round(d, 3),
                    "arrival_week": arrival,
                    "supplied_grade": b.inspected_grade,
                    "required_grade": req.min_grade,
                    "window": [req.earliest_week, req.deadline_week],
                },
                "tonnes": round(take, 6),
            }
            self._ship_to_request(
                "direct",
                b.batch_id,
                None,
                req.request_id,
                take,
                d,
                arrival,
                b.handling_cost * take,
                explanation,
                res.reservation_id,
            )

    def _sources(self, t: int) -> list[SupplySource]:
        out = []
        for bid in sorted(self.on_site):
            b = self.on_site[bid]
            avail = b.remaining - b.reserved
            if avail > TOL and t < b.expiry_week:
                out.append(
                    SupplySource(
                        bid,
                        "site",
                        bid,
                        None,
                        b.category,
                        b.inspected_grade,
                        b.x,
                        b.y,
                        avail,
                        b.actual_week,
                        b.handling_cost,
                    )
                )
        for hub in self.hubs.values():
            for lot_id in sorted(hub.lots):
                lot = hub.lots[lot_id]
                if lot.remaining > TOL and t < lot.expiry_week:
                    base = (
                        lot.sunk_unit_cost
                        + self.cfg.hub_storage_cost_per_t_week * (t - lot.arrival_week)
                        + self.cfg.hub_outbound_handling_per_t
                    )
                    out.append(
                        SupplySource(
                            lot_id,
                            "hub",
                            lot.batch_id,
                            hub.hub_id,
                            lot.category,
                            lot.grade,
                            hub.x,
                            hub.y,
                            lot.remaining,
                            lot.release_week,
                            base,
                        )
                    )
        return out

    def _reactive_match(self, t: int) -> None:
        allocations = self.coordinator.match(t, self._open_request_list(), self._sources(t))
        for a in allocations:
            if a.kind == "site":
                handling = self.batches[a.batch_id].handling_cost * a.tonnes
                self._ship_to_request(
                    "direct",
                    a.batch_id,
                    None,
                    a.request_id,
                    a.tonnes,
                    a.distance_km,
                    a.arrival_week,
                    handling,
                    a.explanation,
                )
            else:
                lot = self.hubs[a.hub_id].lots[a.source_id]
                handling = self.cfg.hub_outbound_handling_per_t * a.tonnes
                self._ship_to_request(
                    "from_hub",
                    lot.batch_id,
                    lot,
                    a.request_id,
                    a.tonnes,
                    a.distance_km,
                    a.arrival_week,
                    handling,
                    a.explanation,
                )

    def _detect_lockin(self, t: int) -> None:
        """Diagnostic only (no effect on decisions): after matching, for every open request
        with unmet unreserved need, look at released material reserved for *other* requests.
        If that material would pass every criterion (category, grade, distance, window, cost)
        for this request this week, the reservation is the **binding obstacle** (lock-in).
        Otherwise the reasons that independently block it are recorded."""
        for req in self._open_request_list():
            need = req.unreserved_need
            if need <= TOL:
                continue
            for bid in sorted(self.on_site):
                b = self.on_site[bid]
                if b.category != req.category or b.reserved <= TOL or t >= b.expiry_week:
                    continue
                own = sum(
                    r.tonnes
                    for r in self._active_reservations(batch_id=bid)
                    if r.request_id == req.request_id
                )
                others = min(b.reserved - own, b.remaining)
                if others <= TOL:
                    continue
                src = SupplySource(
                    bid,
                    "site",
                    bid,
                    None,
                    b.category,
                    b.inspected_grade,
                    b.x,
                    b.y,
                    others,
                    b.actual_week,
                    b.handling_cost,
                )
                reasons = assess(src, req, t, self.cfg)[0]
                self.lockin_records.append(
                    {
                        "week": t,
                        "request_id": req.request_id,
                        "batch_id": bid,
                        "binding": not reasons,
                        "blocked_t": min(need, others),
                        "reasons": tuple(reasons),
                    }
                )

    def _route(self, t: int) -> None:
        due = []
        for bid in sorted(self.on_site):
            b = self.on_site[bid]
            if t == b.expiry_week - 1:
                # last ship week: reservations not fulfilled by now cannot be fulfilled
                for res in self._active_reservations(batch_id=bid):
                    self._cancel(res, res.tonnes, "onsite_expiry")
                if b.remaining > TOL:
                    due.append((bid, b.x, b.y, b.remaining, b.actual_week))
        if not due:
            return
        spare = {hid: h.spare for hid, h in self.hubs.items()}
        for d in self.coordinator.route(t, due, spare):
            b = self.batches[d.batch_id]
            hub = self.hubs[d.hub_id]
            arrival = t + transport_weeks(d.distance_km, self.cfg)
            handling = (b.handling_cost + self.cfg.hub_inbound_handling_per_t) * d.tonnes
            b.remaining -= d.tonnes
            hub.inbound += d.tonnes
            self.ledger.ship_to_hub(d.tonnes)
            s = self._record(
                "to_hub",
                b.batch_id,
                None,
                d.hub_id,
                None,
                d.tonnes,
                d.distance_km,
                arrival,
                handling,
                d.explanation,
            )
            self._pending_hub_arrivals[arrival].append(s)

    def _ship_to_request(
        self,
        leg,
        batch_id,
        lot,
        request_id,
        tonnes,
        d,
        arrival,
        handling,
        explanation,
        reservation_id=None,
    ) -> None:
        req = self.requests[request_id]
        if tonnes > req.remaining + 1e-6:
            raise AssertionError(f"over-allocation to {request_id}")
        if lot is None:
            b = self.batches[batch_id]
            if tonnes > b.remaining + 1e-6:
                raise AssertionError(f"over-allocation from {batch_id}")
            b.remaining = max(0.0, b.remaining - tonnes)
            hub_id = None
        else:
            if tonnes > lot.remaining + 1e-6:
                raise AssertionError(f"over-allocation from {lot.lot_id}")
            lot.remaining = max(0.0, lot.remaining - tonnes)
            hub_id = lot.hub_id
        req.remaining = max(0.0, req.remaining - tonnes)
        self.ledger.ship_to_request(tonnes, from_hub=lot is not None)
        s = self._record(
            leg,
            batch_id,
            request_id,
            hub_id,
            reservation_id,
            tonnes,
            d,
            arrival,
            handling,
            explanation,
        )
        self._pending_arrivals[arrival].append(s)

    def _record(
        self,
        leg,
        batch_id,
        request_id,
        hub_id,
        reservation_id,
        tonnes,
        d,
        arrival,
        handling,
        explanation,
    ) -> Shipment:
        trips = math.ceil(tonnes / self.cfg.payload_tonnes - 1e-9)
        s = Shipment(
            shipment_id=len(self.shipments),
            leg=leg,
            batch_id=batch_id,
            request_id=request_id,
            hub_id=hub_id,
            reservation_id=reservation_id,
            tonnes=tonnes,
            distance_km=d,
            ship_week=self.week,
            arrival_week=arrival,
            tonne_km=tonnes * d,
            vehicle_trips=trips,
            vehicle_km=trips * d * (1.0 + self.cfg.empty_return_factor),
            transport_cost=self.cfg.transport_cost_per_tkm * tonnes * d,
            handling_cost=handling,
            explanation=explanation,
        )
        self.shipments.append(s)
        self._log(
            "ship",
            tonnes,
            shipment_id=s.shipment_id,
            leg=leg,
            batch_id=batch_id,
            request_id=request_id,
            hub_id=hub_id,
        )
        return s

    def _arrivals(self, t: int) -> None:
        for s in self._pending_arrivals.pop(t, []):
            self.ledger.arrive(s.tonnes)
            self._log("arrive", s.tonnes, shipment_id=s.shipment_id)
        for s in self._pending_hub_arrivals.pop(t, []):
            hub = self.hubs[s.hub_id]
            b = self.batches[s.batch_id]
            hub.inbound -= s.tonnes
            lot_id = f"{s.hub_id}:{s.batch_id}:{s.shipment_id}"
            hub.lots[lot_id] = HubLot(
                lot_id=lot_id,
                batch_id=b.batch_id,
                hub_id=s.hub_id,
                category=b.category,
                grade=b.inspected_grade,
                release_week=b.actual_week,
                arrival_week=t,
                hub_sojourn=self.cfg.hub_sojourn_weeks,
                sunk_unit_cost=(s.handling_cost + s.transport_cost) / s.tonnes,
                remaining=s.tonnes,
            )
            self.ledger.arrive_at_hub(s.tonnes)
            self._log(
                "arrive_hub", s.tonnes, shipment_id=s.shipment_id, hub_id=s.hub_id, lot_id=lot_id
            )
        for rid in [k for k, r in self.open_requests.items() if r.remaining <= TOL]:
            r = self.open_requests.pop(rid)
            r.remaining = 0.0
            r.closed = True
        for bid in [k for k, b in self.on_site.items() if b.remaining <= TOL]:
            b = self.on_site.pop(bid)
            b.remaining = 0.0
            b.closed = True
        for hub in self.hubs.values():
            for lot_id in [k for k, lot in hub.lots.items() if lot.remaining <= TOL]:
                hub.lots.pop(lot_id).closed = True

    def _report(self, t: int) -> None:
        on_hand = sum(h.inventory for h in self.hubs.values())
        storage = self.cfg.hub_storage_cost_per_t_week * on_hand
        self.storage_cost_by_week[t] = storage
        reserved_announced = sum(b.reserved for b in self.batches.values() if not b.released)
        reserved_on_site = sum(b.reserved for b in self.on_site.values())
        self.ledger.snapshot(t, reserved_announced, reserved_on_site, storage)

    def run(self, weeks: int | None = None) -> CircularMatchModel:
        for _ in range(self.cfg.total_weeks if weeks is None else weeks):
            self.step()
        return self
