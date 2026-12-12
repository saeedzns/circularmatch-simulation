# CircularMatch — research design (Milestone 0, revision 2, APPROVED by owner 2026-12-12)

> Approval: the owner reviewed and approved D1–D13 with clarifications and set hypotheses H1–H3
> (verbatim in `owner_contributions.md`). D4 = FIFO baseline, EDF as sensitivity analysis.
> Implementation details of the approved clarifications are in `model_design.md`.

All numbers here are **proposed synthetic modelling defaults, not industry facts**. Hypotheses are
left blank: they come from the owner (`owner_contributions.md`). Literature support for each
decision is traced in [`literature_to_design.md`](literature_to_design.md) (row numbers in [#]).

## 0. Changes from revision 1 (after reading S1, S2, S4)
| Change | Reason |
|---|---|
| Added a **distance feasibility limit D_max**; hubs extend reach by splitting the trip into two legs [#3] | In S1 hubs act on space *and* time. Revision 1 gave hubs only a time benefit, so P2/P3 would have tested half the mechanism |
| Renamed on-site holding limit and request window as **sojourn times** [#6] | Aligns with S1's terminology and parameter |
| Added **quality uncertainty** (announced vs inspected grade) [#11] | S1 models quality randomly and S6 names missing quality information. It also makes reservation risk realistic |
| Added an optional **opposite release/need ordering** of categories [#7] and **clustered demand vs dispersed supply** [#8] | Literature-grounded causes of timing and spatial mismatch, instead of arbitrary noise |
| D4 priority rule: now an owner choice between FIFO (S1) and EDF [#14] | Revision 1 picked EDF without a source |
| Horizon: added a **drain period** so requests posted near the end can be resolved [#16] | Avoids censoring bias in the primary-metric denominator |
| Added a count-based secondary metric comparable to S1 [#23] | Comparability |
| V&V plan restructured around Sargent's four aspects; added **pattern-level plausibility checks vs S1** [#19–22] | S2 |
| Statistics: Bonferroni-adjusted simultaneous CIs for the 3 primary factorial contrasts [#18] | S2 p9 |
| Removed the implication that a hybrid-simulation methodology source was reviewed | Correction (the JOS DOI is Sargent 2013) |

## 1. Research question and sub-questions
Under uncertain construction-material supply and demand, which coordination strategies improve
reuse while balancing economic cost, (illustrative) transport emissions, reliability and
stakeholder fairness?

- **RQ1** What are the effects of early reservation (R) and regional hubs (H) on the share of
  requested tonnes met by reuse, and do they interact (R×H)?
- **RQ2** What cost, transport and reliability trade-offs come with them?
- **RQ3** Do small and large contractors experience different outcomes, and how much of any gap is
  explained by differences in demand profile (size, location, category, window)?
- **RQ4** How robust are the effects under predeclared stress scenarios, and where do they change
  sign (indicative "tipping" ranges from one-factor sweeps)?
- **RQ5** (optional) Does a min-cost-flow allocator change RQ1–RQ3 relative to greedy matching?

Hypotheses (owner-approved, not predetermined conclusions):
- **H1** Early reservation improves timely material fulfilment under moderate forecast uncertainty.
- **H2** Regional hubs improve timely material fulfilment when substantial spatial or temporal
  mismatch exists.
- **H3** Reservation and regional hubs may produce complementary benefits, but their interaction
  depends on forecast accuracy, storage constraints and transport feasibility.

## 2. Conceptual model
Demolition firms release material batches. Each batch is announced first, with a noisy forecast of
its quantity, release week and quality grade, and is inspected at release. Contractors post requests
with a window [earliest, deadline], a category, a minimum grade, a quantity and a cost tolerance.
Material can go **directly** (distance ≤ D_max, within the on-site sojourn) or **via a hub** (each
leg ≤ D_max, longer hub sojourn, finite capacity, handling and storage costs). Unmatched material
past its sojourn is discarded, meaning it leaves the system to downcycling or landfill. Unmet demand
is assumed to be covered by virgin material outside the system boundary.

## 3. Review against the accessible literature (the 10 focus points)
1. **Direct vs hub-mediated matchmaking.** Both channels are kept [#1]. Hubs act on time [#2] and
   space [#3]. Unlike S1, hubs have capacity and costs [#5], so they can hurt as well as help. The
   relaxed routing rule [#4] is a declared deviation from S1 and gets a sensitivity run with
   S1's strict nearest-hub rule.
2. **Compatibility and quality uncertainty.** Same category, inspected grade ≥ minimum, feasible
   distance and time, and cost within tolerance [#9]. The announced grade may differ from the
   inspected grade [#11]. Reactive policies see only inspected grades; reservation relies on
   announced grades and can fail.
3. **Spatial and temporal feasibility.** D_max [#3]; transport time is whole weeks derived from
   distance (default 0–1 week in a 100 km region); delivery must land inside the request window.
4. **Storage and expiry.** On-site sojourn (short) < hub sojourn (longer) [#2, #6]. No physical
   degradation inside the sojourn; this limitation is shared with S1.
5. **Stakeholder heterogeneity.** Contractor size groups differ in request size and count. Firms
   are located with clustered demand and dispersed supply [#8]. Optional participation feedback
   [#15].
6. **Reservation and cancellation.** Reservation in P1/P3 uses only the information view at week t
   [#12]. At release, any shortfall in quantity, grade or timing cancels the latest reservations
   first; the demand re-opens and the material becomes available to others [#13]. A reserved tonne
   is a tag on announced or on-site mass, never extra mass.
7. **Transport and handling cost accounting.** Each shipment records leg distance, tonnes,
   tonne-km and vehicle-km (= ⌈t / payload⌉ × km × (1 + empty-return factor)). Costs are
   per tonne-km transport, per tonne handling at the hub (in and out) and per tonne-week storage.
   Every term is reported separately.
8. **Verification ≠ validation.** `verification.md` will hold Sargent's four parts [#19]: data
   validity (synthetic: N/A, stated); conceptual model validity (literature traceability +
   owner walkthrough); computerized verification (automated tests, traces, toy cases, extreme
   conditions [#20]); operational validity (behaviour exploration and pattern checks vs S1 [#21]
   only, with **empirical validation NOT PERFORMED** [#22]).
9. **Statistics for stochastic simulation.** Pre-generated exogenous inputs per seed give common
   random numbers by construction; equality is checked by hash [#17]. Unit of analysis = one
   seed. The primary analysis is the per-seed paired differences for the 3 factorial contrasts
   (R main effect, H main effect, R×H interaction) on the primary metric, with percentile-bootstrap
   95% CIs, Bonferroni-adjusted to a simultaneous 95% across the 3 contrasts [#18]. Secondary
   metrics are descriptive with unadjusted CIs and labelled as such. The distribution of per-seed
   differences is plotted separately from the CI of the mean. The precision target is declared in
   the protocol (e.g. CI half-width ≤ 1 percentage point on the primary metric); n is set from the
   development seeds, not from evaluation results.
10. **Responsible decision support.** Per-allocation explanations listing criteria and rejected
    alternatives [#27]. Group outcomes come with group n and a stratified comparison [#26]. The
    dashboard frames outputs as decision support under stated assumptions, not optimal policy.

## 4. Entities
| Agent | State | Rule (explicit, no learning) |
|---|---|---|
| DemolitionCompany | location, batches | Announces each batch (forecast qty/week/grade); releases it at the realised week with the inspected grade. Optional participation feedback (D6). |
| ConstructionContractor | location, size group, requests | Posts requests; accepts allocations satisfying #9. |
| StorageHub | location, capacity, inventory | Accepts inbound material if there is spare capacity; enforces hub sojourn. |
| MatchingCoordinator | information view, open supply/demand | Applies the policy rule (D4 priority); logs explanations. |

## 5. Weekly event order
1. Announce → 2. Post requests → 3. Release and inspect (reconcile reservations, cancel shortfalls)
→ 4. Expire (sojourn and deadline) → 5. Reserve (P1/P3) → 6. Match released material (all
policies; direct or from hubs) → 7. Route unmatched released material to a hub (P2/P3) →
8. Transport and deliver → 9. Record stocks and assert mass balance.

## 6. Policies (2×2 factorial, plus optional P4)
| | No hubs | Hubs |
|---|---|---|
| Reactive | P0 | P2 |
| Early reservation | P1 | P3 |

## 7. Stock-flow layer
Mass identity checked every week:
`released_cumulative = on_site + hub + in_transit + delivered + discarded`.
Reserved is a tag, not a stock of mass. Without D6 this is a **simplified stock-flow accounting
model**.

## 8. Metrics
- **Primary:** Σ delivered t / Σ requested t, over requests posted in the evaluation window (the
  drain period ensures they all resolve).
- **Secondary:** count share of fully served requests (S1-comparable); tonnes reused, discarded and
  unmet; on-time rate; km, tonne-km, vehicle-km; hub utilisation; waiting time; cost components;
  reservation cancellation rate; runtime.
- **Illustrative CO₂e:** tonne-km × hypothetical factor, reported separately from a vehicle-km
  estimate. No NOx.
- **Fairness:** small vs large fulfilment, waiting, failure rate, absolute disparity, group n, and a
  stratified comparison.

## 9. Pattern-level plausibility checks (predeclared, not validation)
- PC1: lengthening hub sojourn (others fixed) does not lower the match share, on average over seeds.
- PC2: with a fixed total hub capacity, adding hubs does not necessarily raise the match share, and
  hub location changes outcomes.
Results are reported whether they agree with S1 or not. A disagreement prompts a review of the
code, but the model is not tuned to agree.

## 10. Research contribution: established vs extension
| Element | Status | Basis | Claim allowed |
|---|---|---|---|
| ABM of direct and hub-mediated construction matchmaking with sojourn limits | **Established** | S1 | "builds on Yu et al. (2024)" |
| Paired factorial (R × H) with common random numbers and interaction estimate | Established *method*; extension *relative to S1* (S1: scenario sweeps, 5 iterations) | S2 (replications), standard DOE practice | "a statistically designed comparison", not novel |
| Forecast uncertainty and information-availability constraints (leakage-tested) | Extension relative to S1 | S7 names reservation; S6 names visibility | "models reservation under imperfect forecasts". Novelty unknown (S3/S5 unread) |
| Hub capacity and cost accounting | Extension relative to S1 (S1 excludes, p10) | — | "adds capacity and costs omitted in S1" |
| Interaction effect estimation | Established statistics | — | No novelty claim |
| Allocation explanations | Engineering contribution | — | "transparent", not "explainable AI" in a formal sense |
| Contractor-size fairness assessment | Extension relative to S1 | — | Descriptive, with stated limits |
| Sensitivity and robustness | Established practice (S2 p5) | S2 | — |
| Reproducible computational verification | Established practice (S2 §7) | S2 | "verified prototype" |

**Overall position:** a portfolio-scale, verified and statistically analysed variant of S1's
mechanism with operational detail (capacity, cost, forecasts, partial quantities). It is
**not** a claim of scientific novelty. Using Python or Mesa is not a contribution.

## 11. Technical defaults needing owner approval
- **D1** Horizon: 12-week warm-up + 52-week evaluation window + drain period (= max request window).
- **D2** Mesa 3.5.x as a thin agent container; decision logic in plain, testable functions.
- **D3** Python 3.12 in CI.
- **D4** Matching priority: **FIFO by posting time** (aligns with S1) *or* EDF. The non-chosen rule
  is run as a sensitivity analysis.
- **D5** Unmatched material past its sojourn is discarded; unmet demand is covered by virgin material
  outside the boundary.
- **D6** Participation feedback off in the core experiment; optional secondary experiment.
- **D7** MIT licence.
- **D8** Order: P0–P3 → verification → experiment → P4/fairness-aware rule only if time allows.
- **D9 (new)** Add distance feasibility D_max (hubs extend reach) [#3].
- **D10 (new)** Hub routing: nearest hub with spare capacity (relaxed), with S1's strict rule as a
  sensitivity run [#4].
- **D11 (new)** Add quality uncertainty (announced ≠ inspected grade) [#11].
- **D12 (new)** Generate timing mismatch via opposite category ordering [#7] and clustered demand
  [#8].
- **D13 (new)** Bonferroni-adjusted simultaneous CIs for the 3 primary contrasts; secondary metrics
  descriptive [#18].

## 12. Known limitations at design time
Synthetic parameters; no stakeholder input; a centralised coordinator; no prices or strategic
behaviour; Euclidean distances; illustrative emissions; no physical quality decay; S3 and S5
unread; no reviewed methodological source for ABM–SD hybrid coupling.
