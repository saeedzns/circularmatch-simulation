"""Milestone 4: responsible decision support. Explanations and uncertainty-aware summaries.

Two kinds of material, kept apart:

* **Frozen-benchmark summaries** (``policy_effect_summary``, ``tradeoff_table``,
  ``group_summary_frozen``) read only the immutable final results via
  :mod:`circularmatch.presentation`. They add wording and caveats, not new estimates.
* **Exploratory explanations** (``run_audited``, ``explain_request``, ...) re-run the
  frozen model on *new* synthetic environments, never on the protected final evaluation
  seeds. :class:`AuditedModel` only *observes*: it records why sources were infeasible
  before each matching step and then calls the unchanged matching code, so decisions and
  metrics are identical to :class:`CircularMatchModel` (tested).

Nothing here optimises, re-ranks or recommends a policy. Fairness is described, not
achieved. This is not a compliance assessment under any Responsible-AI regulation.
"""

from __future__ import annotations

import dataclasses
from collections import Counter, defaultdict

import pandas as pd

from . import presentation as P
from .config import ModelConfig
from .environment import generate_scenario
from .metrics import cohort_requests, compute_metrics
from .model import CircularMatchModel
from .policies import POLICIES, assess

TOL = 1e-6
INTERACTIVE_SEED_START = 900_001  # default range for exploratory runs (never 10001-10200)

REASON_TEXT = {
    # reactive matching (actual, released material)
    "category": "different material category",
    "quality": "grade below the request's minimum",
    "distance": "farther than the maximum transport distance",
    "too_early": "would arrive before the request's window opens",
    "too_late": "would arrive after the request's deadline",
    "cost": "delivered unit cost above the request's cost cap",
    "strict_hub_rule": "hub is not the request's nearest hub (strict rule)",
    "exhausted_earlier_this_week": "already allocated to a higher-priority request this week",
    # reservation assessment (announced information)
    "announced_quality": "announced grade below the request's minimum",
    "expected_timing": "expected release cannot reach the site inside the window",
    "beyond_reservation_horizon": "earliest feasible ship week is beyond the reservation horizon",
}
CANCEL_TEXT = {
    "timing": "the released batch could no longer reach the site inside the request window",
    "quality": "the inspected grade turned out below the request's minimum",
    "quantity": "the actual batch was smaller than announced (latest reservations cut first)",
    "deadline": "the request's deadline passed before the reserved material was shipped",
    "onsite_expiry": "the batch's on-site storage period ended before shipment",
    "request_closed": "the request was already closed when the batch was released",
}
LOCKIN_CAVEAT = (
    "Binding lock-in events are OBSERVATIONS: material reserved for another request would "
    "otherwise have passed every criterion for this request in that week. Their frequency "
    "does not measure how much of the overall reservation penalty they cause. That would "
    "need a counterfactual experiment (for example, the same environments with lock-in "
    "removed), which has not been run. Blocking at the announcement stage is not detected."
)
FAIRNESS_CAVEAT = (
    "Small contractors place smaller requests by design, so contractor size and request "
    "quantity are confounded. Group differences are descriptive. In the frozen evaluation "
    "the policy effects on the small-minus-large disparity are inconclusive (all 95% CIs "
    "include 0 and extend beyond ±1 pp). No policy is shown to be fair or unfair."
)
NO_RECOMMENDATION = (
    "No policy is recommended as universally best. The policies trade fulfilment against "
    "logistics cost, transport work and discarded material, and the balance depends on "
    "priorities and on conditions that this synthetic model only approximates."
)


# ---------------------------------------------------------------- seed guard
def check_interactive_seed(seed: int) -> int:
    """Exploratory runs must not use the protected final evaluation seeds."""
    if int(seed) in P.PROTECTED_SEEDS:
        raise ValueError(
            f"seed {seed} is a protected final evaluation seed (10001-10200); use the frozen "
            "results for those environments, or another seed "
            f"(default from {INTERACTIVE_SEED_START})"
        )
    return int(seed)


