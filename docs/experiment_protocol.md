# Experiment protocol (Milestone 3)

**Status: DRAFT, awaiting owner approval. Not frozen.**
No final evaluation seed (≥ 10001) has been run. The runner refuses the final stage until this
file says it is frozen, git tag `protocol-v1` exists in the checked-out history, the working
tree is clean and `--confirm-final` is given (`experiments.check_final_allowed`, tested).

The methodological requirements come from the owner's Milestone 2 review (2026-12-12). The
concrete values, definitions and procedures below are **AI-assisted proposals**. They become
owner decisions only after the owner has reviewed them; they will then be recorded in
`owner_contributions.md`. Items marked **[OWNER DECISION]** are open choices.

All data are SYNTHETIC. Empirical validation: NOT PERFORMED.

---

## 1. Purpose and families of analysis
| Family | Content | Inference |
|---|---|---|
| **Confirmatory** | The 3 factorial contrasts (reservation, hub, interaction) on the primary outcome, in the **reference scenario** only | Bonferroni-adjusted paired-bootstrap CIs (§8) |
| Exploratory | All sensitivity, reservation-horizon and stress scenarios; all secondary metrics; fairness analysis; pattern checks | Unadjusted 95% CIs, labelled exploratory |

No other confirmatory family is defined. Hypotheses H1–H3 are discussed against the confirmatory
estimates; the sensitivity results describe *conditions* (H3) and are exploratory.

## 2. Model version and policies
- Code: the commit tagged `protocol-v1` (to be created at freezing). Dependencies:
  `requirements.lock` (its SHA-256 is written to every manifest).
- Policies P0–P3 as in `model_design.md`, with the owner-accepted implementation choices:
  direct-only reservations, last-shippable-week hub routing, latest-reservation-first
  cancellation on quantity shortfalls, immediate re-opening of cancelled demand, and
  reservations as labels rather than physical stock.
- **P3 limitation (owner requirement):** P3 combines direct reservation with hub routing of
  *unreserved* material. It does **not** implement hub-mediated reservations: a hub lot cannot
  be reserved, and a reservation cannot route via a hub. P3 results are **not** evidence about
  fully integrated reservation and hub coordination.
- Earlier hub routing and limited reservation horizons are possible sensitivity analyses. The
  reservation horizon is included (§9); earlier routing is not implemented (open, §15).

## 3. Horizon, cohort and evaluation boundaries
| Phase | Weeks (default) | Role |
|---|---|---|
| Warm-up | 0–11 (12 weeks) **[OWNER DECISION: 24 proposed, see below]** | System fills up; no outcome counted |
| Evaluation | 12–63 (52 weeks) | Requests posted here form the **cohort** |
| Drain | 64–80 (17 weeks) | No new cohort members; cohort requests finish |

- The **primary metric** counts every cohort request posted in the evaluation window, including
  deliveries completed in the drain. Drain length = max(max post lead + max window + 1,
  on-site + hub sojourn) + 1. This guarantees every cohort request has closed by the end of
  the run (tested). Supply and demand keep arriving in all phases. Nothing is reset between
  phases.
- **Warm-up review (development finding).** Over seeds 1–50 under P3, the mean hub inventory is
  113 t at week 12, but only levels off at about 255–290 t from week 20–24 (on-site stock
  settles by about week 12–16). With a 12-week warm-up, early cohort requests therefore face
  partly empty hubs, which can bias the hub effect. **Proposal: warm-up 24 weeks** (evaluation
  and drain unchanged, total 93 weeks). The keyed random streams (§5) mean this shifts the
  window without regenerating earlier events. If the owner agrees, the development standard
  deviations are re-estimated with warm-up 24 before n is frozen (§7). The choice is based on
  the stock time series only, not on any effect estimate.
