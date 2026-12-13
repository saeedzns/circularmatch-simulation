"""Outcome metrics. Denominators and cohort rules are documented in docs/model_design.md.

* Evaluation cohort = requests whose ``post_week`` lies in [eval_start, eval_end).
  Their deliveries count **whenever they happen, including the drain**.
  Supply cohort = batches whose ``actual_week`` lies in the same window.
* Costs, distances and emissions are reported from two perspectives:

  ``sys_*`` (system level, fixed operating window): every movement (direct, to hub,
  from hub) whose ``ship_week`` lies in the evaluation window, plus hub storage charged
  in evaluation weeks. Answers "what does running the system for these weeks cost?".
  It is NOT matched to the cohort's deliveries (it misses cohort deliveries made in
  the drain and includes warm-up-cohort deliveries made in the window).

  ``cohort_*`` (attributable to the evaluation cohort, any week incl. drain): the
  direct and hub-to-request legs delivering to cohort requests, plus, for tonnes that
  came through a hub, their pro-rata share of the inbound leg (transport, origin and
  inbound handling, tonne-km, vehicle-km) and the storage they accrued
  (rate x tonnes x weeks at the hub). Consistent with ``fulfilment_share_qty``.

  ``unattributed_hub_*``: hub costs over the whole run that no request received
  (inbound legs and storage of tonnes later discarded at a hub or still at a hub at
  the end). They are shared system costs, reported separately and never hidden.
  Identity (tested): attributed(all requests) + unattributed = ``horizon_*`` totals.
* A ratio with a zero denominator is reported as NaN (undefined), never 0.
* Group comparisons with an empty group report NaN disparities and n = 0.
"""

from __future__ import annotations

import math
from collections import defaultdict

from .entities import SIZE_GROUPS
from .model import CircularMatchModel

TOL = 1e-6
NAN = float("nan")


def _ratio(num: float, den: float) -> float:
    return num / den if den > 0 else NAN


def cohort_requests(model: CircularMatchModel):
    cfg = model.cfg
    return [r for r in model.requests.values() if cfg.eval_start <= r.post_week < cfg.eval_end]


def cohort_batches(model: CircularMatchModel):
    cfg = model.cfg
    return [b for b in model.batches.values() if cfg.eval_start <= b.actual_week < cfg.eval_end]


def _request_stats(requests, delivered_by_req, wait_by_req):
    n = len(requests)
    requested = sum(r.quantity for r in requests)
    delivered = sum(delivered_by_req[r.request_id] for r in requests)
    ratios = [min(1.0, delivered_by_req[r.request_id] / r.quantity) for r in requests]
    full = sum(1 for r in requests if delivered_by_req[r.request_id] >= r.quantity - TOL)
    failed = sum(1 for r in requests if delivered_by_req[r.request_id] <= TOL)
    wait_t = sum(wait_by_req[r.request_id] for r in requests)
    return {
        "n_requests": n,
        "requested_t": requested,
        "delivered_t": delivered,
        "fulfilment_share_qty": _ratio(delivered, requested),
        "fulfilment_share_request_mean": _ratio(sum(ratios), n),
        "full_fill_share": _ratio(full, n),
        "allocation_failure_rate": _ratio(failed, n),
        "mean_wait_weeks_per_tonne": _ratio(wait_t, delivered),
    }


COST_KEYS = (
    "transport_cost",
    "handling_cost",
    "storage_cost",
    "tonne_km",
    "vehicle_km",
    "loaded_km",
)