# ---------------------------------------------------------------- audited model
class AuditedModel(CircularMatchModel):
    """Records pre-matching feasibility for every open request; decisions are unchanged."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.audit_records: list[dict] = []

    def _reactive_match(self, t: int) -> None:
        sources = self._sources(t)
        for req in self._open_request_list():
            if req.unreserved_need <= TOL:
                continue
            reasons: Counter = Counter()
            n_same, n_feasible, feasible_t = 0, 0, 0.0
            for s in sources:
                if s.category != req.category:
                    continue
                n_same += 1
                r = assess(s, req, t, self.cfg)[0]
                if r:
                    reasons.update(r)
                else:
                    n_feasible += 1
                    feasible_t += s.available
            self.audit_records.append(
                {
                    "week": t,
                    "request_id": req.request_id,
                    "unreserved_need_t": req.unreserved_need,
                    "same_category_sources": n_same,
                    "feasible_sources_before_matching": n_feasible,
                    "feasible_t_before_matching": feasible_t,
                    "rejections": dict(sorted(reasons.items())),
                }
            )
        super()._reactive_match(t)


def run_audited(
    cfg: ModelConfig | None = None, seed: int = INTERACTIVE_SEED_START, policy: str = "P1"
) -> AuditedModel:
    check_interactive_seed(seed)
    cfg = cfg or ModelConfig()
    return AuditedModel(generate_scenario(cfg, seed), policy=policy).run()


# ---------------------------------------------------------------- per-request explanations
def explain_request(model: AuditedModel, request_id: str) -> dict:
    """Structured explanation of one request's outcome (all quantities in tonnes, weeks)."""
    r = model.requests[request_id]
    ships = [s for s in model.shipments if s.request_id == request_id]
    delivered = sum(s.tonnes for s in ships if s.arrival_week < model.week)
    res = [x for x in model.reservations.values() if x.request_id == request_id]
    cancels = [e for e in model.events if e["event"] == "cancel" and e["request_id"] == request_id]
    audits = [a for a in model.audit_records if a["request_id"] == request_id]
    rejections: Counter = Counter()
    for a in audits:
        rejections.update(a["rejections"])
    lock = [x for x in model.lockin_records if x["request_id"] == request_id]
    return {
        "request": {
            "request_id": request_id,
            "size_group": r.size_group,
            "category": r.category,
            "quantity_t": r.quantity,
            "min_grade": r.min_grade,
            "max_unit_cost_eur_per_t": r.max_unit_cost,
            "posted_week": r.post_week,
            "window": [r.earliest_week, r.deadline_week],
        },
        "outcome": {
            "delivered_t": delivered,
            "unmet_t": r.unmet,
            "fulfilment_share": delivered / r.quantity if r.quantity > 0 else float("nan"),
        },
        "allocations": [
            {
                "ship_week": s.ship_week,
                "arrival_week": s.arrival_week,
                "channel": s.leg,
                "batch_id": s.batch_id,
                "hub_id": s.hub_id,
                "via_reservation": s.reservation_id is not None,
                "tonnes": s.tonnes,
                "distance_km": s.distance_km,
                "decision": s.explanation.get("decision"),
                "supplier_rank": s.explanation.get("supplier_rank"),
                "n_feasible_sources": s.explanation.get("n_feasible_sources"),
            }
            for s in ships
        ],
        "reservations": [
            {
                "reservation_id": x.reservation_id,
                "batch_id": x.batch_id,
                "created_week": x.created_week,
                "reserved_t": x.original_tonnes,
                "status": x.status,
            }
            for x in res
        ],
        "cancellations": [
            {
                "week": e["week"],
                "batch_id": e["batch_id"],
                "tonnes": e["tonnes"],
                "reason": e["reason"],
                "explanation": CANCEL_TEXT.get(e["reason"], e["reason"]),
            }
            for e in cancels
        ],
        "matching_rounds_with_unmet_need": len(audits),
        "rounds_with_no_feasible_source": sum(
            1 for a in audits if a["feasible_sources_before_matching"] == 0
        ),
        "rejection_counts": dict(rejections.most_common()),
        "lockin": {
            "binding_events": sum(1 for x in lock if x["binding"]),
            "binding_blocked_t": sum(x["blocked_t"] for x in lock if x["binding"]),
            "reserved_elsewhere_but_infeasible_events": sum(1 for x in lock if not x["binding"]),
        },
    }


