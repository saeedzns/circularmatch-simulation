"""Synthetic scenario generator.

ALL randomness of a simulation run is drawn here, before any policy runs.
Policies are deterministic given a scenario, so every policy evaluated on the
same seed faces an identical environment (common random numbers by construction).

Random streams are **keyed**, not sequential (Milestone 3 revision):

* ``SeedSequence(seed, spawn_key=(stream, week[, k]))`` gives one stream per
  event type, week and project index. The draws for week ``w`` do not depend on
  the horizon length, so extending the horizon (e.g. a longer drain because hub
  sojourn grew) keeps every earlier project identical (*prefix preservation*).
* Each project draws a fixed-length vector of uniforms, whatever the config.
  Parameters act through inverse CDFs on those uniforms (Poisson counts,
  lognormal quantities, delays, grade errors), so a sensitivity change re-uses
  the same underlying random numbers and changes outcomes monotonically where
  the transform is monotone (common random numbers across scenarios).
* Hub, transport, cost-tolerance-free policy parameters are never read here, so
  changing them leaves the exogenous events unchanged (asserted in tests).
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import asdict, dataclass

import numpy as np
from scipy.special import ndtri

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

    def prefix_fingerprint(self, before_week: int) -> str:
        """Fingerprint of projects starting before ``before_week`` (prefix preservation)."""
        sub = copy.copy(self)
        sub.batches = [b for b in self.batches if b.project_week < before_week]
        sub.requests = [r for r in self.requests if r.project_week < before_week]
        return sub.fingerprint()


_STATE_FIELDS = {"remaining", "reserved", "released", "closed", "posted", "unmet"}


def _exogenous(d: dict) -> dict:
    return {k: v for k, v in d.items() if k not in _STATE_FIELDS}


# Config fields the generator never reads (and that do not change the horizon): changing them
# must leave the exogenous events identical. Asserted in tests/test_scenario_randomness.py.
_EXOGENOUS_POLICY_FREE = frozenset(
    {
        "d_max_km",
        "transport_cost_per_tkm",
        "km_per_week",
        "payload_tonnes",
        "empty_return_factor",
        "hub_locations",
        "hub_capacity_tonnes",
        "hub_inbound_handling_per_t",
        "hub_outbound_handling_per_t",
        "hub_storage_cost_per_t_week",
        "hub_rule",
        "reservation_horizon_weeks",
        "hypothetical_kg_co2e_per_tkm",
        "hypothetical_kg_co2e_per_vkm",
    }
)

# Stream identifiers (never reorder: they key the random numbers).
_S_CENTRES, _S_DEMO_COUNT, _S_DEMO_PROJECT, _S_CON_COUNT, _S_CON_PROJECT = 1, 2, 3, 4, 5
_DEMO_U = 6 + 7 * len(CATEGORIES)  # uniforms per demolition project
_CON_U = 7 + 5 * len(CATEGORIES)  # uniforms per construction project


def _uniforms(seed: int, *key: int, n: int) -> np.ndarray:
    ss = np.random.SeedSequence(seed, spawn_key=tuple(int(k) for k in key))
    return np.random.default_rng(ss).random(n)


def _poisson_count(u: float, mean: float) -> int:
    """Inverse-CDF Poisson draw: monotone in ``mean`` for a fixed uniform ``u``."""
    if mean <= 0:
        return 0
    k, p = 0, math.exp(-mean)
    cdf = p
    while u >= cdf and k < 10_000:  # smallest k with CDF(k) > u
        k += 1
        p *= mean / k
        cdf += p
    return k


def _discrete(u: float, probs) -> int:
    """Index i with P = probs[i], by inverse CDF (monotone in u)."""
    return int(min(np.searchsorted(np.cumsum(probs), u, side="right"), len(probs) - 1))


def _int_range(u: float, lo: int, hi: int) -> int:
    return int(lo + min(int(u * (hi - lo + 1)), hi - lo))


def _lognormal(u: float, mean: float, sigma: float) -> float:
    """Lognormal with the given mean; sigma = 0 gives exactly ``mean``."""
    return float(mean * np.exp(sigma * ndtri(u) - 0.5 * sigma**2))


def _offsets(cfg: ModelConfig, phases: dict, u: np.ndarray) -> dict:
    if cfg.temporal_ordering:
        return {c: phases[c] * cfg.phase_gap_weeks for c in CATEGORIES}
    # Less structured comparison environment: offsets independent of category.
    return {c: _int_range(u[i], 0, 2 * cfg.phase_gap_weeks) for i, c in enumerate(CATEGORIES)}


def _construction_rate(cfg: ModelConfig, week: int) -> float:
    # supply_demand_ratio is defined on expected TONNES (not project counts): expected supply
    # tonnes per week / expected demand tonnes per week = supply_demand_ratio.
    rate = (
        cfg.demolition_projects_per_week
        * cfg.expected_supply_t_per_project
        / (cfg.expected_demand_t_per_project * cfg.supply_demand_ratio)
    )
    if cfg.demand_shock_weeks:
        a, b = cfg.demand_shock_weeks
        if a <= week < b:
            rate *= cfg.demand_shock_multiplier
    return rate


def generate_scenario(cfg: ModelConfig, seed: int) -> Scenario:
    """Generate a synthetic scenario. Same (cfg, seed) -> identical scenario."""
    horizon = cfg.total_weeks
    demolition_firms = [Firm(f"D{i:02d}", "demolition") for i in range(cfg.n_demolition_firms)]
    n_small = int(round(cfg.share_small_contractors * cfg.n_contractors))
    contractors = [
        Firm(f"C{i:02d}", "contractor", "small" if i < n_small else "large")
        for i in range(cfg.n_contractors)
    ]
    large_w = cfg.large_contractor_project_weight
    weights = np.array([1.0 if c.size_group == "small" else large_w for c in contractors])
    weights = weights / weights.sum()
    uc = _uniforms(seed, _S_CENTRES, n=2 * cfg.n_demand_clusters)
    lo, hi = 0.2 * cfg.region_km, 0.8 * cfg.region_km
    centres = (lo + (hi - lo) * uc).reshape(cfg.n_demand_clusters, 2)

    batches: list[MaterialBatch] = []
    requests: list[ConstructionRequest] = []
    for w in range(horizon):
        # Supply: demolition projects starting in week w -> one batch per category
        n_demo = _poisson_count(
            _uniforms(seed, _S_DEMO_COUNT, w, n=1)[0], cfg.demolition_projects_per_week
        )
        for k in range(n_demo):
            u = _uniforms(seed, _S_DEMO_PROJECT, w, k, n=_DEMO_U)
            firm = demolition_firms[
                min(int(u[0] * len(demolition_firms)), len(demolition_firms) - 1)
            ]
            x, y = float(u[1] * cfg.region_km), float(u[2] * cfg.region_km)
            offsets = _offsets(cfg, DEMOLITION_PHASE, u[3:6])
            for i, cat in enumerate(CATEGORIES):
                v = u[6 + 7 * i : 13 + 7 * i]
                expected = w + offsets[cat]
                announced_q = _lognormal(v[0], cfg.mean_batch_tonnes[cat], cfg.batch_tonnes_sigma)
                announced_grade = 1 + _discrete(v[1], cfg.grade_probs)
                lo_h, hi_h = cfg.handling_cost_range
                handling = lo_h + (hi_h - lo_h) * v[2]
                q_err = _lognormal(v[3], 1.0, cfg.quantity_error_sigma)
                delay = _poisson_count(v[4], cfg.mean_supply_delay_weeks)
                inspected = announced_grade
                if v[5] < cfg.grade_misclassification_prob:
                    step = -1 if v[6] < 0.5 else 1
                    inspected = int(np.clip(announced_grade + step, 1, 3))
                batches.append(
                    MaterialBatch(
                        batch_id=f"B{w:04d}-{k}{cat[0].upper()}",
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
                        handling_cost=round(float(handling), 3),
                        project_week=w,
                    )
                )

        # Demand: construction projects starting in week w -> one request per category
        n_con = _poisson_count(_uniforms(seed, _S_CON_COUNT, w, n=1)[0], _construction_rate(cfg, w))
        for k in range(n_con):
            u = _uniforms(seed, _S_CON_PROJECT, w, k, n=_CON_U)
            contractor = contractors[_discrete(u[0], weights)]
            if cfg.demand_clustering:
                c = centres[min(int(u[1] * cfg.n_demand_clusters), cfg.n_demand_clusters - 1)]
                x = c[0] + cfg.cluster_sd_km * ndtri(u[2])
                y = c[1] + cfg.cluster_sd_km * ndtri(u[3])
            else:
                x, y = u[2] * cfg.region_km, u[3] * cfg.region_km
            x = float(np.clip(x, 0, cfg.region_km))
            y = float(np.clip(y, 0, cfg.region_km))
            offsets = _offsets(cfg, CONSTRUCTION_PHASE, u[4:7])
            mult = cfg.size_quantity_multiplier[contractor.size_group]
            for i, cat in enumerate(CATEGORIES):
                v = u[7 + 5 * i : 12 + 5 * i]
                need = w + offsets[cat]
                lead = _int_range(v[0], *cfg.post_lead_range)
                window = _int_range(v[1], *cfg.window_length_range)
                qty = _lognormal(v[2], cfg.mean_batch_tonnes[cat] * mult, cfg.batch_tonnes_sigma)
                lo_c, hi_c = cfg.max_unit_cost_range
                requests.append(
                    ConstructionRequest(
                        request_id=f"R{w:04d}-{k}{cat[0].upper()}",
                        contractor_id=contractor.firm_id,
                        size_group=contractor.size_group,
                        category=cat,
                        x=x,
                        y=y,
                        post_week=max(0, need - lead),
                        earliest_week=need,
                        deadline_week=need + window,
                        quantity=round(qty, 3),
                        min_grade=1 + _discrete(v[3], cfg.min_grade_probs),
                        max_unit_cost=round(float(lo_c + (hi_c - lo_c) * v[4]), 3),
                        project_week=w,
                    )
                )

    assert all(r.size_group in SIZE_GROUPS for r in requests)
    return Scenario(seed, cfg, demolition_firms, contractors, batches, requests)
