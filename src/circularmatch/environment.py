"""Synthetic scenario generator.

ALL randomness of a simulation run is drawn here, before any policy runs.
Policies are deterministic given a scenario, so every policy evaluated on the
same seed faces an identical environment (common random numbers by construction).

Independent child streams (``numpy.random.SeedSequence.spawn``) are used for
locations, supply, demand, forecast errors and quality, so changing one process
does not shift the random numbers consumed by another.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, dataclass

import numpy as np

from .config import ModelConfig
from .entities import CATEGORIES, SIZE_GROUPS, ConstructionRequest, MaterialBatch

# Demolition releases interior first, structural last; construction needs the reverse
# (adapted from the opposite shearing-layer order in Yu et al. 2024, p4).
DEMOLITION_PHASE = {"interior": 0, "envelope": 1, "structural": 2}
CONSTRUCTION_PHASE = {"structural": 0, "envelope": 1, "interior": 2}


@dataclass
class Firm:
    firm_id: str
    kind: str  # "demolition" or "contractor"
    size_group: str | None = None


@dataclass
class Scenario:
    """A fully pre-generated synthetic environment."""

    seed: int | None
    config: ModelConfig
    demolition_firms: list[Firm]
    contractors: list[Firm]
    batches: list[MaterialBatch]
    requests: list[ConstructionRequest]

    def fresh_copy(self) -> Scenario:
        """Deep copy with reset mutable state, so several policies can run on it."""
        return copy.deepcopy(self)

    def fingerprint(self) -> str:
        """SHA-256 of all exogenous inputs; equal fingerprints = identical environments."""
        payload = {
            "batches": [_exogenous(asdict(b)) for b in self.batches],
            "requests": [_exogenous(asdict(r)) for r in self.requests],
            "firms": [asdict(f) for f in self.demolition_firms + self.contractors],
        }
        blob = json.dumps(payload, sort_keys=True, default=str).encode()
        return hashlib.sha256(blob).hexdigest()


_STATE_FIELDS = {"remaining", "reserved", "released", "closed", "posted", "unmet"}


def _exogenous(d: dict) -> dict:
    return {k: v for k, v in d.items() if k not in _STATE_FIELDS}


def _location(rng: np.random.Generator, cfg: ModelConfig, centres: np.ndarray | None):
    if centres is None:
        x, y = rng.uniform(0.0, cfg.region_km, size=2)
    else:
        c = centres[rng.integers(len(centres))]
        x, y = rng.normal(c, cfg.cluster_sd_km)
    return float(np.clip(x, 0, cfg.region_km)), float(np.clip(y, 0, cfg.region_km))


def _phase_offsets(rng: np.random.Generator, cfg: ModelConfig, phases: dict) -> dict:
    if cfg.temporal_ordering:
        return {c: phases[c] * cfg.phase_gap_weeks for c in CATEGORIES}
    # Less structured comparison environment: offsets independent of category.
    hi = 2 * cfg.phase_gap_weeks
    return {c: int(rng.integers(0, hi + 1)) for c in CATEGORIES}


def generate_scenario(cfg: ModelConfig, seed: int) -> Scenario:
    """Generate a synthetic scenario. Same (cfg, seed) -> identical scenario."""
    ss = np.random.SeedSequence(seed)
    rng_loc, rng_sup, rng_dem, rng_fc, rng_q = (np.random.default_rng(s) for s in ss.spawn(5))
    horizon = cfg.total_weeks

    # Firms ---------------------------------------------------------------------
    demolition_firms = [Firm(f"D{i:02d}", "demolition") for i in range(cfg.n_demolition_firms)]
    n_small = int(round(cfg.share_small_contractors * cfg.n_contractors))
    contractors = [
        Firm(f"C{i:02d}", "contractor", "small" if i < n_small else "large")
        for i in range(cfg.n_contractors)
    ]
    large_w = cfg.large_contractor_project_weight
    weights = np.array([1.0 if c.size_group == "small" else large_w for c in contractors])
    weights = weights / weights.sum()

    centres = (
        rng_loc.uniform(0.2 * cfg.region_km, 0.8 * cfg.region_km, size=(cfg.n_demand_clusters, 2))
        if cfg.demand_clustering
        else None
    )

    # Supply: demolition projects -> one batch per category -------------------
    batches: list[MaterialBatch] = []
    n_demo = rng_sup.poisson(cfg.demolition_projects_per_week * horizon)
    starts = np.sort(rng_sup.integers(0, horizon, size=n_demo))
    for p, start in enumerate(starts):
        firm = demolition_firms[int(rng_sup.integers(len(demolition_firms)))]
        x, y = _location(rng_loc, cfg, None)
        offsets = _phase_offsets(rng_sup, cfg, DEMOLITION_PHASE)
        for cat in CATEGORIES:
            expected = int(start + offsets[cat])
            mean = cfg.mean_batch_tonnes[cat]
            mu = np.log(mean) - 0.5 * cfg.batch_tonnes_sigma**2
            announced_q = float(rng_sup.lognormal(mu, cfg.batch_tonnes_sigma))
            announced_grade = int(rng_sup.choice([1, 2, 3], p=cfg.grade_probs))
            handling = float(rng_sup.uniform(*cfg.handling_cost_range))
            # forecast errors and delays (own stream)
            q_err = float(
                rng_fc.lognormal(-0.5 * cfg.quantity_error_sigma**2, cfg.quantity_error_sigma)
            )
            delay = int(rng_fc.poisson(cfg.mean_supply_delay_weeks))
            # quality inspection (own stream)
            inspected = announced_grade
            if rng_q.random() < cfg.grade_misclassification_prob:
                inspected = int(np.clip(announced_grade + rng_q.choice([-1, 1]), 1, 3))
            batches.append(
                MaterialBatch(
                    batch_id=f"B{p:04d}{cat[0].upper()}",
                    supplier_id=firm.firm_id,
                    category=cat,
                    x=x,
                    y=y,
                    announce_week=max(0, expected - cfg.announce_lead_weeks),
                    expected_week=expected,
                    announced_quantity=round(announced_q, 3),
                    announced_grade=announced_grade,
                    actual_week=expected + delay,
                    actual_quantity=round(announced_q * q_err, 3),
                    inspected_grade=inspected,
                    onsite_sojourn=cfg.onsite_sojourn_weeks,
                    handling_cost=round(handling, 3),
                )
            )

    # Demand: construction projects -> one request per category ----------------
    requests: list[ConstructionRequest] = []
    rate = cfg.demolition_projects_per_week / cfg.supply_demand_ratio
    n_con = rng_dem.poisson(rate * horizon)
    starts = np.sort(rng_dem.integers(0, horizon, size=n_con))
    for p, start in enumerate(starts):
        contractor = contractors[int(rng_dem.choice(len(contractors), p=weights))]
        x, y = _location(rng_loc, cfg, centres)
        offsets = _phase_offsets(rng_dem, cfg, CONSTRUCTION_PHASE)
        mult = cfg.size_quantity_multiplier[contractor.size_group]
        for cat in CATEGORIES:
            need = int(start + offsets[cat])
            lead = int(rng_dem.integers(cfg.post_lead_range[0], cfg.post_lead_range[1] + 1))
            window = int(
                rng_dem.integers(cfg.window_length_range[0], cfg.window_length_range[1] + 1)
            )
            mean = cfg.mean_batch_tonnes[cat] * mult
            mu = np.log(mean) - 0.5 * cfg.batch_tonnes_sigma**2
            qty = float(rng_dem.lognormal(mu, cfg.batch_tonnes_sigma))
            requests.append(
                ConstructionRequest(
                    request_id=f"R{p:04d}{cat[0].upper()}",
                    contractor_id=contractor.firm_id,
                    size_group=contractor.size_group,
                    category=cat,
                    x=x,
                    y=y,
                    post_week=max(0, need - lead),
                    earliest_week=need,
                    deadline_week=need + window,
                    quantity=round(qty, 3),
                    min_grade=int(rng_dem.choice([1, 2, 3], p=cfg.min_grade_probs)),
                    max_unit_cost=round(float(rng_dem.uniform(*cfg.max_unit_cost_range)), 3),
                )
            )

    assert all(r.size_group in SIZE_GROUPS for r in requests)
    return Scenario(seed, cfg, demolition_firms, contractors, batches, requests)
