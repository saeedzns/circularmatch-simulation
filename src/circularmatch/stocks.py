"""Simplified stock-flow accounting layer.

This is a stock-flow *accounting* model (decision D6), not a system dynamics
model: no feedback loops act on these stocks in the core experiment.

Supply-side mass identity, checked every week::

    released_cum = on_site + hub + in_transit + delivered + discarded

Demand-side identity (tonnes requested)::

    posted_cum = open_demand + in_transit + delivered + unmet

``in_transit`` and ``delivered`` appear in both identities because every
shipped tonne leaves a supply stock and reduces exactly one request's open
demand at the same moment, so no tonne is counted twice.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

TOL = 1e-6


class StockError(AssertionError):
    """Raised when a stock identity or non-negativity check fails."""


@dataclass
class StockSnapshot:
    week: int
    released_cum: float
    posted_cum: float
    on_site: float
    hub: float
    in_transit: float
    delivered: float
    discarded: float
    open_demand: float
    unmet: float


class StockLedger:
    def __init__(self) -> None:
        self.released_cum = 0.0
        self.posted_cum = 0.0
        self.on_site = 0.0
        self.hub = 0.0  # always 0 until hubs are added (Milestone 2)
        self.in_transit = 0.0
        self.delivered = 0.0
        self.discarded = 0.0
        self.open_demand = 0.0
        self.unmet = 0.0
        self.history: list[StockSnapshot] = []

    # ---- flows -----------------------------------------------------------------
    def release(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.released_cum += tonnes
        self.on_site += tonnes

    def post(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.posted_cum += tonnes
        self.open_demand += tonnes

    def ship_from_site(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.on_site -= tonnes
        self.open_demand -= tonnes
        self.in_transit += tonnes

    def arrive(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.in_transit -= tonnes
        self.delivered += tonnes

    def discard_from_site(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.on_site -= tonnes
        self.discarded += tonnes

    def close_unmet(self, tonnes: float) -> None:
        self._nonneg(tonnes)
        self.open_demand -= tonnes
        self.unmet += tonnes

    # ---- checks ----------------------------------------------------------------
    @staticmethod
    def _nonneg(tonnes: float) -> None:
        if tonnes < -TOL:
            raise StockError(f"negative flow {tonnes}")

    def check(self) -> None:
        stocks = {
            "on_site": self.on_site,
            "hub": self.hub,
            "in_transit": self.in_transit,
            "delivered": self.delivered,
            "discarded": self.discarded,
            "open_demand": self.open_demand,
            "unmet": self.unmet,
        }
        for name, value in stocks.items():
            if value < -TOL:
                raise StockError(f"negative stock {name}={value}")
        supply = self.on_site + self.hub + self.in_transit + self.delivered + self.discarded
        if abs(supply - self.released_cum) > TOL * max(1.0, self.released_cum):
            raise StockError(f"supply identity violated: {supply} != {self.released_cum}")
        demand = self.open_demand + self.in_transit + self.delivered + self.unmet
        if abs(demand - self.posted_cum) > TOL * max(1.0, self.posted_cum):
            raise StockError(f"demand identity violated: {demand} != {self.posted_cum}")

    def snapshot(self, week: int) -> StockSnapshot:
        self.check()
        snap = StockSnapshot(
            week,
            self.released_cum,
            self.posted_cum,
            self.on_site,
            self.hub,
            self.in_transit,
            self.delivered,
            self.discarded,
            self.open_demand,
            self.unmet,
        )
        self.history.append(snap)
        return snap

    def history_records(self) -> list[dict]:
        return [asdict(s) for s in self.history]