def explanation_text(e: dict) -> list[str]:
    """Plain-language sentences derived only from the structured explanation."""
    q, o = e["request"], e["outcome"]
    lines = [
        f"Request {q['request_id']} ({q['size_group']} contractor) asked for "
        f"{q['quantity_t']:.1f} t of {q['category']} material, grade ≥ {q['min_grade']}, "
        f"to arrive in weeks {q['window'][0]}–{q['window'][1]}, at most "
        f"{q['max_unit_cost_eur_per_t']:.1f} EUR/t (synthetic).",
        f"It received {o['delivered_t']:.1f} t ({o['fulfilment_share']:.0%}); "
        f"{o['unmet_t']:.1f} t were not met.",
    ]
    timeline: list[tuple[int, int, str]] = []
    for a in e["allocations"]:
        how = "through a reservation" if a["via_reservation"] else "by reactive matching"
        src = f"hub {a['hub_id']}" if a["channel"] == "from_hub" else f"site batch {a['batch_id']}"
        rank = (
            f" (rank {a['supplier_rank']} of {a['n_feasible_sources']} feasible sources)"
            if a["supplier_rank"]
            else ""
        )
        timeline.append(
            (
                a["ship_week"],
                1,
                f"Week {a['ship_week']}: {a['tonnes']:.1f} t shipped from {src}, "
                f"{a['distance_km']:.1f} km, {how}{rank}.",
            )
        )
    for x in e["reservations"]:
        timeline.append(
            (
                x["created_week"],
                0,
                f"Week {x['created_week']}: {x['reserved_t']:.1f} t reserved from announced "
                f"batch {x['batch_id']} (final status: {x['status']}).",
            )
        )
    for c in e["cancellations"]:
        timeline.append(
            (
                c["week"],
                2,
                f"Week {c['week']}: {c['tonnes']:.1f} t reserved from {c['batch_id']} "
                f"cancelled: {c['explanation']}.",
            )
        )
    lines += [text for _, _, text in sorted(timeline)]
    n, none = e["matching_rounds_with_unmet_need"], e["rounds_with_no_feasible_source"]
    if n:
        top = list(e["rejection_counts"].items())[:3]
        why = "; ".join(f"{REASON_TEXT.get(k, k)} ({v}×)" for k, v in top) or "none recorded"
        lines.append(
            f"In {none} of {n} matching rounds with open need, no same-category source was "
            f"feasible. Most frequent rejection reasons (counted per source and round; one source "
            f"can fail several criteria): {why}."
        )
    lk = e["lockin"]
    if lk["binding_events"]:
        lines.append(
            f"In {lk['binding_events']} round(s), material reserved for another request would "
            f"otherwise have been feasible here (binding lock-in, observed; not a causal "
            f"estimate)."
        )
    return lines


