# Model design (Milestone 2 implementation)

Status: implements the **synthetic environment, agents, the 2×2 policy set P0–P3 (reactive
matching, early reservation, regional hubs), stock-flow accounting and verification tests**.
P4 (min-cost flow benchmark) is optional and belongs to Milestone 4.

> **P3 scope (owner requirement, M2 review):** P3 combines *direct* reservation with hub routing
> of *unreserved* material. It does **not** implement hub-mediated reservations (a hub lot cannot
> be reserved, and a reservation cannot route via a hub). P3 results are not evidence about fully
> integrated reservation and hub coordination.
All data are **SYNTHETIC**. The model is **agent-based simulation with stock-flow accounting**,
not a comprehensive system dynamics model (D6).

Code map: `entities.py` (records), `config.py` (parameters), `environment.py` (scenario
generator, all randomness), `agents.py` (Mesa agents), `policies.py` (matching rule),
`model.py` (weekly event loop, reservations, hub lots), `stocks.py` (stock ledger), `metrics.py` (outcomes),
`toy.py` (hand-calculated example), `cli.py`.

## 1. Units
Weeks (integer time), tonnes (t), km (Euclidean in a 100 × 100 km synthetic square), synthetic
EUR, and illustrative kg CO₂e computed with **hypothetical** factors.

## 2. Weekly event order (week t)
| Step | What happens | Policies |
|---|---|---|
| 1 Announce | Batches with `announce_week ≤ t` are visible as **forecasts** (`AnnouncedBatch`: announced quantity, announced grade, expected week; no realised fields) | used by P1/P3 |
| 2 Post | Requests with `post_week = t` open; `open_demand += quantity` | all |
| 3 Release & inspect | Batches with `actual_week = t` go on site with `actual_quantity` and `inspected_grade`; their reservations are **reconciled** (§6) | all |
| 4 Expire | Site batches with `t ≥ expiry_week` and hub lots with `t ≥ arrival + hub_sojourn` are discarded; requests with `t > deadline_week` close (remainder unmet; open reservations cancelled `deadline`) | all |
| 5 Reserve | Coordinator reserves announced, unreleased supply for open requests | P1, P3 |
| 6 Fulfil, then match | Released reserved material is shipped when its arrival enters the window; then reactive matching of unreserved site and hub supply | all |
| 7 Route to hub | Unreserved, unmatched material in its **last shippable week** is sent to a hub | P2, P3 |
| 8 Arrivals | Arrivals due in week t are booked as delivered or as hub inventory | all |
| 9 Report | Storage cost on hub inventory; stock snapshot; both identities asserted | all |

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
| Distance limit with hubs | D_max applies to **each leg** separately (site → hub, hub → request) |
| Hub lot availability | Shippable in weeks `arrival ≤ t < arrival + hub_sojourn`; discarded at the hub in week `arrival + hub_sojourn` |
| Hub capacity | `on hand + inbound in transit ≤ capacity` per hub, checked at routing time |
| Hub unit cost | sunk (origin handling + leg-1 transport + inbound handling, per t) + storage × weeks at hub + outbound handling + leg-2 transport; compared with the request's tolerance |
| Storage cost | Charged at step 9 of every week on hub inventory (including the arrival week) |

## 4. Horizon, cohort and drain (D1)
- `total_weeks = warmup (24; was 12 until the M3 owner decision) + evaluation (52) + drain`, with
  `drain = max(max_post_lead + max_window + 1, onsite_sojourn + hub_sojourn) + 1` (17 weeks by
  default, so `total_weeks = 81`). The supply term covers material that sits on site and then at
  a hub. The horizon is the same for every policy, so P0–P3 always share one scenario.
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

| `MatchingCoordinator`, reservation (P1, P3) | Step 5. Requests in FIFO order (same key as above); for each, announced unreleased batches in order of (believed release, direct unit cost, id). Feasible if the coordinator **believes** a ship week exists in `[r, r + onsite_sojourn − 1]`, with believed release `r = max(t, expected_week)`, whose arrival lies in the window; **announced** grade ≥ minimum; distance ≤ D_max; direct unit cost ≤ tolerance. Reserves `min(unreserved need, announced − already reserved)`. Reservations are **direct only** (never via a hub). A reservation is a tag on the batch, not a mass movement. |
| Reconciliation at release (step 3) | For each active reservation on the released batch: cancel `request_closed` if the request has closed; `quality` if the inspected grade is below the minimum; `timing` if no ship week remains whose arrival fits the window. Then, if reserved tonnes exceed the **actual** quantity, cut the **latest** reservations first (`quantity`, partial cuts allowed). |
| Fulfilment (step 6) | A released reservation ships in the first week its arrival is ≥ earliest; if arrival would be after the deadline it is cancelled (`timing`). Other cancellations: `onsite_expiry` (step 4 or before hub routing), `deadline` (request closes first). Cancelled tonnes immediately return to the request's open need and the batch's free supply and can be matched reactively in the same week. |
| Reservation horizon (sensitivity) | `reservation_horizon_weeks = H` (default `None` = unrestricted): a reservation in week t requires the earliest believed feasible ship week ≤ t + H, i.e. the reserved material is expected to leave the site within H weeks of being locked. Rejection reason `beyond_reservation_horizon`. |
| Hub routing (P2, P3) | Step 7, in week `expiry_week − 1`: unreserved remaining material is sent to hubs. **Relaxed rule (baseline, D10):** fill hubs within D_max in order of distance (ties by id) up to spare capacity. **Strict rule (sensitivity, as in Yu et al. 2024):** only the nearest hub; a hub lot can serve a request only if that hub is also the request's nearest hub. Material that cannot be routed is discarded at expiry. |
| Reactive matching with hubs | Hub lots are candidate sources like site batches (category, grade, D_max on leg 2, window, cost with the hub unit cost). Supply order: oldest release first, then lowest unit cost, then source id. |