def attribute_costs(model: CircularMatchModel):
    """Per-request attributable costs over the whole run, and whole-run totals.

    Direct leg: the shipment's own costs. Hub-to-request leg: its own costs plus
    q / Q of the inbound (to-hub) shipment that created the lot (Q tonnes), plus
    storage rate x q x (ship week - lot arrival week), exactly the storage charged on
    those tonnes (storage is charged at the end of each week they are at the hub).
    """
    cfg = model.cfg
    attributed: dict[str, dict] = defaultdict(lambda: dict.fromkeys(COST_KEYS, 0.0))
    total = dict.fromkeys(COST_KEYS, 0.0)

    def own(s):
        return {
            "transport_cost": s.transport_cost,
            "handling_cost": s.handling_cost,
            "storage_cost": 0.0,
            "tonne_km": s.tonne_km,
            "vehicle_km": s.vehicle_km,
            "loaded_km": s.vehicle_trips * s.distance_km,
        }

    for s in model.shipments:
        for k, v in own(s).items():
            total[k] += v
        if s.request_id is None:
            continue
        acc = attributed[s.request_id]
        for k, v in own(s).items():
            acc[k] += v
        if s.leg == "from_hub":
            inbound = model.shipments[int(s.explanation["source_id"].split(":")[2])]
            share = s.tonnes / inbound.tonnes
            for k, v in own(inbound).items():
                acc[k] += share * v
            weeks = s.ship_week - inbound.arrival_week
            acc["storage_cost"] += cfg.hub_storage_cost_per_t_week * s.tonnes * weeks
    total["storage_cost"] = sum(model.storage_cost_by_week.values())
    for r in model.requests.values():
        attributed[r.request_id]  # every request present, zero if never served
    return attributed, total


def unattributed_hub_breakdown(model: CircularMatchModel) -> dict[str, dict]:
    """Split unattributed hub costs into tonnes later DISCARDED at a hub and tonnes still at a
    hub (or inbound) at the END of the run. Per inbound shipment of Q tonnes, d discarded and r
    remaining: shares d/Q and r/Q of the inbound leg, plus storage rate x d x hub sojourn
    (charged every week from arrival to discard) and rate x r x (weeks run - arrival week)."""
    cfg = model.cfg
    delivered: dict[int, float] = defaultdict(float)
    discarded: dict[int, float] = defaultdict(float)
    for s in model.shipments:
        if s.leg == "from_hub":
            delivered[int(s.explanation["source_id"].split(":")[2])] += s.tonnes
    for e in model.events:
        if e["event"] == "discard" and e.get("lot_id"):
            discarded[int(e["lot_id"].split(":")[2])] += e["tonnes"]
    out = {k: dict.fromkeys(COST_KEYS, 0.0) for k in ("discarded", "end_of_run")}
    for i, s in enumerate(model.shipments):
        if s.leg != "to_hub":
            continue
        d = discarded[i]
        r = max(0.0, s.tonnes - delivered[i] - d)
        own = {
            "transport_cost": s.transport_cost,
            "handling_cost": s.handling_cost,
            "storage_cost": 0.0,
            "tonne_km": s.tonne_km,
            "vehicle_km": s.vehicle_km,
            "loaded_km": s.vehicle_trips * s.distance_km,
        }
        for key, q in (("discarded", d), ("end_of_run", r)):
            for k, v in own.items():
                out[key][k] += q / s.tonnes * v
        rate = cfg.hub_storage_cost_per_t_week
        out["discarded"]["storage_cost"] += rate * d * cfg.hub_sojourn_weeks
        out["end_of_run"]["storage_cost"] += rate * r * max(0, model.week - s.arrival_week)
    return out


