# Experiment protocol (Milestone 3)

**Status: FROZEN** (protocol-v1). The owner approved it conditionally on 2026-12-13; the
pre-freeze conditions are documented in §14.

- Machine-readable twin: `configs/final_protocol.json`. It lists the seeds, the scenarios with
  their configuration hashes, the policies, the bootstrap settings and the practical threshold.
- The final runner and the final analysis refuse to run unless all of these hold
  (`experiments.check_final_allowed`, `analysis.check_final_analysis`, tested):
  - this file says FROZEN and the spec is frozen;
  - `HEAD` **is exactly** the commit tagged `protocol-v1` (a descendant commit is refused);
  - the tracked tree is clean;
  - the seeds, scenarios and configuration hashes equal the spec;
  - no final run of that commit exists yet;
  - `--confirm-final` is given.

The methodological requirements are the owner's. The concrete values and procedures are
AI-assisted recommendations reviewed and approved by the owner (see `owner_contributions.md`).
All data are SYNTHETIC. Empirical validation: NOT PERFORMED.

---

## 1. Families of analysis
| Family | Content | Inference |
|---|---|---|
| **Confirmatory** | 3 factorial contrasts (reservation, hub, interaction) on the primary outcome, **reference scenario only** | Individual 98.333% paired-bootstrap CIs, giving Bonferroni simultaneous coverage of at least about 95% |
| Exploratory | All sensitivity, horizon and stress scenarios; secondary metrics; fairness; pattern checks | Unadjusted 95% CIs, labelled exploratory |

## 2. Model and policies
- Code: the commit tagged `protocol-v1`. Dependencies: `requirements.lock` (its SHA-256 is in
  every manifest).
- P0–P3 as in `model_design.md`, with the owner-accepted choices: direct-only reservation,
  last-shippable-week hub routing, latest-reservation-first cancellation, immediate re-opening
  of cancelled demand, and reservations as labels.
- **P3 does not implement hub-mediated reservations.** Its results are not evidence about fully
  integrated reservation and hub coordination. Earlier hub routing is not implemented, so it is
  a possible future sensitivity analysis.

## 3. Horizon, cohort and boundaries
| Phase | Weeks | Role |
|---|---|---|
| Warm-up | 0–23 (**24 weeks**, owner decision) | System fills; nothing counted |
| Evaluation | 24–75 (52 weeks) | Requests posted here form the **cohort** |
| Drain | 76–92 (17 weeks at defaults; longer if sojourns are longer) | Cohort requests finish; drain = max(max lead + max window + 1, on-site + hub sojourn) + 1 |

- The primary metric counts every cohort request, including deliveries made in the drain. No
  phase resets any stock.
- **Warm-up check** (development seeds 1–50, mean hub inventory):

  | Scenario | Policy | Week 12 | Week 24 | Evaluation mean | Week 24 ÷ evaluation mean | First week ≥ 90% |
  |---|---|---|---|---|---|---|
  | Reference | P2 | 108 t | 269 t | 293 t | 0.92 | 24 |
  | Reference | P3 | 120 t | 283 t | 304 t | 0.93 | 23 |
  | On-site 8 weeks | P2 / P3 | 35 / 40 t | 193 / 226 t | 245 / 268 t | 0.79 / 0.84 | 31 / 27 |
  | Hub sojourn 24 (PC1) | P2 / P3 | 108 / 120 t | 343 / 375 t | 431 / 450 t | 0.80 / 0.83 | 27 / 26 |
  | Hub cost 0.5× | P2 / P3 | | | | 0.86 / 0.90 | 27 / 24 |
  | Others checked (hub capacity 2×, supply/demand 0.5 and 1.5, stress forecast + capacity) | P2 / P3 | | | | 0.90–1.01 | 20–25 |

  24 weeks reasonably removes the start-up transient in the reference scenario. **It is a
  practical approximation, not proof of steady-state convergence in every sensitivity
  scenario.** In the long-storage scenarios, early cohort requests still face hubs that are
  filling up, which slightly favours lower hub effects there.
- **Supply/demand ratio (fixed before freezing).** The generator previously scaled construction
  projects by the ratio of project *arrival rates*. Because large contractors receive more
  projects and request 1.4× the mean, expected demand is 113.3 t per project against 100 t of
  supply, so "1.0" actually meant 0.88 in tonnes. Construction rates are now scaled by the
  expected tonnes per project, so the setting equals expected supply tonnes ÷ expected demand
  tonnes. Tested: pooled over 40 seeds, realised ratios match 0.5, 1.0 and 1.5 within 5%.