Every shipment stores a structured explanation: priority key, criteria values (distance, arrival,
unit cost, grades, window, cost tolerance), rank among feasible suppliers, number of feasible
batches, and counts of rejected same-category candidates by reason.

## 7. Synthetic environment (generator) and traceability (owner requirement 6)
All values are SYNTHETIC design choices. The `[#n]` column refers to `literature_to_design.md`.

| Element | Default | Basis |
|---|---|---|
| Demolition projects | Poisson, 0.6 / week; each yields one batch per category | Synthetic; scale chosen for fast runs (expected 0.6 × 80 weeks × 3 ≈ 144 batches per run) |
| Construction projects | Poisson, rate = 0.6 × (expected supply t per project ÷ expected demand t per project) ÷ `supply_demand_ratio` (1.0), so the ratio is in expected **tonnes** (fixed in M3; previously a ratio of project rates); one request per category | Synthetic; the ratio is a sensitivity parameter |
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

Random streams (revised in Milestone 3 preparation): `SeedSequence(seed, spawn_key=(stream, week[,
project]))` gives one stream per event type (demolition count, demolition project, construction
count, construction project, cluster centres), week and project index. Each project draws a
fixed-length vector of uniforms, and parameters act through inverse CDFs on them. Consequences
(all tested in `tests/test_scenario_randomness.py`):
- a longer horizon keeps every earlier project identical;
- policy-side parameters leave the exogenous events unchanged;
- scaled forecast errors re-use the same deviates;
- quality-error sets are nested, and extra demand only adds projects.

IDs encode the project's start week (`B0012-0S` = week 12, project 0, structural). The
`Scenario.fingerprint()` SHA-256 of all exogenous inputs, and `prefix_fingerprint(week)` for
projects starting before a week, show that compared runs share identical environments.
`ModelConfig.config_hash()` identifies the parameters. Because the generator changed, every
seed now produces a different scenario than in Milestones 1–2.

## 8. Stock-flow layer
See `stocks.py`. Identities are asserted after every week:
- supply: `released_cum = on_site + to_hub + hub + in_transit + delivered + discarded`
- demand: `posted_cum = open_demand + in_transit + delivered + unmet`

`to_hub` is material in transit on leg 1, `in_transit` is material on its way to a request (from
a site or a hub). Reservations are **tags, not stocks**: `reserved_announced` (on unreleased
batches) and `reserved_on_site` are reported, and the ledger checks `reserved_on_site ≤ on_site`.
No feedback loop acts on the stocks (D6 off).

## 9. Metrics (cohort-based; see `metrics.py`)
- **Primary:** `fulfilment_share_qty` = delivered t / requested t over the cohort.
- `fulfilment_share_request_mean`: mean per-request fulfilled fraction (request level, Q4).
- `full_fill_share`: share of fully served requests (S1-comparable count metric).
- `allocation_failure_rate`: share of requests receiving nothing.
- `mean_wait_weeks_per_tonne`: tonne-weighted (arrival − earliest week).
- `on_time_share_of_delivered`: 1 by construction in P0. It is kept as a check.
- Transport, cost and illustrative CO₂e, from separate perspectives (never mixed):
  - `sys_*`: system level, fixed operating window. Movements whose `ship_week` is in the
    evaluation window, plus storage charged in those weeks.
  - `cohort_*`: attributable to cohort requests, in any week including the drain. For
    hub-delivered tonnes, this includes the pro-rata share of the inbound leg and the storage
    those tonnes accrued.
  - `unattributed_hub_*`: whole-run hub costs that no request received (tonnes discarded at a
    hub or still there at the end).
  - `horizon_*`: whole-run totals.

  Identity (tested): attributed + unattributed = horizon. See `experiment_protocol.md` §3.
- Reservation lock-in diagnostic (`model._detect_lockin`, no effect on decisions). Each week,
  released material reserved for other requests is assessed for each request with unmet need.
  It counts as **binding** if it passes every criterion; otherwise it is recorded as
  independently infeasible, with reasons. Group-level lock-in and cancellation shares, and
  signed (small − large) disparities, are reported.
- Delivery channels: `delivered_direct_t`, `delivered_from_hub_t`, `delivered_via_reservation_t`.
- Hubs: `routed_to_hub_t`, `hub_mean_inventory_t`, `hub_mean_utilisation` (NaN without hubs or with
  zero or unlimited capacity).
- Reservations: `n_reservations`, `reserved_t`, `reservation_cancelled_t`, cancellation share and
  cancelled tonnes by reason.
- Supply cohort: released, reused, discarded, discard share.
- Groups (small/large) for each request metric, plus absolute disparities.

## 10. Known implementation limitations (Milestone 2)
- Reservation is greedy and first-come: an early request can lock supply that a later, more urgent
  request would need (by design; Q3). There is no re-optimisation of reservations.
- Reservations are only direct; hub lots cannot be reserved. Contractors cannot reject or renege.
- Hub routing happens only in the last shippable week; there is no earlier "speculative" routing,
  no hub-to-hub transfer and no capacity reservation for future inbound material.
- Explanations count rejected candidates only for same-category sources assessed in weeks when the
  request was open.
- Euclidean distances; no road network.
- Greedy matching is not globally optimal and not guaranteed to be monotone in its constraints.
