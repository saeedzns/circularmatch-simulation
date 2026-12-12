"""Outcome metrics. Denominators and cohort rules are documented in docs/model_design.md.

* Evaluation cohort = requests whose ``post_week`` lies in [eval_start, eval_end).
  Supply cohort = batches whose ``actual_week`` lies in the same window.
* Transport, handling and storage costs are *system-level*: every movement
  (direct, to hub, from hub) whose ``ship_week`` lies in the evaluation window,
  and storage charged in evaluation weeks. Hub legs are not attributable to one
  request, so cost is not split per request.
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
        "loaded_km": sum(s.vehicle_trips * s.distance_km for s in eval_ships),
        "vehicle_km": sum(s.vehicle_km for s in eval_ships),
        "tonne_km": sum(s.tonne_km for s in eval_ships),
        "tonne_km_hub_legs": sum(s.tonne_km for s in eval_ships if s.leg != "direct"),
        "transport_cost": sum(s.transport_cost for s in eval_ships),
        "handling_cost": sum(s.handling_cost for s in eval_ships),
        "storage_cost": sum(model.storage_cost_by_week.get(w, 0.0) for w in eval_weeks),
    }
    out["logistics_cost"] = out["transport_cost"] + out["handling_cost"] + out["storage_cost"]
    out["illustrative_co2e_kg_tkm_based"] = out["tonne_km"] * cfg.hypothetical_kg_co2e_per_tkm
    out["illustrative_co2e_kg_vkm_based"] = out["vehicle_km"] * cfg.hypothetical_kg_co2e_per_vkm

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
        out[f"abs_disparity_{key}"] = abs(a - b) if not (math.isnan(a) or math.isnan(b)) else NAN
    return out
