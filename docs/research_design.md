# CircularMatch — research design proposal (Milestone 0, DRAFT for owner approval)

All numbers here are **proposed synthetic modelling defaults, not industry facts**.
Hypotheses are left blank on purpose: they come from the owner (`owner_contributions.md`).

## 1. Research question
Under uncertain construction-material supply and demand, which coordination strategies improve
reuse while balancing economic cost, (illustrative) transport emissions, reliability and
stakeholder fairness?

Sub-questions:
- RQ1. What are the effects of early reservation (R) and regional hubs (H) on the fraction of
  requested tonnes met by reuse? Is there an R×H interaction?
- RQ2. Which cost, transport-emission and reliability trade-offs come with these effects?
- RQ3. Do small and large contractors get different outcomes, and how far can differences in
  their demand profiles explain any gap?
- RQ4. How robust are the policy rankings under the predeclared stress scenarios?
- RQ5 (optional, after core). Does a min-cost-flow allocator change RQ1–RQ3 compared with greedy
  matching?

## 2. Conceptual model (one paragraph)
Demolition sites release material **batches** over a 52-week horizon. Before release, a batch is
*announced* with a noisy forecast of its quantity and availability week. Construction projects post
**requests** that have a need window [earliest acceptance week, deadline]. A batch that is
released without a match can wait on the demolition site only briefly (an on-site holding limit).
After that it is discarded, meaning it goes to downcycling or landfill outside the system boundary.
Hubs store material longer, but they add a transport leg, a handling cost and a capacity limit.
The central difficulty is **timing mismatch**: supply arrives when no compatible demand is inside
its window. Early reservation tackles information timing. Hubs tackle physical timing.

## 3. Entities (Mesa agents are rule-based; no learning)
| Agent | State | Decision rule (explicit) |
|---|---|---|
| DemolitionCompany | location, own batches | Announces each batch with a forecast; releases it at the realised week. Optional feedback (D6): probability of offering batches to the platform. |
| ConstructionContractor | location, size group (small/large), requests | Posts requests; accepts any delivery that meets quality, category and window within the cost tolerance. |
| StorageHub | location, capacity (t), inventory | Accepts inbound material if capacity allows; holds it up to the maximum storage period. |
| MatchingCoordinator | open supply/demand views | Applies the policy's allocation rule; logs a structured explanation per allocation. |

`MaterialBatch` and `ConstructionRequest` are data records (entities), not agents. They carry every
field in the brief. Requests additionally carry `earliest_week`. Without it there is no timing
mismatch.

## 4. Event order within each week t (proposed)
1. **Announce**: batches with announce_week = t become visible with their *forecast* quantity/week.
2. **Post**: requests with post_week = t become visible.
3. **Release**: batches with actual_week = t become physically available (actual quantity).
   Reservations made earlier against a batch are reconciled: shortfalls cancel the latest
   reservations first, and the released demand re-opens.
4. **Expire**: hub or on-site material past its storage limit → discarded. Requests past their
   deadline → their unmet remainder becomes unfulfilled demand.
5. **Reserve** (P1/P3 only): match open requests to *announced, not yet released* batches using
   forecasts only.
6. **Match** (all policies): allocate *released* material (on site or at hubs) to open requests
   whose window contains t + transport time.
7. **Route to hub** (P2/P3 only): unmatched released on-site material moves to the nearest hub
   with spare capacity, if the expected holding cost is below a threshold.
8. **Transport & deliver**: shipments arrive (transport time is in whole weeks; default 0 inside the
   region). Costs, tonne-km and vehicle-km are recorded.
9. **Report**: stock snapshot and a mass-balance assertion.

## 5. Policies (2×2 factorial plus optional P4)
| | No hubs | Hubs |
|---|---|---|
| **Reactive** (matches released supply only) | P0 | P2 |
| **Early reservation** (also reserves announced supply on forecasts) | P1 | P3 |

Shared across policies: the same pre-generated scenario, the same greedy priority rule (D4), the
same costs and the same constraints. P4 is a min-cost-flow allocation (continuous quantities,
compatibility arcs, capacity arcs, interpretable cost weights) that replaces greedy matching in
step 6. It is optional.

