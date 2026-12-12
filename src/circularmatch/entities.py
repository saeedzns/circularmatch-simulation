"""Data records for material batches, construction requests and shipments.

Time is measured in integer weeks; quantities in tonnes; distances in km;
costs in synthetic EUR. Boundary conventions (see docs/model_design.md):

* A batch released in week ``r`` with on-site sojourn ``s`` can be allocated in
  weeks ``r <= t < r + s``. At the expiry step of week ``r + s`` any remainder
  is discarded (``expiry_week`` is exclusive for allocation).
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

    ``announced_*`` fields are the information published before release
    (used only by reservation policies, Milestone 2). ``actual_*`` and
    ``inspected_grade`` are realised values, revealed at release.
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
    handling_cost: float  # EUR per tonne, paid when the material is shipped

    # Mutable simulation state
    remaining: float = field(default=0.0, init=False)
    released: bool = field(default=False, init=False)
    closed: bool = field(default=False, init=False)

    @property
    def expiry_week(self) -> int:
        """First week in which the batch can no longer be allocated."""
        return self.actual_week + self.onsite_sojourn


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
    max_unit_cost: float  # EUR per tonne delivered (handling + transport)

    # Mutable simulation state
    remaining: float = field(default=0.0, init=False)
    posted: bool = field(default=False, init=False)
    closed: bool = field(default=False, init=False)
    unmet: float = field(default=0.0, init=False)


@dataclass(frozen=True)
class Shipment:
    """One allocation of material from a batch to a request."""

    shipment_id: int
    batch_id: str
    request_id: str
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