- **Costs: three perspectives, never mixed, never allocated arbitrarily** (owner decision):
  - `sys_*`: full **system-level cost in the fixed evaluation window** (all movements shipped
    and storage charged in weeks 24–75);
  - `cohort_*`: **attributable to cohort deliveries**, including drain activity. For hub
    tonnes this includes their pro-rata share of the inbound leg and the storage they accrued.
    It is used for cohort efficiency (cost per delivered tonne);
  - `unattributed_hub_*`: **whole-run hub costs no request received**, split into
    `unattributed_hub_discarded_*` (tonnes later discarded at a hub) and
    `unattributed_hub_end_of_run_*` (tonnes still at, or travelling to, a hub when the run
    ends).

  Identities (tested on every run): attributed + unattributed = whole-run total, and discarded
  + end-of-run = unattributed. **Cohort-attributable cost is not the full cost of operating the
  hub system.** The cost–reuse figure therefore shows system cost and unattributed hub cost next
  to cohort efficiency.

## 4. Outcomes
- **Primary:** `fulfilment_share_qty` = cohort delivered tonnes ÷ cohort requested tonnes.
- **Secondary (exploratory, unadjusted 95%, reference):** request-level mean fulfilment,
  full-fill share, discard share, cohort cost per delivered tonne, cohort tonne-km, signed
  small−large disparity.
- **Descriptive:** failure rate, waiting time, all cost perspectives, illustrative CO₂e (two
  hypothetical factors, never summed), hub utilisation, reservation volumes, cancellation
  reasons, lock-in, runtime.
- **Zero demand:** an environment with an undefined primary outcome for any policy is excluded
  as a whole and listed in `exclusions.csv`. In development the cohort had at least 29 requests
  in every scenario.
- **Missing group:** group ratios are NaN, and the number of environments with a defined value
  is reported next to each group mean; no imputation. The minimum group size in development was
  4 small-contractor requests in some scenario environment.
- **Failures:** recorded with tracebacks in `failures.csv`. The whole environment is excluded
  and **not replaced**. If any final environment fails, the failures are investigated and
  reported, including whether exclusion could bias the comparison (e.g. if failures concentrate
  in particular scenarios or seeds). A modified experiment is never re-run under the same frozen
  identity: the runner refuses a second final run of the frozen commit.

## 5. Randomness
Keyed streams `SeedSequence(seed, spawn_key=(stream, week[, project]))` and inverse-CDF
transforms. Verified properties (tests):
1. identical exogenous events for all policies;
2. no feedback from decisions to exogenous inputs;
3. a longer horizon preserves earlier events;
4. policy-side parameters leave events unchanged;
5. common random numbers across forecast and quality error levels and demand changes.

Fingerprints and configuration hashes are in every manifest and result row. The seed-1
difference between Milestones 1 and 2 is not an estimate of stochastic variability.

The **forecast-error sweep scales quantity uncertainty and mean supply delay together**, so its
results concern this bundled change, not the isolated effect of either component.

## 6. Seeds
| Use | Seeds |
|---|---|
| Development (planning and verification only) | 1–50 |
| **Final evaluation** | **10001–10200**, the same seeds in every scenario |
| Bootstrap | 5 000 001 |

## 7. Replication count
Rule (owner): at least 200 and at most 1000 paired environments. The target is a 98.333% CI
half-width of 0.01. n = max over the three contrasts of ⌈(2.394 · s / 0.01)²⌉, where s is the
**one-sided 90% chi-square upper confidence bound** of the pilot SD. This is a conservative
planning approximation that assumes roughly normal contrast values; it does not guarantee final
interval width or coverage.

Re-estimated pilot (seeds 1–50, warm-up 24, corrected supply/demand ratio; run
`dev-pilot-w24-20261213T010610Z-7d38bdb`):

| Contrast | Pilot SD | 90% upper SD | n (point) | n (upper) |
|---|---|---|---|---|
| Reservation | 0.0165 | 0.0190 | 16 | 21 |
| Hub | 0.0294 | 0.0339 | 50 | 66 |
| Interaction | 0.0182 | 0.0210 | 19 | 26 |

**The maximum required is 66 ≤ 200, so the rule gives n = 200** (seeds 10001–10200). The
expected half-width for the hub contrast is about 2.394 × 0.034 / √200 ≈ 0.6 pp. n is not
changed after final outcomes are seen.

Runtime: 0.17 s per environment on average (max scenario mean 0.25 s). The final run is 39
scenarios × 200 = 7,800 environments, about 23 CPU-minutes. The budget cap is 4 CPU-hours.