def example_requests(model: AuditedModel, k: int = 1) -> dict[str, list[str]]:
    """Deterministic examples (lowest ids) of typical outcome types among cohort requests."""
    cohort = sorted(cohort_requests(model), key=lambda r: r.request_id)
    delivered: dict[str, float] = defaultdict(float)
    for s in model.shipments:
        delivered[s.request_id] += s.tonnes
    cancelled = {e["request_id"] for e in model.events if e["event"] == "cancel"}
    locked = {x["request_id"] for x in model.lockin_records if x["binding"]}
    via_hub = {s.request_id for s in model.shipments if s.leg == "from_hub"}
    kinds = {
        "fully met": [r for r in cohort if r.unmet <= TOL and delivered[r.request_id] > 0],
        "not met at all": [r for r in cohort if delivered[r.request_id] <= TOL],
        "served from a hub": [r for r in cohort if r.request_id in via_hub],
        "reservation cancelled": [r for r in cohort if r.request_id in cancelled],
        "binding lock-in observed": [r for r in cohort if r.request_id in locked],
    }
    return {name: [r.request_id for r in rs[:k]] for name, rs in kinds.items() if rs}


# ---------------------------------------------------------------- run-level diagnostics
def cancellation_table(model: CircularMatchModel) -> pd.DataFrame:
    cancels = [e for e in model.events if e["event"] == "cancel"]
    reserved = sum(x.original_tonnes for x in model.reservations.values())
    df = pd.DataFrame(cancels, columns=["reason", "tonnes"])
    g = (
        df.groupby("reason")
        .tonnes.agg(["count", "sum"])
        .rename(columns={"count": "cancellations", "sum": "cancelled_t"})
    )
    g["share_of_reserved_t"] = g.cancelled_t / reserved if reserved > 0 else float("nan")
    g["explanation"] = [CANCEL_TEXT.get(i, i) for i in g.index]
    return g.sort_values("cancelled_t", ascending=False)


def lockin_summary(model: CircularMatchModel) -> dict:
    recs = model.lockin_records
    binding = [x for x in recs if x["binding"]]
    other: Counter = Counter()
    for x in recs:
        if not x["binding"]:
            other.update(x["reasons"])
    return {
        "binding_events": len(binding),
        "requests_with_binding_lockin": len({x["request_id"] for x in binding}),
        "binding_blocked_t_weeks": sum(x["blocked_t"] for x in binding),
        "reserved_elsewhere_but_infeasible_events": len(recs) - len(binding),
        "infeasible_reasons": {REASON_TEXT.get(k, k): v for k, v in other.most_common()},
        "caveat": LOCKIN_CAVEAT,
    }


def group_comparison(model: CircularMatchModel) -> pd.DataFrame:
    g = compute_metrics(model)["groups"]
    keys = [
        "n_requests",
        "fulfilment_share_qty",
        "allocation_failure_rate",
        "mean_wait_weeks_per_tonne",
        "lockin_requests",
        "reservation_cancellation_share",
    ]
    return pd.DataFrame({grp: {k: g[grp].get(k) for k in keys} for grp in ("small", "large")})


# ---------------------------------------------------------------- frozen-benchmark summaries
def policy_effect_summary(scenario: str = "reference") -> pd.DataFrame:
    """Uncertainty-aware statements for the three contrasts (frozen results only)."""
    e = P.effects_table()
    e = e[e.scenario == scenario].set_index("contrast")
    rows = []
    for c in P.CONTRASTS:
        r = e.loc[c]
        share_neg = r.share_env_negative
        share_txt = (
            f"Negative in {share_neg:.0%}"
            if r.estimate < 0
            else f"Positive in {r.share_env_positive:.0%}"
        )
        rows.append(
            {
                "contrast": c,
                "estimate_pp": r.estimate,
                "ci_low_pp": r.ci_low,
                "ci_high_pp": r.ci_high,
                "ci_level_pct": r.ci_level_pct,
                "family": r.family,
                "interpretation": r.interpretation,
                "share_env_negative": share_neg,
                "statement": (
                    f"{c.capitalize()} effect: {r.estimate:+.2f} pp "
                    f"({r.ci_level_pct:.2f}% CI {r.ci_low:+.2f} to {r.ci_high:+.2f}); "
                    f"{r.interpretation}. {share_txt} of the {int(r.n_valid)} "
                    "synthetic environments; the CI describes the mean, not single environments."
                ),
            }
        )
    return pd.DataFrame(rows)


