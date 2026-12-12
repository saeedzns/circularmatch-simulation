"""Data records for batches, requests, announcements, reservations, hub lots and shipments.

Time is measured in integer weeks; quantities in tonnes; distances in km;
costs in synthetic EUR. Boundary conventions (see docs/model_design.md):

* A batch released in week ``r`` with on-site sojourn ``s`` can be shipped in
  weeks ``r <= t < r + s``. At the expiry step of week ``r + s`` any remainder
  is discarded (``expiry_week`` is exclusive for shipping).
* A hub lot arriving at a hub in week ``a`` with hub sojourn ``h`` can be shipped
  in weeks ``a <= t < a + h`` and is discarded at the expiry step of ``a + h``.
* A request with window ``[earliest_week, deadline_week]`` (both inclusive)
  accepts deliveries arriving in that window. It is closed at the expiry step
  of week ``deadline_week + 1``; the open remainder is booked as unmet demand.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CATEGORIES: tuple[str, ...] = ("structural", "envelope", "interior")
SIZE_GROUPS: tuple[str, ...] = ("small", "large")


@dataclass
class MaterialBatch:
    """A batch of reusable material from one demolition site.

    ``announced_*`` and ``expected_week`` are the information published at
    ``announce_week``. ``actual_*`` and ``inspected_grade`` are realised values,
    revealed only at release. Policies never read realised values of an
    unreleased batch: reservation sees :class:`AnnouncedBatch` views only.
    """

    batch_id: str
    supplier_id: str
    category: str
    x: float
    y: float
    announce_week: int
    expected_week: int
    announced_quantity: float
    announced_grade: int
    actual_week: int
    actual_quantity: float
    inspected_grade: int
    onsite_sojourn: int
    handling_cost: float  # EUR per tonne, paid when material leaves the site
    project_week: int = 0  # start week of the generating demolition project (random-stream key)

    # Mutable simulation state
    remaining: float = field(default=0.0, init=False)  # physical tonnes on site
    reserved: float = field(default=0.0, init=False)  # outstanding reserved tonnes (a tag)
    released: bool = field(default=False, init=False)
    closed: bool = field(default=False, init=False)

    @property
    def expiry_week(self) -> int:
        """First week in which the batch can no longer be shipped from site."""
        return self.actual_week + self.onsite_sojourn


@dataclass(frozen=True)
class AnnouncedBatch:
    """Read-only information view of an announced, not yet released batch.

    Deliberately has no realised fields (actual week, quantity, inspected grade).
    """

    batch_id: str
    category: str
    x: float
    y: float
    expected_week: int
    announced_quantity: float
    announced_grade: int
    onsite_sojourn: int
    handling_cost: float
    reserved: float

    @classmethod
    def of(cls, b: MaterialBatch) -> AnnouncedBatch:
        return cls(
            b.batch_id,
            b.category,
            b.x,
            b.y,
            b.expected_week,
            b.announced_quantity,
            b.announced_grade,
            b.onsite_sojourn,
            b.handling_cost,
            b.reserved,
        )


@dataclass
class ConstructionRequest:
    """A contractor's request for reusable material."""

    request_id: str
    contractor_id: str
    size_group: str
    category: str
    x: float
    y: float
    post_week: int
    earliest_week: int
    deadline_week: int
    quantity: float
    min_grade: int
    max_unit_cost: float  # EUR per tonne delivered (all handling + transport + storage)
    project_week: int = 0  # start week of the generating construction project (stream key)

    # Mutable simulation state
    remaining: float = field(default=0.0, init=False)  # not yet shipped
    reserved: float = field(default=0.0, init=False)  # outstanding reserved tonnes
    posted: bool = field(default=False, init=False)
    closed: bool = field(default=False, init=False)
    unmet: float = field(default=0.0, init=False)

    @property
    def unreserved_need(self) -> float:
        return max(0.0, self.remaining - self.reserved)


@dataclass
class Reservation:
    """A commitment of announced (later: released) batch tonnes to one request."""

    reservation_id: int
    batch_id: str
    request_id: str
    tonnes: float  # outstanding reserved tonnes
    created_week: int
    original_tonnes: float
    status: str = "active"  # active | fulfilled | cancelled
    cancel_reason: str | None = None


@dataclass
class HubLot:
    """Material from one batch stored at one hub."""

    lot_id: str
    batch_id: str
    hub_id: str
    category: str
    grade: int  # inspected grade of the origin batch
    release_week: int  # origin batch release week (for FIFO supply ordering)
    arrival_week: int
    hub_sojourn: int
    sunk_unit_cost: float  # EUR/t so far: origin handling + leg-1 transport + hub inbound
    remaining: float
    closed: bool = False

    @property
    def expiry_week(self) -> int:
        return self.arrival_week + self.hub_sojourn


@dataclass(frozen=True)
class Shipment:
    """One movement of material.

    ``leg`` is ``direct`` (site -> request), ``to_hub`` (site -> hub) or
    ``from_hub`` (hub -> request). ``request_id`` is ``None`` for ``to_hub``.
    ``handling_cost`` contains all handling charged for this movement
    (origin handling for legs leaving a site, hub inbound for ``to_hub``,
    hub outbound for ``from_hub``).
    """

    shipment_id: int
    leg: str
    batch_id: str
    request_id: str | None
    hub_id: str | None
    reservation_id: int | None
    tonnes: float
    distance_km: float
    ship_week: int
    arrival_week: int
    tonne_km: float
    vehicle_trips: int
    vehicle_km: float
    transport_cost: float
    handling_cost: float
    explanation: dict
