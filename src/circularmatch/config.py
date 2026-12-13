"""Model configuration. Every default is a SYNTHETIC modelling choice, not an industry fact."""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


def _tuples(value):
    """TOML arrays -> (nested) tuples, so configs stay hashable and compare equal."""
    return tuple(_tuples(v) for v in value) if isinstance(value, list) else value


@dataclass(frozen=True)
class ModelConfig:
    # --- Horizon (weeks); see docs/model_design.md, decision D1 -----------------
    warmup_weeks: int = 24  # owner decision (M3): 12 -> 24, hubs fill slowly
    eval_weeks: int = 52

    # --- Synthetic region and population ---------------------------------------
    region_km: float = 100.0
    n_demolition_firms: int = 4
    n_contractors: int = 12
    share_small_contractors: float = 0.5
    large_contractor_project_weight: float = 2.0  # relative chance of receiving a project

    # --- Project arrivals (Poisson per week) -----------------------------------
    demolition_projects_per_week: float = 0.6
    supply_demand_ratio: float = 1.0  # expected supply tonnes / expected demand tonnes

    # --- Timing structure (D12) ------------------------------------------------
    # demolition releases interior->structural; construction needs the reverse order
    temporal_ordering: bool = True
    phase_gap_weeks: int = 4
    demand_clustering: bool = True  # construction sites clustered, demolition dispersed
    n_demand_clusters: int = 3
    cluster_sd_km: float = 8.0

    # --- Supply -------------------------------------------------------------------
    mean_batch_tonnes: dict = field(
        default_factory=lambda: {"structural": 60.0, "envelope": 25.0, "interior": 15.0}
    )
    batch_tonnes_sigma: float = 0.5  # lognormal shape of announced quantity
    grade_probs: tuple = (0.3, 0.4, 0.3)  # announced grades 1, 2, 3 (3 = best)
    onsite_sojourn_weeks: int = 4
    handling_cost_range: tuple = (3.0, 8.0)  # EUR/t
    announce_lead_weeks: int = 6

    # --- Uncertainty (forecast vs realised) -----------------------------------
    quantity_error_sigma: float = 0.2  # actual = announced * exp(N(0, sigma))
    mean_supply_delay_weeks: float = 1.0  # actual week = expected + Poisson(mean)
    grade_misclassification_prob: float = 0.15  # inspected grade differs by +/-1

    # --- Demand -------------------------------------------------------------------
    size_quantity_multiplier: dict = field(default_factory=lambda: {"small": 0.6, "large": 1.4})
    min_grade_probs: tuple = (0.4, 0.4, 0.2)
    post_lead_range: tuple = (2, 8)  # weeks between posting and earliest acceptance
    window_length_range: tuple = (2, 6)  # deadline - earliest, weeks
    max_unit_cost_range: tuple = (8.0, 20.0)  # EUR/t delivered tolerance
    # Demand shock (stress scenarios only): construction project rate multiplied by
    # ``demand_shock_multiplier`` in weeks [start, end) of ``demand_shock_weeks``.
    demand_shock_weeks: tuple = ()
    demand_shock_multiplier: float = 1.0

    # --- Transport (D9) -----------------------------------------------------------
    d_max_km: float = 50.0
    transport_cost_per_tkm: float = 0.15
    km_per_week: float = 1000.0  # transport time = floor(distance / km_per_week)
    payload_tonnes: float = 25.0
    empty_return_factor: float = 1.0  # vehicle-km = trips * distance * (1 + factor)

    # --- Regional hubs (P2/P3); D10 --------------------------------------------
    hub_locations: tuple = ((35.0, 50.0), (65.0, 50.0))  # synthetic positions, km
    hub_capacity_tonnes: float = 300.0  # per hub; on hand + inbound in transit
    hub_sojourn_weeks: int = 12
    hub_inbound_handling_per_t: float = 1.0  # EUR/t
    hub_outbound_handling_per_t: float = 1.0  # EUR/t
    hub_storage_cost_per_t_week: float = 0.5  # EUR per tonne-week, charged at end of week
    hub_rule: str = "relaxed"  # "relaxed" (D10 baseline) or "strict" (Yu et al. 2024 rule)

    # --- Reservation horizon (P1/P3 sensitivity) --------------------------------
    # None = unrestricted. Otherwise a reservation made in week t is allowed only if the
    # earliest ship week the coordinator believes feasible is <= t + horizon, i.e. reserved
    # material is expected to leave the site within ``horizon`` weeks of being locked.
    reservation_horizon_weeks: int | None = None

    # --- Illustrative emissions: HYPOTHETICAL factors, not measured values -------
    hypothetical_kg_co2e_per_tkm: float = 0.1
    hypothetical_kg_co2e_per_vkm: float = 0.9

    @property
    def drain_weeks(self) -> int:
        """Weeks after the evaluation window so every cohort request can close.

        A cohort request posted in the last evaluation week has deadline at most
        post + max lead + max window and closes the week after. Batches released
        in the window leave the system within on-site plus hub sojourn.
        """
        request_tail = self.post_lead_range[1] + self.window_length_range[1] + 1
        supply_tail = self.onsite_sojourn_weeks + self.hub_sojourn_weeks
        return max(request_tail, supply_tail) + 1

    def __post_init__(self) -> None:
        if self.hub_rule not in ("relaxed", "strict"):
            raise ValueError(f"hub_rule must be 'relaxed' or 'strict', not {self.hub_rule!r}")
        if self.hub_capacity_tonnes < 0 or self.d_max_km < 0:
            raise ValueError("capacities and distances must be non-negative")
        if self.reservation_horizon_weeks is not None and self.reservation_horizon_weeks < 0:
            raise ValueError("reservation_horizon_weeks must be None or >= 0")
        if self.demand_shock_weeks and len(self.demand_shock_weeks) != 2:
            raise ValueError("demand_shock_weeks must be () or (start, end)")
        if self.hub_sojourn_weeks <= self.onsite_sojourn_weeks:
            # literature_to_design.md row 2: hubs exist to extend availability (S1, p6)
            raise ValueError("hub_sojourn_weeks must exceed onsite_sojourn_weeks")

    @property
    def expected_supply_t_per_project(self) -> float:
        """Expected actual tonnes per demolition project (one batch per category)."""
        return float(sum(self.mean_batch_tonnes.values()))

    @property
    def expected_demand_t_per_project(self) -> float:
        """Expected requested tonnes per construction project: the size multiplier is averaged
        over the probability that a project goes to a small or a large contractor."""
        n_small = int(round(self.share_small_contractors * self.n_contractors))
        w_small = n_small * 1.0
        w_large = (self.n_contractors - n_small) * self.large_contractor_project_weight
        m = self.size_quantity_multiplier
        mult = (w_small * m["small"] + w_large * m["large"]) / (w_small + w_large)
        return float(sum(self.mean_batch_tonnes.values()) * mult)

    @property
    def hub_ids(self) -> tuple[str, ...]:
        return tuple(f"H{i}" for i in range(len(self.hub_locations)))

    @property
    def total_weeks(self) -> int:
        return self.warmup_weeks + self.eval_weeks + self.drain_weeks

    @property
    def eval_start(self) -> int:
        return self.warmup_weeks

    @property
    def eval_end(self) -> int:
        """Exclusive end of the evaluation posting window."""
        return self.warmup_weeks + self.eval_weeks

    def to_dict(self) -> dict:
        return asdict(self)

    def config_hash(self) -> str:
        """SHA-256 of the canonical JSON of all parameters (manifests, result provenance)."""
        blob = json.dumps(self.to_dict(), sort_keys=True, default=str).encode()
        return hashlib.sha256(blob).hexdigest()

    @classmethod
    def from_dict(cls, data: dict) -> ModelConfig:
        known = {f.name for f in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"Unknown config keys: {sorted(unknown)}")
        return cls(**{k: _tuples(v) for k, v in data.items()})

    @classmethod
    def from_toml(cls, path: str | Path) -> ModelConfig:
        with open(path, "rb") as fh:
            return cls.from_dict(tomllib.load(fh))