def tradeoff_table(scenario: str = "reference", reps: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per-policy outcomes and costs side by side, with differences to P0 (no ranking)."""
    d = P.load_replications() if reps is None else reps
    cols = {
        "fulfilment_share_qty": "Fulfilment share (quantity)",
        "discard_share": "Discarded share of released supply",
        "cohort_logistics_cost": "Cohort cost (EUR)",
        "sys_logistics_cost": "Fixed-window system cost (EUR)",
        "unattributed_hub_logistics_cost": "Unattributed hub cost (EUR)",
        "cohort_tonne_km": "Cohort tonne-km",
        "cohort_illustrative_co2e_kg_tkm_based": "Cohort CO2e, hypothetical (kg)",
    }
    m = d[d.scenario == scenario].groupby("policy")[list(cols)].mean().loc[list(P.POLICIES)]
    m = m.clip(lower=0) + 0.0
    t = m.T
    t.index = [cols[k] for k in t.index]
    for pol in P.POLICIES[1:]:
        t[f"{pol} − P0"] = t[pol] - t["P0"]
    return t


def group_summary_frozen(scenario: str = "reference") -> pd.DataFrame:
    f = P.fairness_reference(scenario)
    out = pd.DataFrame(
        {
            "small: fulfilment share": f.small_fulfilment_share_qty_mean,
            "large: fulfilment share": f.large_fulfilment_share_qty_mean,
            "signed disparity small − large (pp)": f.signed_disparity_fulfilment_share_qty_mean
            * 100,
            "absolute disparity (pp)": f.abs_disparity_fulfilment_share_qty_mean * 100,
            "small requests per env": f.small_n_requests_mean,
            "large requests per env": f.large_n_requests_mean,
            "envs with both groups": f.small_fulfilment_share_qty_n_defined,
            "lock-in requests per env": f.lockin_requests_mean,
        }
    )
    return out


# ---------------------------------------------------------------- interactive comparison
def compare_policies(
    overrides: dict | None = None,
    seeds: list[int] | range | None = None,
    priority: str = "fifo",
) -> pd.DataFrame:
    """EXPLORATORY: run P0-P3 on new synthetic environments (never protected seeds)."""
    seeds = list(seeds) if seeds is not None else list(range(INTERACTIVE_SEED_START, 900_011))
    for s in seeds:
        check_interactive_seed(s)
    cfg = dataclasses.replace(ModelConfig(), **(overrides or {}))
    rows = []
    for s in seeds:
        sc = generate_scenario(cfg, s)
        for pol in POLICIES:
            m = compute_metrics(CircularMatchModel(sc, policy=pol, priority=priority).run())
            rows.append(
                {
                    "seed": s,
                    "policy": pol,
                    "fulfilment_share_qty": m["fulfilment_share_qty"],
                    "full_fill_share": m["full_fill_share"],
                    "discard_share": m["discard_share"],
                    "cohort_logistics_cost": m["cohort_logistics_cost"],
                    "sys_logistics_cost": m["sys_logistics_cost"],
                    "unattributed_hub_logistics_cost": m["unattributed_hub_logistics_cost"],
                    "cohort_tonne_km": m["cohort_tonne_km"],
                    "lockin_requests": m["lockin_requests"],
                }
            )
    return pd.DataFrame(rows)


def paired_contrasts(df: pd.DataFrame, metric: str = "fulfilment_share_qty") -> pd.DataFrame:
    """Per-seed factorial contrasts for an exploratory run (no CI is claimed for few seeds)."""
    w = df.pivot(index="seed", columns="policy", values=metric)
    return pd.DataFrame(
        {
            "reservation": ((w.P1 - w.P0) + (w.P3 - w.P2)) / 2,
            "hub": ((w.P2 - w.P0) + (w.P3 - w.P1)) / 2,
            "interaction": w.P3 - w.P2 - w.P1 + w.P0,
        }
    )