- **Costs and emissions** are reported from two perspectives (owner requirement), never mixed:
  - `sys_*`: **system-level, fixed operating window.** All movements with ship week in the
    evaluation window, plus hub storage charged in those weeks. It answers "what does operating
    the system for 52 weeks cost?". It is *not* matched to the cohort.
  - `cohort_*`: **attributable to the cohort, including drain activity.** These are the legs that
    deliver to cohort requests, whenever they happen. For hub-delivered tonnes, the cohort also
    carries its pro-rata share (tonnes delivered ÷ tonnes in the lot) of the inbound leg
    (transport, origin and inbound handling, tonne-km, vehicle-km) and exactly the storage those
    tonnes accrued. This is the perspective consistent with the primary metric, and it is used
    for cost-per-delivered-tonne and the cost–reuse trade-off.
  - `unattributed_hub_*`: **shared hub costs no request received.** These are the inbound legs and
    storage of tonnes later discarded at a hub or still there at the end. They are counted over
    the whole run, reported separately and **not allocated** to any request or cohort. The
    identity attributed(all requests) + unattributed = whole-run total is tested on every run.
    Expensive late deliveries are therefore never silently excluded.
  - Development runs show this matters: under hub policies the unattributed hub cost is large
    relative to the cohort-attributable cost. Any cost comparison must state which perspective
    it uses. **[OWNER DECISION]** whether to *additionally* report a "fully loaded" variant that
    allocates unattributed hub cost to the cohort (e.g. pro rata by hub-delivered tonnes). The
    proposal is no allocation: report it separately.

## 4. Outcomes
- **Primary:** `fulfilment_share_qty` = cohort delivered tonnes ÷ cohort requested tonnes.
- **Secondary (exploratory, unadjusted 95% CIs, reference scenario):** request-level mean
  fulfilment, full-fill share, discard share (supply cohort), cohort cost per delivered tonne,
  cohort tonne-km, signed small−large disparity. Also reported descriptively: allocation
  failure rate, waiting time per tonne, all cost perspectives, illustrative CO₂e (two
  hypothetical factors, tonne-km and vehicle-km, never summed), hub utilisation, reservation
  volumes and cancellation reasons, runtime.
- **Zero demand:** a ratio with a zero denominator is NaN. Demand is exogenous and identical for
  all four policies, so the primary outcome is either defined for all four or for none. An
  environment with an undefined primary outcome for any policy is **excluded as a whole** and
  listed in `exclusions.csv` with its reason. This never happened in development: the cohort
  had 69–125 requests in the reference scenario and at least 41 in the scarcest scenario.
- **Missing group:** a group with n = 0 has NaN group ratios and NaN disparities. That
  environment is excluded only from that group's averages, and the number of environments with
  a defined value is reported next to every group mean. No imputation. Minimum group size in
  development: 10 (small) and 28 (large) in the reference scenario; 7 (small) in the
  supply/demand 1.5 scenario.
- **Failures:** a run that raises an error is recorded in `failures.csv` with its traceback.
  All four policies of that environment are then excluded, and the count is reported. Failed
  environments are **not** replaced by extra seeds.

## 5. Randomness and scenario reproducibility
- **Keyed streams.** `SeedSequence(seed, spawn_key=(stream, week[, project]))` gives one stream
  per event type (demolition count, demolition project, construction count, construction
  project, cluster centres), week and project index. Each project draws a fixed-length vector of
  uniforms. Parameters act through inverse CDFs (Poisson counts, lognormal quantities, delays,
  grade errors).
- **Verified properties** (`tests/test_scenario_randomness.py`, `tests/test_invariants.py`):
  1. all four policies receive identical exogenous events for each seed and scenario (same
     SHA-256 fingerprint before and after every policy run);
  2. policy decisions cannot change exogenous inputs (the scenario is not mutated; the model
     works on copies);
  3. a longer horizon (longer drain from a longer hub sojourn, or a longer evaluation window)
     preserves every earlier project exactly (prefix fingerprint);
  4. policy-side parameters (D_max, transport, hub locations, capacity, costs, rule,
     reservation horizon, emission factors) leave the exogenous events unchanged;
  5. forecast-error scaling re-uses the same normal and uniform deviates (zero error gives
     actual = announced). Quality-error sets are nested. More demand or a demand shock adds
     projects without changing existing ones.
- Changing the supply/demand ratio, the demand shock, the forecast or quality error, on-site
  storage or the environment structure *does* change some exogenous events. That is the
  intended treatment, and the shared uniforms keep the comparison as close as possible.
- Every manifest records the configuration hash and the scenario fingerprint for each
  (scenario, seed). Every result row carries both.
- The seed-1 difference between Milestones 1 and 2 came from the old sequential generator and is
  **not** an estimate of stochastic variability.

## 6. Seeds
| Use | Seeds |
|---|---|
| Development (planning, verification, pattern-check development) | 1–50 (used) |
| Unit tests | 101–103 and hand-built scenarios |
| **Final evaluation** | 10001 … 10000 + n, **the same seeds in every scenario** (paired across scenarios as well as policies) |
| Bootstrap | fixed seed 5 000 001 (separate from all scenario seeds) |