**Leakage guard:** the reservation step receives a read-only *information view* built from
announcements up to week t. Tests assert that it never touches realised fields of unreleased
batches.

## 6. Stock-flow layer
Stocks (tonnes): Announced (information only, not mass), On-site available, Reserved, Hub
inventory, In transit, Delivered-for-reuse (cumulative), Discarded (cumulative). Unmet demand is a
separate demand-side stock.
Mass identity checked every week:
`released_cumulative = on_site + hub + in_transit + delivered + discarded`.
"Reserved" is a *tag* on announced or on-site tonnes, not extra mass, so tonnes are never counted
twice. Without D6 this is a **simplified stock-flow accounting model**, not system dynamics.

## 7. Uncertainty and scenario generation
Each scenario seed pre-generates every exogenous random quantity *before* any policy runs:
batch and request arrivals and attributes, forecast errors, supply delays and demand shocks.
Policies are deterministic given a scenario, so all five policies see identical environments
(common random numbers by construction, not by matching RNG call order).
Proposed defaults: 100×100 km synthetic region; 3 material categories; quality grades 1–3;
4 demolition firms, 12 contractors (about half small), 2 hubs; supply/demand tonnage ratio ≈ 1.0.
Forecast error is multiplicative lognormal on quantity plus an integer week delay (e.g. a Poisson
draw).

## 8. Metrics and analysis (detailed in the frozen protocol later)
- **Primary:** reuse fulfilment = Σ delivered tonnes / Σ requested tonnes, over requests whose
  deadline falls within the horizon.
- **Secondary:** tonnes reused, discarded and unmet; on-time rate; km, tonne-km and vehicle-km;
  hub utilisation; mean waiting time; logistics cost (synthetic EUR); runtime.
- **Illustrative emissions:** tonne-km × a HYPOTHETICAL kg CO2e/tkm factor, reported separately
  from a vehicle-km-based estimate. These figures make no lifecycle claim and include no NOx.
- **Fairness:** for small and large contractors, report fulfilment, waiting time, failure rate,
  absolute disparity and group n. Also report a stratified comparison (by requested size and
  distance) to separate group membership from demand profile.
- **Statistics:** per-seed paired differences against P0 and factorial contrasts (main R, main H,
  R×H) with percentile-bootstrap 95% CIs over ≥30 evaluation seeds. The distribution of per-seed
  differences is shown separately, so environment variability is not mistaken for estimation
  uncertainty.
- **Seeds:** 10 development seeds and a disjoint set of ≥30 evaluation seeds. The evaluation seeds
  are run only after the protocol is frozen.

## 9. Technical defaults needing owner approval (accept / modify)
- **D1. Horizon and time step:** 52 weekly steps plus a 12-week warm-up whose requests are
  excluded from the metrics, to avoid an empty-start bias.
- **D2. Mesa:** Mesa 3.5.x as a thin agent container, with the coordinator logic in plain Python
  functions (testable without Mesa). This keeps ABM vocabulary and ODD alignment without hiding
  logic in the framework. Alternative: plain Python only.
- **D3. Python:** 3.12 in CI, to match the brief and Mesa's minimum. The container has 3.13, so a
  3.12 interpreter will be installed for testing.
- **D4. Greedy priority:** earliest deadline first; then the candidate batch with the lowest
  delivered cost (transport + handling + storage); ties broken by id. This rule is size-blind, so
  any fairness gap comes from structure, not from an explicit priority.
- **D5. Discard semantics:** unmatched material past its on-site or hub limit counts as
  "discarded/downcycled" (it leaves the system). Demand that is not met is assumed to be covered
  by virgin material, which is not modelled.
- **D6. Feedback loop (optional, off in the core experiment):** a demolition firm's willingness to
  offer batches to the platform follows its recent match rate. Including this loop would justify
  the label "system dynamics". Excluding it keeps the core experiment clean.
- **D7. Licence:** MIT (proposed).
- **D8. Scope order:** core P0–P3 first; then P4 and the fairness-aware rule only if time allows.

## 10. Known limitations at design time
Synthetic parameters; no stakeholder input; a centralised coordinator, which real platforms may
not have; no prices or strategic behaviour; Euclidean distances; illustrative emission factors;
key literature unread (see the literature review).