## 8. Primary statistical analysis
- Per environment: R = ((P1−P0)+(P3−P2))/2, H = ((P2−P0)+(P3−P1))/2, I = P3−P2−P1+P0.
- Mean over valid environments. Paired percentile bootstrap: 20,000 resamples of whole
  environments, with the same draw for all three contrasts, seed 5 000 001. Individual 98.333%
  CIs, giving Bonferroni simultaneous coverage of at least about 95%.
- Reported: estimate (pp), adjusted CI, SD, share of environments positive or negative, effect
  histograms, n valid / excluded.
- **Practical threshold (owner decision):** 1 percentage point. This is a provisional synthetic
  interpretation threshold, not an industry threshold. Each CI is classified relative to 0 and
  ±1 pp:
  - positive/negative, exceeding the threshold;
  - positive/negative, smaller than the threshold;
  - positive/negative, size relative to the threshold unclear;
  - no clear direction and small (CI within ±1 pp; **not** formal equivalence: no equivalence
    test was predefined);
  - inconclusive.

  Significance is not practical importance.
- **Coverage verification:**
  - a unit test with *nominal 90%* intervals on skewed data (exponential, n = 60) gives about
    90% coverage;
  - a unit test at the *confirmatory 98.333%* level on normal data with n = 200 gives coverage
    ≥ 0.95 over 200 datasets;
  - a pre-freeze simulation used the pilot contrast distribution as the population (1,000
    datasets of n = 200, 2,000 resamples each). Coverage was 0.983 / 0.985 / 0.982 per contrast
    and 0.958 simultaneous (Monte Carlo SE ≈ 0.004). No shortfall was found.

## 9. Sensitivity analysis (exploratory)
One-factor sweeps plus three combined stress scenarios; the same 200 seeds throughout.

| Factor | Levels (reference first) | Absolute values |
|---|---|---|
| Forecast error (**bundled**: quantity σ and mean delay) | 1×, 0×, 0.5×, 2× | σ 0.2 / 0 / 0.1 / 0.4; delay 1 / 0 / 0.5 / 2 weeks |
| Hub capacity per hub | 1×, 0×, 0.5×, 2× | 300 / 0 / 150 / 600 t |
| Hub handling and storage cost | 1×, 0.5×, 2×, 4× | handling in/out 1 / 0.5 / 2 / 4 €/t; storage 0.5 / 0.25 / 1 / 2 €/t·week |
| Supply/demand ratio (expected tonnes) | 1.0, 0.5, 0.75, 1.25, 1.5 | |
| On-site storage (hub sojourn fixed at 12) | 4, 2, 8 weeks | |
| D_max | 50, 25, 75 km | |
| Quality announcement error | 0.15, 0, 0.30 | |
| Priority | FIFO, EDF | |
| Hub rule | relaxed, strict | |
| Environment structure | structured, unstructured | |
| **Reservation horizon** | unrestricted, 2, 4, 6 weeks | |

**Reservation horizon definition.** In week t, an announced, unreleased batch may be reserved
only if the earliest ship week the coordinator believes feasible is ≤ t + H. That belief uses
only announced information: believed release max(t, expected week), the request window and
transport time. Reserved material must therefore be expected to leave the site within H weeks.
Released material is never reserved.

In development, H = 6 changed P1 in 21 of 50 environments and P3 in 19 (H = 2: 46 and 50;
H = 4: 44 and 47), so H = 6 is binding. The former level 8 was not (identical to unrestricted on
all 50 seeds before the change). No levels are added after the final results.

**Stress scenarios** (approved):
1. 2× forecast error and 0.5× hub capacity.
2. Construction rate ×2 in **evaluation weeks 20–31** (absolute weeks 44–55, defined relative
   to the evaluation start; tested) and mean supply delay 3 weeks.
3. 4× hub costs and supply/demand 0.5.

Sign changes are reported as "observed between tested levels", never as exact tipping points.

## 10. Fairness and lock-in (exploratory, descriptive)
- Per group (small / large), with n:
  - quantity-weighted and mean request-level fulfilment;
  - failure rate and waiting time;
  - cancellation share and lock-in share;
  - signed and absolute disparities.
- **Lock-in:** after matching, released material reserved for other requests is assessed for
  each request with unmet need:
  - **binding** if the reserved material would otherwise be feasible;
  - **independently infeasible** otherwise, counted by reason.

  Blocking at the announcement stage is not counted. Blocked tonne-weeks are an upper bound.
- **Comparable profiles:** category × relative-quantity band (< 0.75, 0.75–1.25, ≥ 1.25 of the
  category mean), pooled, with n. Strata overlap only partly because size determines quantity by
  design.
- Aggregate efficiency and stakeholder outcomes are reported separately. Size-neutral rules do
  not guarantee fair outcomes, and equal rates are not proof of fairness.