## 7. Replication count
Rule (owner requirement): at least 200 paired environments per main scenario; n estimated from the
development standard deviations of the three primary contrasts; target 98.333% CI half-width ≈
0.01 (1 percentage point); maximum 1000.

Formula: n = ⌈(z · s / 0.01)²⌉, with z = Φ⁻¹(1 − 0.05/6) = 2.394. To allow for uncertainty in a
50-seed pilot SD, s is the **one-sided 90% upper confidence bound** of the pilot SD
(chi-square), not the point estimate. **[OWNER DECISION]** confirm this inflation.

Development estimates (seeds 1–50, reference scenario, warm-up 12):

| Contrast | Pilot SD | 90% upper SD | n needed (point SD) | n needed (upper SD) |
|---|---|---|---|---|
| Reservation | 0.0173 | 0.0200 | 18 | 23 |
| Hub | 0.0232 | 0.0268 | 31 | 42 |
| Interaction | 0.0175 | 0.0202 | 18 | 24 |

- The precision target needs at most 42 environments, so the **minimum of 200 binds: proposed
  n = 200** per scenario. The expected half-width is then about 2.394 × 0.0268 / √200 ≈ 0.0045
  (0.45 pp), within the target.
- **Computational budget:** about 0.14 s per environment (4 policies) on one core (mean over
  35 development scenarios; max mean 0.19 s). The final run with all 39 registered scenarios ×
  200 seeds is about 7,800 environments, roughly 18 CPU-minutes (about 5 minutes with 4
  workers). The documented budget cap is 4 CPU-hours, so n = 1000 (about 1.5 CPU-hours) would
  also fit.
- **[OWNER DECISION]** n = 200 (the rule) or a larger fixed n chosen *now*, e.g. 1000, given the
  low cost. Larger n narrows intervals but does not change what counts as practically
  important. n is frozen before any evaluation outcome is seen and is never adapted afterwards.
- If the owner adopts warm-up 24, the table is recomputed on seeds 1–50 before freezing.

## 8. Primary statistical analysis
- Per environment *i*: R_i = ((P1−P0)+(P3−P2))/2, H_i = ((P2−P0)+(P3−P1))/2,
  I_i = P3−P2−P1+P0, on fulfilment proportions.
- Estimates: the mean of each contrast over valid environments.
- CIs: paired percentile bootstrap, 20,000 resamples, seed 5 000 001. Each resample draws
  *environments* with replacement and applies the same draw to all three contrasts. Policies,
  requests and weeks are never resampled.
- Bonferroni over the 3 confirmatory contrasts: each interval at 1 − 0.05/3 = **98.333%**,
  for simultaneous coverage of at least about 95%. Exploratory intervals: unadjusted 95%.
- Reported for each contrast: point estimate (proportion and percentage points), adjusted CI,
  SD across environments, share of environments with a positive or negative effect, a histogram
  of paired effects, and n valid / excluded.
- Interpretation rules: statistical significance is not practical importance. An interval that
  includes zero is not evidence of equivalence. **[OWNER DECISION]** a smallest effect of
  practical interest (e.g. 1 pp) to frame the discussion; it changes no computation.
- Verified in `tests/test_analysis_experiments.py`:
  - contrasts against hand calculations (including toy 2: 0, +22.2 pp, 0);
  - exactly one row per policy per environment (duplicates are errors, missing rows exclude the
    environment);
  - joint resampling;
  - degenerate and reproducible intervals;
  - agreement with normal theory at large n;
  - about 90% coverage on skewed known distributions;
  - the 98.333% level;
  - the replication formula (z = 2.3940; s = 0.05 gives 144).

## 9. Sensitivity analysis (exploratory)
One-factor sweeps around the reference, plus three predeclared combined stress scenarios. No
full factorial. The same final seeds are used in every scenario. Absolute values follow from
the defaults in `config.py`:

| Factor | Levels (reference first) | Absolute values |
|---|---|---|
| Forecast error (quantity σ and mean delay, scaled together) | 1×, 0×, 0.5×, 2× | σ 0.2 / 0 / 0.1 / 0.4; delay 1 / 0 / 0.5 / 2 weeks |
| Hub capacity (per hub, 2 hubs) | 1×, 0×, 0.5×, 2× | 300 / 0 / 150 / 600 t |
| Hub handling and storage cost | 1×, 0.5×, 2×, 4× | in/out handling 1 / 0.5 / 2 / 4 €/t; storage 0.5 / 0.25 / 1 / 2 €/t·week |
| Expected supply/demand ratio | 1.0, 0.5, 0.75, 1.25, 1.5 | construction project rate 0.6 / ratio per week |
| Material storage duration **[OWNER DECISION: interpretation]** | baseline, short, long | on-site sojourn 4 / 2 / 8 weeks (hub sojourn 12 fixed; hub sojourn is varied in PC1) |
| D_max | 1×, 0.5×, 1.5× | 50 / 25 / 75 km |
| Quality announcement error | baseline, zero, elevated | misclassification probability 0.15 / 0 / 0.30 |
| Allocation priority | FIFO, EDF | |
| Hub routing | relaxed, strict | strict = nearest hub only, and a lot serves only requests whose nearest hub it is |
| Environment structure (D12) | structured, unstructured | ordering and clustering off |