def compute_metrics(model: CircularMatchModel) -> dict:
    cfg = model.cfg
    reqs = cohort_requests(model)
    req_ids = {r.request_id for r in reqs}
    delivered_by_req: dict[str, float] = defaultdict(float)
    wait_by_req: dict[str, float] = defaultdict(float)  # tonne-weeks
    ships = [s for s in model.shipments if s.request_id in req_ids]
    arrived = [s for s in ships if s.arrival_week < model.week]
    for s in arrived:
        r = model.requests[s.request_id]
        delivered_by_req[s.request_id] += s.tonnes
        wait_by_req[s.request_id] += s.tonnes * (s.arrival_week - r.earliest_week)
    on_time_t = sum(
        s.tonnes
        for s in arrived
        if model.requests[s.request_id].earliest_week
        <= s.arrival_week
        <= model.requests[s.request_id].deadline_week
    )

    overall = _request_stats(reqs, delivered_by_req, wait_by_req)
    eval_ships = [s for s in model.shipments if cfg.eval_start <= s.ship_week < cfg.eval_end]
    attributed, horizon_tot = attribute_costs(model)
    eval_weeks = range(cfg.eval_start, cfg.eval_end)
    out = {
        **overall,
        "unmet_t": sum(r.unmet for r in reqs),
        "open_at_end_t": sum(r.remaining for r in reqs if not r.closed),
        "on_time_share_of_delivered": _ratio(on_time_t, sum(s.tonnes for s in arrived)),
        "delivered_direct_t": sum(s.tonnes for s in arrived if s.leg == "direct"),
        "delivered_from_hub_t": sum(s.tonnes for s in arrived if s.leg == "from_hub"),
        "delivered_via_reservation_t": sum(
            s.tonnes for s in arrived if s.reservation_id is not None
        ),
        "sys_loaded_km": sum(s.vehicle_trips * s.distance_km for s in eval_ships),
        "sys_vehicle_km": sum(s.vehicle_km for s in eval_ships),
        "sys_tonne_km": sum(s.tonne_km for s in eval_ships),
        "sys_tonne_km_hub_legs": sum(s.tonne_km for s in eval_ships if s.leg != "direct"),
        "sys_transport_cost": sum(s.transport_cost for s in eval_ships),
        "sys_handling_cost": sum(s.handling_cost for s in eval_ships),
        "sys_storage_cost": sum(model.storage_cost_by_week.get(w, 0.0) for w in eval_weeks),
    }
    out["sys_logistics_cost"] = (
        out["sys_transport_cost"] + out["sys_handling_cost"] + out["sys_storage_cost"]
    )
    cohort = {k: sum(attributed[r.request_id][k] for r in reqs) for k in COST_KEYS}
    for k in COST_KEYS:
        out[f"cohort_{k}"] = cohort[k]
        out[f"horizon_{k}"] = horizon_tot[k]
        out[f"unattributed_hub_{k}"] = horizon_tot[k] - sum(v[k] for v in attributed.values())
    split = unattributed_hub_breakdown(model)
    for part in ("discarded", "end_of_run"):
        for k in COST_KEYS:
            out[f"unattributed_hub_{part}_{k}"] = split[part][k]
        out[f"unattributed_hub_{part}_logistics_cost"] = sum(
            split[part][k] for k in ("transport_cost", "handling_cost", "storage_cost")
        )
    for prefix in ("sys", "cohort", "horizon", "unattributed_hub"):
        tkm = out[f"{prefix}_tonne_km"]
        vkm = out[f"{prefix}_vehicle_km"]
        out[f"{prefix}_illustrative_co2e_kg_tkm_based"] = tkm * cfg.hypothetical_kg_co2e_per_tkm
        out[f"{prefix}_illustrative_co2e_kg_vkm_based"] = vkm * cfg.hypothetical_kg_co2e_per_vkm
    for prefix in ("cohort", "horizon", "unattributed_hub"):
        out[f"{prefix}_logistics_cost"] = sum(
            out[f"{prefix}_{k}"] for k in ("transport_cost", "handling_cost", "storage_cost")
        )
    out["cohort_logistics_cost_per_delivered_t"] = _ratio(
        out["cohort_logistics_cost"], overall["delivered_t"]
    )

    # Hubs: mean utilisation over evaluation weeks (NaN without hubs / zero capacity)
    total_cap = len(model.hubs) * cfg.hub_capacity_tonnes
    hist = [h for h in model.ledger.history if h.week in eval_weeks]
    out["hub_mean_inventory_t"] = (
        sum(h.hub for h in hist) / len(hist) if (model.hubs and hist) else NAN
    )
    out["hub_mean_utilisation"] = (
        out["hub_mean_inventory_t"] / total_cap
        if model.hubs and 0 < total_cap < float("inf")
        else NAN
    )
    out["routed_to_hub_t"] = sum(s.tonnes for s in eval_ships if s.leg == "to_hub")

    # Reservations created in the evaluation window
    res = [r for r in model.reservations.values() if r.created_week in eval_weeks]
    res_ids = {r.reservation_id for r in res}
    reserved_t = sum(r.original_tonnes for r in res)
    cancels = [e for e in model.events if e["event"] == "cancel" and e["reservation_id"] in res_ids]
    out["n_reservations"] = len(res)
    out["reserved_t"] = reserved_t
    out["reservation_cancelled_t"] = sum(e["tonnes"] for e in cancels)
    out["reservation_cancellation_share"] = _ratio(out["reservation_cancelled_t"], reserved_t)
    by_reason: dict[str, float] = defaultdict(float)
    for e in cancels:
        by_reason[e["reason"]] += e["tonnes"]
    out["reservation_cancelled_t_by_reason"] = dict(sorted(by_reason.items()))

    batches = cohort_batches(model)
    bids = {b.batch_id for b in batches}
    released = sum(b.actual_quantity for b in batches)
    reused = sum(s.tonnes for s in model.shipments if s.batch_id in bids and s.leg != "to_hub")
    discarded = sum(
        e["tonnes"] for e in model.events if e["event"] == "discard" and e["batch_id"] in bids
    )
    out.update(
        n_batches=len(batches),
        released_t=released,
        reused_from_cohort_supply_t=reused,
        discarded_t=discarded,
        discard_share=_ratio(discarded, released),
    )

    groups = {}
    for g in SIZE_GROUPS:
        groups[g] = _request_stats(
            [r for r in reqs if r.size_group == g], delivered_by_req, wait_by_req
        )
    out["groups"] = groups
    for key in (
        "fulfilment_share_qty",
        "fulfilment_share_request_mean",
        "allocation_failure_rate",
        "mean_wait_weeks_per_tonne",
    ):
        a, b = groups["small"][key], groups["large"][key]
        both = not (math.isnan(a) or math.isnan(b))
        out[f"signed_disparity_{key}"] = a - b if both else NAN  # small minus large
        out[f"abs_disparity_{key}"] = abs(a - b) if both else NAN

    # Reservation lock-in diagnostics (cohort requests); see model._detect_lockin
    cohort_ids = {r.request_id for r in reqs}
    recs = [x for x in model.lockin_records if x["request_id"] in cohort_ids]
    binding = [x for x in recs if x["binding"]]
    locked = {x["request_id"] for x in binding}
    out["lockin_binding_events"] = len(binding)
    out["lockin_blocked_t_weeks"] = sum(x["blocked_t"] for x in binding)
    out["lockin_requests"] = len(locked)
    out["lockin_requests_with_unmet"] = sum(1 for rid in locked if model.requests[rid].unmet > TOL)
    reasons: dict[str, int] = defaultdict(int)
    for x in recs:
        if not x["binding"]:
            for reason in x["reasons"]:
                reasons[reason] += 1
    out["reserved_elsewhere_but_infeasible_events"] = len(recs) - len(binding)
    out["reserved_elsewhere_infeasible_by_reason"] = dict(sorted(reasons.items()))
    for g in SIZE_GROUPS:
        g_ids = {r.request_id for r in reqs if r.size_group == g}
        groups[g]["lockin_requests"] = len(locked & g_ids)
        groups[g]["lockin_request_share"] = _ratio(len(locked & g_ids), len(g_ids))
        g_res = [r for r in res if r.request_id in g_ids]
        g_res_ids = {r.reservation_id for r in g_res}
        g_reserved = sum(r.original_tonnes for r in g_res)
        g_cancel = sum(e["tonnes"] for e in cancels if e["reservation_id"] in g_res_ids)
        groups[g]["reserved_t"] = g_reserved
        groups[g]["reservation_cancellation_share"] = _ratio(g_cancel, g_reserved)
    return out
