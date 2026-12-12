# Model design (Milestone 1 implementation)

Status: implements the **synthetic environment, agents, P0 reactive FIFO matching, stock-flow
accounting and verification tests**. Reservation (P1/P3) and hubs (P2/P3) arrive in Milestone 2.
All data are **SYNTHETIC**. The model is **agent-based simulation with stock-flow accounting**,
not a comprehensive system dynamics model (D6).

Code map: `entities.py` (records), `config.py` (parameters), `environment.py` (scenario
generator, all randomness), `agents.py` (Mesa agents), `policies.py` (matching rule),
`model.py` (weekly event loop), `stocks.py` (stock ledger), `metrics.py` (outcomes),
`toy.py` (hand-calculated example), `cli.py`.

## 1. Units
Weeks (integer time), tonnes (t), km (Euclidean in a 100 × 100 km synthetic square), synthetic
EUR, and illustrative kg CO₂e computed with **hypothetical** factors.

## 2. Weekly event order (week t)
| Step | What happens | Milestone 1 |
|---|---|---|
| 1 Announce | Batches with `announce_week = t` become visible as forecasts | Generated, **not used** by P0 |
| 2 Post | Requests with `post_week = t` open; `open_demand += quantity` | ✓ |
| 3 Release & inspect | Batches with `actual_week = t` go on site with `actual_quantity` and `inspected_grade` | ✓ |
| 4 Expire | Batches with `t ≥ expiry_week` are discarded; requests with `t > deadline_week` close and their remainder becomes unmet | ✓ |
| 5 Reserve | P1/P3 only | Milestone 2 |
| 6 Match | Coordinator allocates released material to open requests | ✓ (P0) |
| 7 Route to hub | P2/P3 only | Milestone 2 |
| 8 Ship & deliver | Shipments created; arrivals for week t booked as delivered | ✓ |
| 9 Report | Stock snapshot; both identities asserted | ✓ |

Because release (3) precedes expire (4) and match (6), material released in week t can be matched
in week t. Because expire (4) precedes match (6), material is never matched in its expiry week.

## 3. Boundary conventions (owner requirement 1)
| Quantity | Convention |
|---|---|
| Batch availability | Allocatable in weeks `actual_week ≤ t < actual_week + onsite_sojourn` (start **inclusive**, `expiry_week` **exclusive**) |
| Batch expiry | Remainder is discarded in step 4 of week `expiry_week` exactly |
| Request acceptance window | A delivery is acceptable if `earliest_week ≤ arrival_week ≤ deadline_week` (**both inclusive**) |
| Request visibility | Open from step 2 of `post_week` (inclusive) |
| Request closure | Step 4 of week `deadline_week + 1`; the remainder is booked as unmet. Requests fully allocated earlier close at the end of step 8 |
| Arrival | `arrival_week = ship_week + floor(distance / km_per_week)`. The default speed gives 0 weeks in the region |
| Early arrival | Not allowed: P0 has no contractor-side storage, so a match whose arrival would precede `earliest_week` is rejected (`too_early`) and can happen in a later week |
| Distance limit | Feasible if `distance ≤ d_max_km` (inclusive) |
| Quality | Feasible if `inspected_grade ≥ min_grade` (grades 1–3, 3 best) |
| Cost tolerance | Feasible if `handling_cost + transport_cost_per_tkm × distance ≤ max_unit_cost` (inclusive) |

## 4. Horizon, cohort and drain (D1)
- `total_weeks = warmup (12) + evaluation (52) + drain`, with
  `drain = max(max_post_lead + max_window + 1, onsite_sojourn) + 1` (16 weeks by default).
- **Inventory is preserved** across warm-up → evaluation → drain. Nothing is reset; the
  phases are analysis labels only.
- **Evaluation cohort** = requests with `eval_start ≤ post_week < eval_end`. **Supply cohort** =
  batches with `eval_start ≤ actual_week < eval_end`.
- **New supply and requests continue to arrive during warm-up and drain.** The exogenous arrival
  processes run over the whole horizon, so cohort requests near the end face the same competition
  as earlier ones (no artificial end-of-horizon effect). Drain-period arrivals are not in the
  cohort.
- **No future information:** the coordinator never sees cohort labels, the horizon end, or any
  unreleased or unposted record. Tests `test_leakage.py` and
  `test_cohort_requests_resolved_by_end` check this.
- The drain length guarantees that every cohort request closes before the run ends (asserted in
  tests).

## 5. Handling of edge cases (owner requirement 3)
| Case | Handling |
|---|---|
| **Infeasible request** (no compatible supply ever) | Stays open until its deadline, then its full quantity is booked as unmet. It **stays in all denominators**: excluding it would inflate fulfilment. Explanations record rejection reasons whenever same-category candidates were assessed. |
| **Zero demand** (no cohort requests) | Fulfilment and group ratios are **NaN (undefined)**, never 0. Stock identities still hold. |
| **Zero supply** | Fulfilment = 0 (defined, since demand > 0); discard share = NaN. |
| **Missing group** (one size group has n = 0) | That group's ratios are NaN, `n_requests = 0` is reported, and disparities are NaN. No imputation. |
| Discarded material | Leaves the **simulated reuse system**. It does **not** necessarily become landfill waste: downcycling, recycling or other markets lie outside the boundary (D5). |
| Unmet demand | Assumed to be met by non-reuse sources outside the boundary (not modelled). |