**Reservation horizon (exploratory), H ∈ {2, 4, 8} weeks vs unrestricted.** Definition: in week
*t*, an announced, unreleased batch may be reserved for a request only if the earliest ship week
the coordinator *believes* feasible (from announced information: believed release max(t,
expected week), window, transport time) is ≤ t + H. In plain terms, reserved material must be
expected to leave the site within H weeks of being locked. Released material is never reserved,
so a short H also means a batch released before the horizon reaches the request's window is
left to reactive matching. P0 and P2 are unaffected by H (verified).
**Development finding:** with the default announcement lead of 6 weeks, H = 8 gave results
identical to the unrestricted policy on all 50 development seeds, so it is effectively
non-binding. **[OWNER DECISION]** keep {2, 4, 8} as specified, or replace 8 with 6.

**Combined stress scenarios** **[OWNER DECISION: confirm parameters]**:
1. High forecast error and limited storage capacity: 2× forecast error and 0.5× hub capacity.
2. Demand shock and delayed supply: construction project rate ×2 in evaluation weeks 20–31,
   and mean supply delay 3 weeks.
3. Expensive hub handling and low material availability: 4× hub costs and supply/demand 0.5.

Reporting: effect estimates with 95% CIs per level. Sign changes are reported as "observed
between tested levels X and Y", never as exact tipping points.

## 10. Responsible decision support and fairness (exploratory, descriptive)
- Per group (small / large contractors), with group n and the number of environments where the
  value is defined: quantity-weighted fulfilment, mean request-level fulfilment, allocation
  failure rate, waiting time per tonne, reservation cancellation share, lock-in share; signed
  (small − large) and absolute disparities.
- **Reservation lock-in** (diagnostic; no effect on decisions, tested). After reactive matching
  each week, for each open request with unmet need, released material reserved for *other*
  requests is assessed against every criterion for this request (category, inspected grade,
  distance, window, cost):
  - **binding** lock-in: the reserved material would otherwise have been feasible, so the
    reservation is the obstacle;
  - **independently infeasible**: quality, timing, distance or cost would block it anyway
    (counted by reason).

  Reported: binding events, affected cohort requests, those that end with unmet demand, and
  blocked tonne-weeks. The tonne-weeks are an upper bound, because a request can be blocked by
  several batches.
  Limitation: blocking at the *announcement* stage (supply reserved before release) is not
  counted as lock-in.
- **Comparable demand profiles:** group fulfilment within strata of category × relative quantity
  band (quantity ÷ category mean: < 0.75, 0.75–1.25, ≥ 1.25), pooled over environments, with n
  per stratum. Limitation: contractor size determines expected quantity by design (×0.6 and
  ×1.4), so strata overlap only partly and residual confounding remains.
- Aggregate efficiency and stakeholder outcomes are reported separately. Size-neutral rules do
  not guarantee fair outcomes, and equal fulfilment rates are not proof of fairness. The
  toy-example redistribution is a research question here, not an established finding.

## 11. Pattern-level checks against Yu et al. (2024) (plausibility, not validation)
Operational rule (proposed; **[OWNER DECISION]**): for the hub policies P2 and P3, compute
paired differences between adjacent levels with 95% bootstrap CIs on fulfilment and full-fill
share.
- PC1 is *consistent* if no step to a longer hub sojourn is classified "lower" (CI entirely
  below 0).
- PC2 is *consistent* if the more-hubs layouts (fixed total capacity 600 t) are not uniformly
  "higher" than fewer hubs, and the hub location changes outcomes (some CI excludes 0).

