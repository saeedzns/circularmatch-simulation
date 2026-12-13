# Milestone 3 results: frozen final evaluation

> **All data are SYNTHETIC.** The parameters are illustrative assumptions, not measurements of
> Dutch (or any) construction logistics. Euro amounts are synthetic; CO₂e figures are
> hypothetical. **Empirical validation: NOT PERFORMED.** These results describe the behaviour of
> this model under the frozen protocol. They are not evidence about real reservation platforms or
> regional hubs.

## 1. Run identity

| Item | Value |
|---|---|
| Protocol | `docs/experiment_protocol.md` (status FROZEN), spec `configs/final_protocol.json` |
| Code | commit `e908ec4aa0f4cd19728c14c923c3cbbf698670df`, clean tracked tree; local annotated tag `protocol-v1` |
| Remote tag | **Not created.** Pushing the tag was refused (HTTP 403 through this session's proxy). The commit itself is on the remote branch; CI succeeded on it (run 49049774788) before the final run. The owner needs to create `protocol-v1` on this commit. |
| Run | `results/final/final-20261213T011338Z-e908ec4` (read-only); analysis in `…__analysis` |
| Seeds / scenarios | 200 seeds (10001–10200, n fixed before the run); 39 scenarios × 4 policies = 31,200 simulations |
| Failures / exclusions | 0 / 0 (`failures.csv`, `exclusions.csv` are empty); pairing check passed |
| Bootstrap | paired percentile, 20,000 resamples, seed 5,000,001 |
| Wall clock | 362.3 s, 4 workers (≈21 CPU-minutes of simulation) |

This run is the first and only final run of e908ec4. No parameter, seed or analysis setting was
changed after the outcomes were seen. The report tables below were read from the analysis CSVs.
Additional descriptive summaries (cost split, horizon binding) were computed directly from
`replications.csv.gz`, without new simulations.

## 2. Confirmatory results (reference scenario, primary metric)

Primary metric: the quantity-weighted fulfilment share of cohort requests (`fulfilment_share_qty`).
Effects are in percentage points (pp). The CIs are Bonferroni-adjusted (98.333%, three contrasts),
with n = 200 paired environments. The interpretation uses the owner's synthetic 1 pp threshold
(SESOI).

| Contrast | Mean | 98.333% CI | Half-width | SD across envs | Envs < 0 / > 0 | Interpretation |
|---|---|---|---|---|---|---|
| Reservation, R = ½[(P1−P0)+(P3−P2)] | **−2.74** | [−3.05, −2.44] | 0.31 | 1.81 | 98% / 2% | negative, exceeds 1 pp |
| Hub, H = ½[(P2−P0)+(P3−P1)] | **+4.86** | [+4.48, +5.26] | 0.39 | 2.29 | 0% / 100% | positive, exceeds 1 pp |
| Interaction, I = P3−P2−P1+P0 | **−1.59** | [−1.88, −1.31] | 0.28 | 1.68 | 87.5% / 12.5% | negative, exceeds 1 pp |

The precision target (half-width ≤ 1 pp) was met for all three contrasts.

**Effect distributions** (per-environment paired effects, pp; `contrast_distributions.png`):

| Contrast | 5% | 25% | Median | 75% | 95% | Min | Max |
|---|---|---|---|---|---|---|---|
| Reservation | −5.90 | −3.61 | −2.57 | −1.40 | −0.32 | −9.21 | +1.75 |
| Hub | +1.56 | +3.26 | +4.67 | +6.18 | +8.93 | +0.28 | +11.77 |
| Interaction | −4.24 | −2.51 | −1.30 | −0.47 | +0.61 | −9.28 | +2.81 |

**Against the owner's hypotheses** (which were not treated as predetermined conclusions):

- **H1 (reservation improves fulfilment under moderate forecast uncertainty): not supported.** In
  this model, early reservation *lowered* fulfilment by about 2.7 pp. It lowered fulfilment in 98%
  of environments. This is a negative result.
- **H2 (hubs improve fulfilment): supported in the reference scenario**, by about +4.9 pp. The
  effect is positive in every environment. Hubs come with substantially higher system logistics
  cost (§4).
- **H3 (complementary benefits): not supported.** The interaction is negative: adding reservation
  to hubs costs more fulfilment (P3−P2 = −3.5 pp) than adding it without hubs (P1−P0 = −1.9 pp).
  The combination P3 is worse than hubs alone (P2) on the primary metric.

Statistical significance is not practical importance. The 1 pp threshold is a synthetic convention
chosen by the owner, not a real-world materiality judgement.

### Reference policy means (n = 200 environments; mean requests per environment 82.7, range 46–119)

| Metric | P0 reactive | P1 reservation | P2 hubs | P3 both |
|---|---|---|---|---|
| Fulfilment share, quantity (primary) | 0.472 | 0.453 | **0.529** | 0.494 |
| Fulfilment share, request mean | 0.516 | 0.497 | 0.573 | 0.536 |
| Full-fill share | 0.404 | 0.361 | 0.466 | 0.402 |
| Allocation failure rate | 0.389 | 0.388 | 0.338 | 0.349 |
| Mean wait (weeks per tonne) | 1.32 | 1.48 | 1.06 | 1.39 |
| Discard share of supply | 0.535 | 0.553 | 0.477 | 0.510 |
| Reservation cancellation share (of reserved t) | – | 0.195 | – | 0.194 |
| Lock-in requests per environment | 0 | 2.08 | 0 | 1.80 |

### Secondary metrics (reference, 95% CIs, exploratory)

| Metric | Reservation | Hub | Interaction |
|---|---|---|---|
| Fulfilment, request mean (pp) | −2.82 [−3.06, −2.58] | +4.77 [+4.49, +5.04] | −1.74 [−1.96, −1.53] |
| Full-fill share (pp) | −5.37 [−5.74, −4.99] | +5.10 [+4.78, +5.43] | −2.04 [−2.37, −1.72] |
| Discard share (pp) | +2.57 [+2.32, +2.82] | −4.98 [−5.35, −4.61] | +1.54 [+1.26, +1.81] |
| Cohort cost per delivered t (EUR) | −0.30 [−0.34, −0.27] | +0.90 [+0.85, +0.95] | −0.63 [−0.69, −0.57] |
| Cohort tonne-km | −3,726 [−4,075, −3,379] | +8,271 [+7,769, +8,788] | −4,035 [−4,473, −3,612] |
| Signed disparity small−large (pp) | −0.38 [−1.16, +0.40] | −0.40 [−1.07, +0.28] | −0.57 [−1.24, +0.06] |

**Caveat on the automatic labels.** The analysis code applies the 1 pp threshold label to every
metric. For cost per tonne (EUR) and tonne-km that label ("exceeds practical threshold") is
meaningless, because 0.01 EUR or 0.01 tonne-km is not a meaningful threshold. Only the sign and
CI of those rows should be read. This is a labelling flaw in the frozen analysis code, not a
change to any estimate. The frozen outputs are kept as they are; the corrected labels are in the
separate presentation layer `results/presentation/v1/` (see `docs/errata.md`, E2).

## 3. Sensitivity, horizon and stress analyses (exploratory, unadjusted 95% CIs)

All effects are on the primary metric, in pp, with the same 200 environments (common random
numbers). Sign changes and differences are described only **between the tested levels**. No
tipping point is estimated. The original `sensitivity.png` lacks level labels; the labelled
version is `results/presentation/v1/sensitivity_labelled.png` (`docs/errata.md`, E1).

| Factor: level | Reservation | Hub | Interaction |
|---|---|---|---|
| **reference** (98.333%) | −2.74 [−3.05, −2.44] | +4.86 [+4.48, +5.26] | −1.59 [−1.88, −1.31] |
| forecast error 0× | −1.28 [−1.44, −1.12] | +4.90 [+4.56, +5.26] | −1.51 [−1.72, −1.30] |
| forecast error 0.5× | −1.72 [−1.93, −1.52] | +4.98 [+4.64, +5.32] | −1.60 [−1.81, −1.39] |
| forecast error 2× | −4.70 [−5.05, −4.35] | +4.85 [+4.53, +5.18] | −1.78 [−2.04, −1.52] |
| hub capacity 0× | −1.94 [−2.19, −1.70] | 0.00 (by construction) | 0.00 (by construction) |
| hub capacity 0.5× | −2.58 [−2.84, −2.33] | +3.87 [+3.62, +4.13] | −1.28 [−1.48, −1.07] |
| hub capacity 2× | −2.80 [−3.05, −2.55] | +5.15 [+4.83, +5.47] | −1.71 [−1.95, −1.47] |
| hub cost 0.5× | −3.25 [−3.52, −2.98] | +8.50 [+8.05, +8.97] | −2.60 [−2.91, −2.31] |
| hub cost 2× | −2.16 [−2.41, −1.92] | +1.16 [+1.00, +1.32] | −0.44 [−0.60, −0.29] |
| hub cost 4× | −1.96 [−2.20, −1.72] | +0.03 [+0.01, +0.05] | −0.03 [−0.06, −0.01] |
| supply/demand 0.5 | −1.46 [−1.60, −1.32] | +2.94 [+2.75, +3.13] | −0.77 [−0.89, −0.66] |
| supply/demand 0.75 | −2.24 [−2.46, −2.04] | +4.03 [+3.79, +4.27] | −1.26 [−1.46, −1.07] |
| supply/demand 1.25 | −2.96 [−3.23, −2.68] | +5.11 [+4.74, +5.49] | −1.73 [−2.01, −1.47] |
| supply/demand 1.5 | −3.17 [−3.46, −2.88] | +5.33 [+4.92, +5.76] | −1.75 [−2.04, −1.48] |
| on-site storage 2 wk | −2.61 [−2.86, −2.37] | +6.43 [+6.02, +6.85] | −1.74 [−1.98, −1.51] |
| on-site storage 8 wk | −3.83 [−4.13, −3.52] | +3.12 [+2.88, +3.37] | −1.09 [−1.32, −0.86] |
| D_max 25 km | −0.70 [−0.83, −0.56] | +5.28 [+4.86, +5.71] | −0.53 [−0.69, −0.38] |
| D_max 75 km | −3.21 [−3.48, −2.95] | +2.83 [+2.59, +3.09] | −1.33 [−1.55, −1.12] |
| quality error 0 | −2.52 [−2.76, −2.29] | +4.86 [+4.55, +5.18] | −1.56 [−1.79, −1.34] |
| quality error 0.30 | −2.88 [−3.13, −2.63] | +4.82 [+4.51, +5.14] | −1.51 [−1.76, −1.28] |
| priority EDF | −2.96 [−3.22, −2.71] | +4.78 [+4.47, +5.09] | −1.50 [−1.73, −1.28] |
| hub rule strict | −2.51 [−2.77, −2.26] | +3.41 [+3.15, +3.68] | −1.14 [−1.35, −0.94] |
| unstructured environment | −1.98 [−2.18, −1.78] | +3.48 [+3.18, +3.80] | −1.04 [−1.22, −0.87] |
| reservation horizon 2 wk | −2.43 [−2.66, −2.20] | +5.13 [+4.80, +5.46] | −1.06 [−1.29, −0.85] |
| reservation horizon 4 wk | −2.44 [−2.68, −2.20] | +4.92 [+4.60, +5.23] | −1.48 [−1.72, −1.25] |
| reservation horizon 6 wk | −2.76 [−3.01, −2.51] | +4.86 [+4.55, +5.18] | −1.59 [−1.83, −1.36] |
| stress: 2× forecast error + 0.5× hub capacity | −4.50 [−4.84, −4.16] | +3.83 [+3.58, +4.10] | −1.38 [−1.61, −1.15] |
| stress: 4× hub cost + supply/demand 0.5 | −1.08 [−1.22, −0.95] | +0.01 [+0.01, +0.02] | −0.01 [−0.02, 0.00] |
| stress: demand ×2 in eval. weeks 20–31 + mean delay 3 wk | −5.60 [−5.98, −5.22] | +4.28 [+4.01, +4.55] | −1.85 [−2.10, −1.59] |

PC1/PC2 scenario contrasts are in `effects.csv`. They are not repeated here because they serve the
pattern checks (§6).

**What is robust across the tested levels**

- **Reservation is negative at every tested level of every factor** (39 of 39 scenarios). Its
  magnitude varies from −0.70 pp (D_max 25 km) to −5.60 pp (shock + delay stress). No tested
  condition produced a positive reservation effect.
- **The hub effect is positive wherever hubs exist.** It is practically zero at hub cost 4×
  (+0.03 pp) and in the cost-scarcity stress test (+0.01 pp). It is largest at hub cost 0.5×
  (+8.5 pp).
- **The interaction is negative or practically zero everywhere.** There is no tested condition
  with complementarity.

**Notable gradients** (descriptive, between the tested levels only)

- *Forecast error.* The reservation penalty grows with forecast error: −1.28 (0×), −1.72 (0.5×),
  −2.74 (1×) and −4.70 pp (2×). **The reservation effect is negative even with zero forecast
  error.** Its harm in this model is therefore not only a forecast-accuracy problem. The forecast
  sweep is *bundled*: it scales the quantity-error σ and the mean supply delay together, so the two
  channels cannot be separated in this run. Grade misclassification (probability 0.15) is **not**
  removed at 0×; it is varied separately (errata E4).
- *Hub cost.* Higher hub cost removes the hub benefit, because hub lots carry their accumulated
  cost and are rejected by requests' cost caps. The hub *routing* rule is cost-blind: material is
  still sent to hubs. At 4× cost the unattributed hub cost is about 79,000 EUR per environment for
  P2 (§4), for a fulfilment gain of 0.03 pp. This is a property of the frozen P2 rule worth
  revisiting; the model was not changed.
- *Supply/demand.* Both effects grow as supply becomes relatively more plentiful (0.5 → 1.5).
- *D_max.* A short 25 km radius shrinks the reservation penalty to −0.70 pp, which is below the
  1 pp threshold. A 75 km radius roughly halves the hub benefit (+2.83 pp).
- *On-site storage.* Longer on-site storage (8 weeks) reduces the hub benefit (+3.12 pp) and
  deepens the reservation penalty (−3.83 pp).

**Reservation horizon** (owner decision 4; does the horizon bind?). Compared with the unrestricted
reference, environment by environment:

| Horizon | P1 environments changed | P1 mean change vs unrestricted | P3 environments changed | P3 mean change |
|---|---|---|---|---|
| 2 weeks | 199 / 200 | +0.05 pp | 198 / 200 | +0.58 pp |
| 4 weeks | 172 / 200 | +0.25 pp | 180 / 200 | +0.35 pp |
| 6 weeks | 47 / 200 | −0.02 pp | 51 / 200 | −0.02 pp |

All three horizons bind in at least some environments. The 6-week horizon binds in about a
quarter of them, but its average effect is negligible. Limiting the horizon makes the reservation
effect slightly less negative (−2.43 to −2.76 pp). It does not make the effect non-negative at any
tested horizon.

**Stress scenarios.** The demand shock with longer delays produced the largest reservation penalty
(−5.60 pp). Doubled forecast error with halved hub capacity gave −4.50 pp, with the hub benefit
reduced to +3.83 pp. The cost-scarcity stress scenario eliminated the hub benefit (+0.01 pp).

### Interpretation categories across all 117 scenario × contrast estimates

| Category | Count |
|---|---|
| negative, exceeds 1 pp | 65 |
| negative, size relative to 1 pp unclear (CI straddles −1 pp) | 6 |
| negative, smaller than 1 pp | 5 |
| no clear direction; small (CI within ±1 pp; not formal equivalence) | 3 (two are hub capacity 0×, where the value is zero by construction) |
| positive, exceeds 1 pp | 35 |
| positive, size relative to 1 pp unclear | 1 (hub cost 2×, hub) |
| positive, smaller than 1 pp | 2 |

None of these are equivalence claims.

## 4. Cost comparisons (three perspectives, synthetic EUR, means per environment)

| Perspective | P0 | P1 | P2 | P3 |
|---|---|---|---|---|
| Cohort cost (attributable to cohort requests, incl. drain) | 14,064 | 13,498 | 17,684 | 15,578 |
| Cohort cost per delivered tonne | 9.78 | 9.79 | 11.00 | 10.38 |
| System cost in the evaluation window (by ship week) | 14,019 | 13,484 | 38,145 | 37,715 |
| Whole-run (horizon) cost | 23,046 | 22,137 | 61,301 | 60,686 |
| Unattributed hub cost, whole run | 0 | 0 | 32,496 | 35,238 |
| – of which for material later **discarded** from hubs | 0 | 0 | 28,175 | 30,754 |
| – of which hub stock still held at **end of run** | 0 | 0 | 4,320 | 4,484 |
| Cohort tonne-km | 42,519 | 40,810 | 52,807 | 47,063 |
| Cohort illustrative CO₂e (kg, hypothetical factor) | 4,252 | 4,081 | 5,281 | 4,706 |

- **Cohort cost alone understates the cost of hubs.** For P2, cohort cost is +26% over P0, but
  the window system cost is 2.7 times P0's. Most hub spending (≈87% of unattributed hub cost) goes
  on material that is moved to a hub, stored and then discarded without serving any request. No
  arbitrary allocation of this cost to requests was made, as the owner decided.
- Reservation (P1) slightly lowers cohort cost and tonne-km. It also delivers less.
- Hubs buy about +5 pp fulfilment for about +24,000 EUR per environment in window system cost in
  the reference scenario. Whether that trade-off is worthwhile is a value judgement the synthetic
  model cannot settle. Plot: `cost_reuse_tradeoff.png`.
- Across scenarios, unattributed hub cost for P2 ranges from about 17,700 EUR (supply/demand 0.5)
  to about 79,200 EUR (hub cost 4×), where the fulfilment gain is near zero.

## 5. Fairness and lock-in (exploratory, descriptive)

Small contractors make up about one third of requests: on average 27.3 small vs 55.4 large
requests per environment. Every one of the 200 environments had both groups, so the group metrics
are defined in all 200.

| Reference | P0 | P1 | P2 | P3 |
|---|---|---|---|---|
| Small: fulfilment share (qty) | 0.545 | 0.525 | 0.601 | 0.560 |
| Large: fulfilment share (qty) | 0.456 | 0.437 | 0.514 | 0.479 |
| Signed disparity small − large (pp) | +8.85 | +8.75 | +8.73 | +8.06 |
| Absolute disparity (pp, mean of per-env absolute values) | 14.2 | 14.3 | 13.7 | 13.7 |
| Small: reservation cancellation share | – | 0.175 | – | 0.174 |
| Large: reservation cancellation share | – | 0.197 | – | 0.196 |
| Small / large: lock-in request share | 0 / 0 | 0.017 / 0.028 | 0 / 0 | 0.015 / 0.024 |
| Lock-in requests (with unmet demand) | 0 | 2.08 (1.97) | 0 | 1.80 (1.68) |
| Binding lock-in events | 0 | 2.96 | 0 | 2.51 |
| "Reserved elsewhere but independently infeasible" events | 0 | 69.9 | 0 | 68.8 |

- In this model, small contractors have *higher* quantity fulfilment than large ones, by about
  9 pp, under every policy. This probably reflects their smaller requested quantities, but that is
  confounded by design. The stratified table (`fairness_stratified.csv`, category × quantity
  band × size group) shows fulfilment falling in the high-quantity band for both groups. Small
  contractors are rare in that band (57–75 requests in total over 200 environments per cell), so
  it does not separate the size effect from the quantity effect.
- **The policy contrasts on the signed disparity are inconclusive.** All three 95% CIs include
  zero and extend beyond ±1 pp. The data neither show that the policies change the disparity nor
  rule out a change of about 1 pp.
- **Lock-in is rare but real.** About 2 requests per environment under P1 had material reserved
  for another request when they could otherwise have used it, and almost all of them ended with
  unmet demand. Most cases where material was reserved elsewhere (≈70 per environment) would have
  been infeasible anyway, because of distance, timing, quality or cost. Lock-in therefore explains
  only a small part of the −2.7 pp reservation effect. The cancellation pattern below suggests that
  timing failures of reserved material matter more. That is a plausible reading, not an
  established mechanism, and announcement-stage blocking is not measured.
- **Reservation cancellations** (reference, share of reserved tonnes; P1 and P3 almost identical):
  - timing 7.8%;
  - quantity shortfall 5.3%;
  - deadline 4.3%;
  - quality 2.1%;
  - total ≈ 19.5%.

## 6. Pattern checks vs Yu et al. (2024): exploratory, not validation

The rules are in protocol §11. **The PC1 rule was formulated after the development results were
seen.** The checks are paired differences between adjacent levels, with 95% CIs, for P2 and P3.

**PC1: longer hub sojourn should not lower fulfilment. NOT consistent at finite capacity**
(fulfilment share, pp):

| Step | P2 | P3 | P2, unlimited capacity | P3, unlimited capacity |
|---|---|---|---|---|
| 6 → 12 weeks | +0.69 [+0.50, +0.89] | +0.54 [+0.40, +0.69] | +0.99 [+0.83, +1.16] | +0.75 [+0.63, +0.88] |
| 12 → 18 weeks | **−0.29** [−0.42, −0.17] | **−0.23** [−0.33, −0.14] | +0.10 [+0.06, +0.16] | +0.09 [+0.06, +0.13] |
| 18 → 24 weeks | **−0.47** [−0.59, −0.36] | **−0.45** [−0.58, −0.32] | 0.00 [0.00, +0.01] | 0.00 [0.00, 0.00] |

Full-fill share shows the same pattern. With unlimited hub capacity, no step is lower, so PC1 is
consistent there. The disagreement with the literature pattern therefore appears only with
capacitated hubs. Inventory congestion (older stock occupying capacity) is a *plausible*
explanation supported by this comparison; it is not an established mechanism. The final 12 → 18
step for P2 (−0.29 pp) is smaller than in the development pilot (−0.58 pp), but its direction is
the same.

**PC2: more hubs at fixed total capacity should not be uniformly better, and location should
matter. Consistent:**

| Comparison (600 t total) | P2 | P3 |
|---|---|---|
| 2 hubs → 1 central hub | −1.12 [−1.36, −0.88] lower | −0.78 [−0.99, −0.58] lower |
| 2 hubs → 4 hubs | −0.01 [−0.32, +0.31] no clear difference | +0.06 [−0.19, +0.32] no clear difference |
| 2 hubs → 2 outer hubs | −1.34 [−1.59, −1.09] lower | −0.89 [−1.10, −0.68] lower |
| 1 hub → 4 hubs | +1.11 [+0.76, +1.47] higher | +0.84 [+0.54, +1.15] higher |

More hubs are not uniformly better (2 → 4 shows no clear difference), and location matters.

The model was not modified to reproduce published findings. These checks are pattern-level
diagnostics; they are not validation.

## 7. Limitations

1. **Synthetic data only, and empirical validation not performed.** No industry data and no
   stakeholder consultation were used. Effect sizes describe this model, not reality.
2. **Policy scope.** P1 reserves direct site-to-site only, using announced information. P3 is P1
   plus P2 without hub-mediated reservations, so it is not integrated coordination. The negative
   reservation and interaction effects may depend on these design choices: latest-first
   cancellation, immediate reopening, and the cost-blind last-shippable-week routing. Other
   reservation designs (for example, reserving hub stock or earlier routing) were not tested.
3. **The warm-up of 24 weeks is an approximation.** Hub inventory reached about 79–84% of its
   evaluation mean in the long-storage scenarios (protocol §3), so early cohort requests there face
   slightly emptier hubs.
4. **Bundled forecast sweep.** Quantity error and supply delay were varied together; grade
   misclassification stayed at 0.15 throughout that sweep.
5. **Lock-in excludes announcement-stage blocking.** The fairness strata are confounded by request
   size. Fairness results are descriptive only, and the group sizes are small in high-quantity
   bands.
6. **Pattern checks.** The PC1 rule is post hoc, and the development estimates were seen by the AI
   before the freeze. PC results are not confirmatory.
7. **Labelling flaw.** The automatic 1 pp label is meaningless for the EUR and tonne-km rows (§2).
   The y-axis level labels are missing in `sensitivity.png`. Both flaws are in the frozen analysis
   code and were not changed after the run; corrected presentations are in
   `results/presentation/v1/` (`docs/errata.md`).
8. **Exploratory multiplicity.** About 114 exploratory estimates use unadjusted 95% CIs. Some
   intervals that exclude zero would be expected by chance even if no real effect existed.
9. **Remote tag not created** (proxy refusal). The frozen identity is the commit hash e908ec4,
   which is on the remote branch.
10. **CO₂e figures are hypothetical** (a tonne-km × illustrative factor) and are not an emissions
    assessment.

Milestones 4 and 5 have not been started; they wait for the owner's review of these results.