## 6. Agents and decision rules (all explicit; no learning)
| Agent | Rule |
|---|---|
| `DemolitionCompany` | Releases each batch at its realised week; no withholding. |
| `ConstructionContractor` | Posts each request at its posting week; accepts any allocation that satisfies §3. |
| `MatchingCoordinator` (P0) | Each week: (1) order open requests **FIFO by `post_week`, ties by `request_id`** (D4 baseline; `edf` = deadline, then post week, then id, is available for sensitivity runs). (2) For each request, list same-category released batches that pass every criterion in §3. (3) Draw from them **oldest release first, then lowest delivered unit cost, then batch id**, allocating `min(remaining demand, remaining supply)` until the request is met or candidates run out. Partial fulfilment is allowed. Contractor size is never read. |

Every shipment stores a structured explanation: priority key, criteria values (distance, arrival,
unit cost, grades, window, cost tolerance), rank among feasible suppliers, number of feasible
batches, and counts of rejected same-category candidates by reason.

## 7. Synthetic environment (generator) and traceability (owner requirement 6)
All values are SYNTHETIC design choices. The `[#n]` column refers to `literature_to_design.md`.

| Element | Default | Basis |
|---|---|---|
| Demolition projects | Poisson, 0.6 / week; each yields one batch per category | Synthetic; scale chosen for fast runs (expected 0.6 × 80 weeks × 3 ≈ 144 batches per run) |
| Construction projects | Poisson, rate = 0.6 / `supply_demand_ratio` (1.0); one request per category | Synthetic; the ratio is a sensitivity parameter |
| Temporal ordering | Demolition releases interior → envelope → structural, 4 weeks apart; construction needs the reverse | Adapted from S1 [#7]; `temporal_ordering=false` gives independent offsets (less structured comparison, D12) |
| Spatial structure | Demolition uniform; construction around 3 cluster centres (sd 8 km) | Adapted from S1 [#8]; `demand_clustering=false` gives uniform locations (D12) |
| Quantities | Lognormal, means 60/25/15 t (structural/envelope/interior), shape 0.5; request means × 0.6 (small) or × 1.4 (large) | Synthetic; size multipliers create the heterogeneity in Q4 |
| Grades | Announced grade 1/2/3 with probabilities 0.3/0.4/0.3; inspected grade differs by ±1 with probability 0.15 | Adapted from S1/S6 [#11] |
| Forecast errors | Actual quantity = announced × lognormal (σ 0.2, mean 1); delay ~ Poisson(1) week; announced 6 weeks before the expected week | Independent [#12]; used from Milestone 2 |
| Request timing | Post 2–8 weeks before the earliest week; window 2–6 weeks | Synthetic [#6] |
| Sojourn | On site 4 weeks | Adapted from S1 [#6] (weeks, not S1's months) |
| Costs | Handling 3–8 €/t; transport 0.15 €/tkm; tolerance 8–20 €/t | Synthetic [#5] |
| Transport | D_max 50 km [#3]; 1000 km/week (same-week delivery); payload 25 t; empty return factor 1 | Synthetic |
| Emissions | 0.1 kg CO₂e/tkm and 0.9 kg CO₂e/vkm, both **HYPOTHETICAL** and reported separately | Independent [#25] |
| Contractors | 12 (6 small, 6 large); large ones are twice as likely to receive a project | Synthetic |

Random streams: `SeedSequence(seed).spawn(5)` gives separate streams for locations, supply, demand,
forecast errors and quality. The `Scenario.fingerprint()` SHA-256 of all exogenous inputs proves
that policies are compared on identical environments.

## 8. Stock-flow layer
See `stocks.py`. Identities are asserted after every week:
- supply: `released_cum = on_site + hub + in_transit + delivered + discarded`
- demand: `posted_cum = open_demand + in_transit + delivered + unmet`

`hub` is 0 in Milestone 1. No feedback loop acts on the stocks (D6 off).

## 9. Metrics (cohort-based; see `metrics.py`)
- **Primary:** `fulfilment_share_qty` = delivered t / requested t over the cohort.
- `fulfilment_share_request_mean`: mean per-request fulfilled fraction (request level, Q4).
- `full_fill_share`: share of fully served requests (S1-comparable count metric).
- `allocation_failure_rate`: share of requests receiving nothing.
- `mean_wait_weeks_per_tonne`: tonne-weighted (arrival − earliest week).
- `on_time_share_of_delivered`: 1 by construction in P0. It is kept as a check.
- Transport: `loaded_km`, `vehicle_km`, `tonne_km`; costs: transport, handling, logistics.
- Supply cohort: released, reused, discarded, discard share.
- Groups (small/large) for each request metric, plus absolute disparities.

## 10. Known implementation limitations (Milestone 1)
- Only P0. Announcements and announced grades are generated but unused.
- Explanations count rejected candidates only for same-category batches assessed in weeks when the
  request was open.
- Euclidean distances; no road network.
- Greedy matching is not globally optimal and not guaranteed to be monotone in its constraints.