Development results (seeds 1–50; reported in full in
`results/dev/dev-all-*__analysis/pattern_checks.csv`):
- **PC1: not consistent at the default capacity.** 6 → 12 weeks raises fulfilment (P2
  +0.76 pp, CI 0.47 to 1.05). 12 → 18 lowers it (P2 −0.18 pp, CI −0.35 to −0.02) and 18 → 24
  lowers it (P2 −0.38 pp, CI −0.61 to −0.17). The pattern is similar for P3.
  - *Code review / diagnostic:* the same sweep with **unlimited** hub capacity (Yu et al.'s hubs
    have no capacity limit) is consistent with PC1 (all steps ≥ 0). With finite capacity, longer
    sojourn raises utilisation (0.41 → 0.59) and cuts the tonnes routed to hubs (1,399 →
    1,176 t): older stock crowds out fresher material.
  - The disagreement is therefore attributed to the declared deviation (capacitated hubs), not
    to a coding error. The model was **not** changed to agree.
- **PC2: consistent.** One central hub is lower than two hubs (P2 −1.65 pp). Four hubs show no
  clear difference from two (−0.25 pp, CI −0.85 to 0.34) but are higher than one hub. The outer
  locations lower fulfilment (−1.05 pp).
- In the final evaluation, PC1, the PC1 diagnostic and PC2 are re-run on the evaluation seeds and
  reported whatever they show.

## 12. Outputs, immutability and separation of stages
- `python -m circularmatch.cli experiment --stage dev|final --label L --seeds … --workers k`
  writes `results/<stage>/<label>-<UTC time>-<commit>/`, which must not exist yet. It contains:
  - `replications.csv.gz`: one row per environment × policy;
  - `requests.csv.gz`: request level, reference scenario;
  - `failures.csv`;
  - `manifest.json`: commit, dirty flag, lock and protocol SHA-256, package versions, seeds,
    configuration and its hash per scenario, fingerprints per environment, result-file
    SHA-256.

  Files are made read-only.
- `python -m circularmatch.cli analyse <run_dir>` writes a separate `<run_dir>__analysis/`
  (never overwritten) containing:
  - effects (confirmatory and exploratory), secondary effects, per-environment contrasts and
    exclusions;
  - policy table, fairness and stratified fairness, cancellation reasons, pattern checks and
    runtime;
  - plots: sensitivity, contrast distributions, cost–reuse trade-off, group fulfilment,
    cancellation reasons;
  - a summary that states the stage.
- Development runs (`results/dev/`) and final outputs (`results/final/`) are separate. The
  final stage is guarded (see the header).

## 13. Acceptance criteria before freezing
| # | Criterion | Status (2026-12-12) |
|---|---|---|
| 1 | Complete verification suite | ✓ see `progress.md` (exact count and CI run) |
| 2 | Analysis checked against hand-calculated contrasts | ✓ |
| 3 | Exactly one result per policy per environment | ✓ tested; development run: true for all 1,750 environments |
| 4 | Paired bootstrap and confidence levels verified | ✓ |
| 5 | Zero-demand and missing-group handling defined | ✓ §4 |
| 6 | Reproducible development runs | ✓ two independent runs (4 workers) identical except timing columns; same fingerprints |
| 7 | Frozen configuration, commit, dependency lock and seed manifest recorded | at freezing: manifest fields exist; tag `protocol-v1` pending |
| 8 | Protocol prepared, explicit owner approval requested | ✓ this draft; **approval pending** |

## 14. Freezing procedure (after approval)
1. Record the owner's decisions on every **[OWNER DECISION]** item in `owner_contributions.md`.
2. Apply them (e.g. warm-up). If any affects SDs, re-estimate n on seeds 1–50 and fix n.
3. Run the full test suite; confirm CI.
4. Set the status line to `Status: FROZEN`, fill in the final n and seed range, commit, create and
   push tag `protocol-v1`.
5. Only then run `experiment --stage final --seeds 10001-<10000+n> --confirm-final`, analyse,
   and report all results, including negative and inconclusive ones.

## 15. Limitations and unresolved issues
- Synthetic parameters; no stakeholder input; empirical validation not performed.
- P3 is not integrated reservation-and-hub coordination (§2).
- Earlier hub routing is not implemented. Reservation horizons are the only reservation
  variant.
- The warm-up proposal (24 weeks) is pending.
- Lock-in excludes announcement-stage blocking. Fairness strata are confounded by design.
- Development effect estimates exist in `results/dev/` as an unavoidable by-product of
  estimating SDs and testing the pipeline. They are not results, and no protocol choice above
  was changed in response to them. The owner should be aware that the AI has seen them.
- The PC1 operational rule (§11) was written after the development pattern checks had been run.
  It is the natural reading of PC1 in `research_design.md`, but it is not fully blind.