## 11. Pattern checks vs Yu et al. (2024): exploratory diagnostics, not validation
PC1 and PC2 are **exploratory pattern-level diagnostics, not independent or confirmatory
validation tests**. **The PC1 operational rule below was formulated after the development
pattern checks had been observed.**
- Rule: for P2 and P3, paired differences between adjacent levels on fulfilment and full-fill
  share, with 95% bootstrap CIs.
  - **PC1** is consistent if no step to a longer hub sojourn is "lower" (CI entirely below 0).
    It is also run with unlimited capacity as a diagnostic.
  - **PC2** is consistent if more hubs at fixed total capacity (600 t) are not uniformly higher
    and location changes outcomes.
- Development, seeds 1–50, in both the warm-up-12 runs and the revised pilot (warm-up 24,
  corrected ratio):
  - **PC1** not consistent at finite capacity. In the revised pilot, P2 12 → 18 weeks was
    −0.58 pp (CI −0.88 to −0.31) and 18 → 24 weeks −0.56 pp.
  - With unlimited capacity, PC1 is consistent (all steps ≥ 0).
  - **PC2** consistent: one central hub is lower than two; four hubs show no clear difference
    from two. **Inventory
  congestion (older stock crowding out fresher material at capacity-limited hubs) is a
  plausible explanation supported by the unlimited-capacity comparison. It is not a
  conclusively established mechanism.**
- The final run reports all PC outcomes, including disagreements with the literature. The model
  is not modified to reproduce published findings.

## 12. Outputs
- `experiment --stage final --label final --confirm-final` (seeds and scenarios come from the
  spec) → `results/final/<run_id>/`.
- `analyse` → `<run_id>__analysis/`: tables, plots and summary.
- Files are read-only and never overwritten. Development (`results/dev/`) and final
  (`results/final/`) outputs are kept separate.

## 13. Development history and known protocol changes (preserved)
1. Draft protocol, warm-up 12: development runs `dev-all-20261212T172546Z-b630f15`, its repeat,
   and the PC1 diagnostic `dev-pc1-diagnostic-20261212T173007Z-500e443` (kept unchanged).
2. Before those, a shakedown run on **uncommitted** code was discarded (moved out of the
   repository). Two analysis folders were regenerated before any commit: one was incomplete
   after an analysis crash on a run without the reference scenario; the other predated the
   pattern-check code and a plot-layout fix.
3. Owner decisions of 2026-12-13 led to these changes:
   - warm-up 24;
   - horizon 8 → 6;
   - split of unattributed hub costs;
   - the 1 pp threshold;
   - stricter final guards.

   The supply/demand ratio fix was found while verifying a 2026-12-13 condition.
4. Revised pilot: `dev-pilot-w24-20261213T010610Z-7d38bdb` (clean commit; all 39 scenarios; 0
   failures).
5. Development effect estimates exist in `results/dev/` as a by-product. They are not results,
   and no protocol choice was changed because of them. The AI has seen them.

## 14. Pre-freeze conditions (owner, 2026-12-13) and their status
| Condition | Status |
|---|---|
| Warm-up 24; trajectories checked for P2 and P3; documented as an approximation | ✓ §3 |
| n re-estimated on development seeds only; n = 200; seeds 10001–10200 | ✓ §7 |
| Upper-bound inflation documented as a planning approximation | ✓ §7 |
| Horizons 2/4/6/unrestricted | ✓ §9 |
| Storage 2/4/8 with hub 12; PC1 kept separately | ✓ §9, §11 |
| Stress scenarios; forecast bundling stated; shock relative to the evaluation window; ratio on expected tonnes | ✓ §9, §3 (ratio fixed) |
| PC rules exploratory; post-hoc formulation recorded; mechanism wording | ✓ §11 |
| Three cost perspectives; discarded vs end-of-run split; system cost shown with efficiency | ✓ §3 |
| 1 pp threshold; interpretation categories; no equivalence claim | ✓ §8 |
| Coverage-test clarification (nominal 90%) and 98.333% check | ✓ §8 |
| Full suite and remote CI before freezing | ✓ `progress.md` |
| Runner requires the exact frozen commit; spec equals runner arguments | ✓ §0, tested |
| Frozen manifest: configuration (hashes), seeds, lock, bootstrap, procedure | ✓ `configs/final_protocol.json` and manifests |

## 15. Limitations
- Synthetic parameters; no stakeholder input; empirical validation not performed.
- P3 is not integrated coordination. Earlier hub routing is not studied.
- The warm-up is an approximation (§3).
- The forecast sweep is bundled. Lock-in excludes announcement-stage blocking. Fairness strata
  are confounded by design.
- The PC1 rule is post hoc. The development estimates have been seen by the AI.
