# Progress log

Durable state for resuming work. Only verified facts.

## Milestone 0 — Research design (COMPLETE 2026-12-12)

### Revision 1 (2026-12-12, commit ac60c11)
- Created CLAUDE.md, README, research design draft, literature review, owner contributions file.
- Only 3 of 6 sources were readable at the time (publisher bot protection).

### Revision 2: literature and methodological refinement (2026-12-12)
- Network: four hosts were added to the personal environment `circularmatch-research`
  (ris.utwente.nl, ics-websites.science.uu.nl, informs-sim.org, utwentecareers.nl).
- Read in FULL: Yu et al. 2024 (JIE, doi:10.1111/jiec.13503); Sargent 2013 (J. Simulation,
  doi:10.1057/jos.2012.20).
- Read SELECTED sections: Yu et al. 2022 (JCP review); ODD 2020 (JASSS).
- Read LANDING pages: UT vacancy 2686 (CIRCULOGIC); Bemthuis staff page.
- INACCESSIBLE (Cloudflare challenge on research.utwente.nl and ris.utwente.nl portal pages):
  Yu 2024 PhD thesis; RE:Match.D 2026 paper.
- Not cited: the 2023 ARCOM working paper (its citation condition is not satisfied).
- Correction: revision 1 mislabelled the JOS DOI as a hybrid-simulation source. It is Sargent's
  V&V paper.
- New: `docs/source_register.md`, `docs/literature_to_design.md` (28-row traceability matrix).
- Updated: `docs/literature_review.md` (rev 2), `docs/research_design.md` (rev 2: D9–D13 added,
  D4 reopened).
- Still: no code, no dependencies installed, no tests, no results.

### Milestone 0 acceptance criteria
| Criterion | Status |
|---|---|
| Accessible literature read; access honestly documented | Done (2 sources inaccessible, documented) |
| Conceptual model and concise design proposal | Done (draft rev 2) |
| Essential scientific questions asked | Done (Q1–Q5) |
| Owner answers recorded verbatim in owner_contributions.md | Done (as AI-assisted, owner-approved) |
| Owner approval of design defaults D1–D13 | Done (with clarifications) |



## Milestone 1 — Minimal simulation (COMPLETE 2026-12-12)

Scope delivered: synthetic scenario generator (all randomness pre-generated; 5 independent
streams; SHA-256 fingerprint), Mesa 3.5.4 agents (demolition, contractor, coordinator), P0
reactive direct matching (FIFO baseline, EDF option), stock ledger with supply and demand
identities, cohort metrics with group breakdowns, structured allocation explanations,
hand-calculated toy example, CLI, CI workflow, pinned `requirements.lock`, MIT licence.

Verification (actual run, Python 3.12.3, clean-room install from requirements.lock):
- `ruff check .` → All checks passed; `ruff format --check .` → 30 files already formatted
- `pytest -q` → **166 passed in 4.12s**
- `python -m circularmatch.cli toy` → matches docs/toy_example.md (fulfilment 30/55 = 0.5455)
- Mutation check: 5 injected bugs, each caught by at least one test; code restored afterwards.
- One removed test: an attempted monotonicity check was deleted because greedy matching is not
  guaranteed to be monotone (the assertion would have been unjustified).

Smoke run only (not an experimental result): `cli run --seed 1` →
74 cohort requests, fulfilment 0.528, discard share 0.549, runtime ≈ 0.013 s.

Not yet done: P1–P3 (reservation, hubs), hub-capacity tests, experiment protocol, results.
CI: GitHub Actions workflow `ci` on commit 1e67eb1 completed with conclusion **success** (run 48990300489).

Next: Milestone 2 (early reservation with cancellation, regional hubs with capacity, two-leg
feasibility, strict-hub sensitivity rule), after owner review of Milestone 1.

## Milestone 2 — Hybrid policies: reservation, hubs, coupled stock-flow (COMPLETE 2026-12-12)

Scope delivered:
- **P1 early reservation.** Uses announcements only (`AnnouncedBatch`). Reconciliation at release
  (`request_closed`, `quality`, `timing`, then `quantity` cutting the latest reservations first).
  Cancellations also for `onsite_expiry`, `deadline` and `timing` at fulfilment. Cancelled tonnes
  re-open immediately.
- **P2 regional hubs.** Routing in the last shippable week, per-hub capacity (on hand + inbound),
  hub sojourn, two-leg D_max, hub unit cost including sunk and storage cost, weekly storage
  charge. Relaxed rule (baseline) and strict nearest-hub rule (sensitivity).
- **P3** = both.
- Stock ledger extended with `to_hub` and `hub` stocks; reservation tags reported and bounded.
- New metrics: delivery channels, hub inventory and utilisation, reservation volumes and
  cancellations by reason. Cost metrics are now system-level by ship week in the evaluation
  window.
- CLI: `--policy` on `run`; new `toy2` command. `configs/default.toml` lists the hub settings and
  is tested to equal the code defaults.
- Config validation: hub rule, non-negative capacity and distance, and hub sojourn > on-site
  sojourn (promised in `literature_to_design.md` row 2, now enforced and tested).
- Hand-calculated toy 2 for all four policies (`docs/toy_example.md` part 2).

Verification (actual runs, Python 3.12.3):
- Clean-room install (fresh venv from `requirements.lock`, Python 3.12.3): `ruff check .` → All
  checks passed; `ruff format --check .` → 32 files already formatted; `pytest -q` →
  **706 passed in 6.31s**.
- `python -m circularmatch.cli toy2 --policy P0|P1|P2|P3` → matches `docs/toy_example.md` part 2
  (fulfilment 0.4444 / 0.4444 / 0.6667 / 0.6667; logistics cost 100 / 100 / 230 / 230 €).
- Mutation check: 8 injected bugs. The first pass **missed one** (a stale believed release
  week in the reservation rule). A targeted test was added and all 8 were then caught; the code
  was restored after each mutation.
- Two test names cited in `verification.md` were out of date and have been corrected.

Horizon change (important for comparisons with Milestone 1): the drain grew from 16 to 17 weeks
(`onsite + hub sojourn + 1`), so `total_weeks` is now 81 and **the generated scenario for a given
seed is different**. Check: with `hub_sojourn_weeks = 11` (drain 16), P0 on seed 1 reproduces
Milestone 1 exactly (same fingerprint prefix `414b9b063578`, fulfilment 0.528). With the new
default (fingerprint prefix `85b157c8cca4`), P0 seed 1 gives fulfilment 0.448. A one-week change in
horizon moves a single-seed result by 0.08, which is a warning about between-scenario variability.
It supports using many paired seeds in Milestone 3.

Smoke runs only (one seed; **not experimental results** and not evidence for H1–H3):
`cli run --seed 1 --policy P0|P1|P2|P3` → 74 cohort requests; fulfilment 0.448 / 0.435 /
0.503 / 0.462; runtime 0.01–0.04 s per run.

Implementation choices made by the AI within the approved design, **for owner review** (not owner
decisions): reservations are direct-only; reservation order is believed release, then unit cost,
then id; a quantity shortfall cuts the latest reservations first; routing happens only in the
last shippable week; the hub unit cost includes sunk cost and accrued storage; costs are
system-level by ship week.

Not yet done: PC1/PC2 pattern checks (moved to Milestone 3, because they need replicated runs),
experiment protocol, results.
CI: GitHub Actions workflow `ci` on commit abc24a3 completed with conclusion **success** (run 48993753886).

## Milestone 3 — Protocol, development analysis and final evaluation (RESULTS AWAITING OWNER REVIEW, 2026-12-13)

Owner review of Milestone 2: approved in principle. The five implementation choices were accepted
(recorded verbatim in `owner_contributions.md`). Instruction: prepare the protocol, run development
analysis only, and **do not run final evaluation seeds**. None were run.

Delivered (development tooling and draft protocol):
- **Generator rewritten with keyed random streams** (per event type, week and project) and
  inverse-CDF transforms. A longer horizon preserves earlier events; policy-side parameters do
  not change exogenous events; sensitivity changes re-use the same random numbers. Note: every
  seed now generates a different scenario than in Milestones 1–2.
- **Cost perspectives:**
  - `sys_*`: fixed window;
  - `cohort_*`: attributable to the cohort, including drain deliveries and hub upstream shares;
  - `unattributed_hub_*`: shared hub costs, reported separately and not allocated.

  A reconciliation identity is tested on every run.
- **Reservation horizon option** (definition in `experiment_protocol.md` §9). **Lock-in
  diagnostic** (binding vs independently infeasible). Signed disparities; group cancellation
  and lock-in shares.
- **`experiments.py`:**
  - 39-scenario registry;
  - paired runs, parallel workers;
  - versioned read-only result directories with manifests;
  - failure records;
  - final-seed guard.
- **`analysis.py`:**
  - contrasts and paired bootstrap (20,000 resamples, fixed seed);
  - replication planning;
  - policy, fairness, stratified-fairness, cancellation, pattern-check and runtime tables;
  - plots.
- CLI `experiment` and `analyse`; matplotlib 3.11.2 added to `requirements.lock`.
- Draft `docs/experiment_protocol.md` (**DRAFT, awaiting owner approval**).

Verification (actual runs): clean-room install from `requirements.lock` (Python 3.12.3):
`ruff check .` → All checks passed; `ruff format --check .` → 38 files already formatted;
`pytest -q` → **905 passed in 17.35s**. CI is recorded below.

Development runs (seeds 1–50; commits b630f15 and 500e443; clean trees):
- `results/dev/dev-all-20261212T172546Z-b630f15`: 35 scenarios, 1,750 environments, 0
  failures, exactly one result per policy per environment, 62.5 s wall clock with 4 workers.
- `results/dev/dev-all-repeat-20261212T172651Z-b630f15`: identical to the above except the
  timing columns (reproducibility check).
- `results/dev/dev-pc1-diagnostic-20261212T173007Z-500e443`: PC1 sweep with unlimited hub
  capacity (code-review diagnostic).
- A first shakedown run on uncommitted code (dirty tree) was moved out of the repository, so
  that all kept runs have clean provenance. Two analysis folders that were incomplete or
  generated before a plotting fix were deleted and regenerated before any commit.

Development-stage findings used for planning (not results):
- **Replication count:** contrast SDs 0.017–0.023 (90% upper bound 0.020–0.027) need at most 42
  environments for a ±1 pp Bonferroni CI, so the **minimum of 200 binds (proposed n = 200)**.
  Expected half-width ≈ 0.45 pp. Runtime ≈ 0.14 s per environment, so the full final run is
  about 18 CPU-minutes.
- **Warm-up:** hub inventory is still rising at week 12 (113 t vs a plateau of about 255–290 t
  from week 20–24). Proposal: warm-up 24 weeks (owner decision).
- **Reservation horizon 8** was identical to unrestricted on all 50 development seeds
  (non-binding, given the 6-week announcement lead).
- **Unattributed hub costs** are large relative to cohort-attributable costs under hub policies,
  so the cost perspective must always be stated.
- **PC1** not consistent at the default capacity (longer hub sojourn above 12 weeks slightly lowers
  fulfilment). It is consistent with unlimited capacity, so the difference is attributed to
  capacitated hubs. **PC2** consistent. Model not tuned.
- Development point estimates of the contrasts exist in `results/dev/` (an unavoidable
  by-product). They are not results, and no protocol choice was changed because of them.

Open owner decisions are listed as **[OWNER DECISION]** in `experiment_protocol.md`.

CI: GitHub Actions workflow `ci` on commit 641d303 completed with conclusion **success** (run 49004648590).

### Milestone 3: owner decisions and freezing (2026-12-13)
The owner approved the protocol conditionally (decisions recorded in `owner_contributions.md`
as AI-assisted recommendations reviewed and approved by the owner). Pre-freeze work:
- Warm-up 24; reservation horizons 2/4/6; unattributed hub costs split into discarded and
  end-of-run; 1 pp interpretation categories; cost–reuse figure with system cost.
- Final runner and analysis require the exact frozen commit and a frozen spec
  (`configs/final_protocol.json`). A second final run of the same commit is refused.
- **Defect found and fixed:** `supply_demand_ratio` was a ratio of project arrival rates, not
  of expected tonnes (setting 1.0 meant 0.88). It is now scaled by expected tonnes per project
  and tested.
- Code commit 7d38bdb: CI run 49049260947 **success**.
- Revised pilot `dev-pilot-w24-20261213T010610Z-7d38bdb` (seeds 1–50, 39 scenarios, 0
  failures, 88 s with 4 workers). Contrast SDs 0.0165 / 0.0294 / 0.0182; upper-bound n
  21 / 66 / 26, so **n = 200**, seeds 10001–10200.
- H = 6 binding in 21/50 (P1) and 19/50 (P3) development environments.
- Warm-up: the reference hub inventory at week 24 is 92–93% of its evaluation mean. In the
  long-storage scenarios it is 79–86% (documented as an approximation).
- Coverage simulation at 98.333% (pilot distribution as population): 0.982–0.985 per
  contrast, 0.958 simultaneous.
- Freeze commit e908ec4: full suite 1021 passed, ruff clean; CI run 49049774788 **success**;
  remote branch head verified at e908ec4. Local annotated tag `protocol-v1` → e908ec4.
  **Pushing the tag was refused** (HTTP 403 from the session proxy, also through the GitHub API);
  the owner needs to create the remote tag on e908ec4.

### Milestone 3: frozen final evaluation (2026-12-13) — RESULTS AWAITING OWNER REVIEW
- Run `results/final/final-20261213T011338Z-e908ec4`: clean tree at the frozen commit, seeds
  10001–10200, 39 scenarios × 4 policies, **0 failures, 0 exclusions**, pairing check passed,
  362 s with 4 workers. Single final run; nothing re-run or tuned.
- Analysis `…__analysis` (same commit, frozen settings). Report: `docs/results.md`.
- Confirmatory (reference, 98.333% CIs): reservation −2.74 pp [−3.05, −2.44]; hub +4.86 pp
  [+4.48, +5.26]; interaction −1.59 pp [−1.88, −1.31]. **H1 and H3 not supported; H2 supported**
  (at substantially higher system cost).
- Reservation negative in all 39 scenarios (including zero forecast error); interaction never
  positive. PC1 not consistent at finite capacity (consistent with unlimited capacity); PC2
  consistent.
- Flaws noticed after the run and **not** fixed (to keep the frozen analysis intact): the 1 pp
  label is applied to EUR and tonne-km rows; y-axis level labels are missing in `sensitivity.png`.
- Results commit 990cf67: tests 1021 passed, ruff clean; CI run 49051020999 **success**; remote
  hash verified.
- Milestones 4–5 not started.

## Milestones 4–5 — Responsible decision support and research demonstrator (DELIVERED 2026-12-13, AWAITING OWNER REVIEW)
The owner accepted the frozen Milestone 3 evaluation in principle and authorised Milestones 4–5
within a fixed scope (recorded in `owner_contributions.md`). No simulation of the frozen
evaluation was re-run, and no new scientific experiment was performed.

- **Frozen results preserved.** `results/checksums/frozen_results.sha256` records the SHA-256 of
  all 79 frozen result files.
  - It was generated before any presentation work.
  - The three run-file hashes equal the manifest's `results_sha256`.
  - It was re-checked after the work (`sha256sum -c`, `cli verify-frozen`): unchanged.
  - `requirements.lock` is unchanged; dashboard dependencies are in
    `requirements-dashboard.lock`.
- **Presentation layer v1** (`results/presentation/v1`, `presentation.py`) and `docs/errata.md`
  (E1–E5).
  - Labelled sensitivity plot.
  - The 1 pp threshold label removed for EUR/t and tonne-km.
  - Explicit units.
  - Zero forecast error clarified: grade misclassification remains.
  - Separate cost-perspective panels.
  - All presented estimates and CIs equal the frozen values (tested).
- **Milestone 4** (`explain.py`, `docs/decision_support.md`):
  - an observe-only audit model (decisions identical, tested);
  - structured request explanations with rejection reasons, cancellation explanations and
    lock-in observations, the latter explicitly not causal;
  - uncertainty-aware contrast statements, a trade-off table and group summaries;
  - exploratory runs refuse seeds 10001–10200.
- **Milestone 5** (`dashboard/app.py`):
  - six sections; benchmark sections read the frozen results only;
  - an exploratory simulation section with a seed guard;
  - headless tests;
  - screenshots of the running app in `docs/img/`.
- **Documentation:** README rewritten; `docs/technical_report.md`, `docs/roadmap.md` (not
  implemented), `docs/portfolio/`, `docs/exercises/milestone3.md` and `milestone4_5.md`
  (unanswered).
- **Verification** in a clean virtual environment (Python 3.12, `requirements.lock` +
  `requirements-dashboard.lock`, editable install):
  - `ruff check` and `ruff format --check` clean;
  - `pytest -q`: 1062 passed;
  - `cli verify-frozen` OK;
  - toy examples OK;
  - all 37 relative Markdown links resolve.
- **`protocol-v1` tag:** still local only (push refused, HTTP 403). This is a separate issue
  from this release; no remote tag existed before the final evaluation.

## Portfolio release v1.0: final verification on `main` (2026-12-13)
- The owner renamed the default branch to `main`, its only branch. `main` = `cae3dc0`, with 19
  commits; frozen commit `e908ec4` is in its history.
- **Checks:**
  - 79/79 frozen checksums OK;
  - `verify-frozen` OK;
  - protocol, spec, `requirements.lock` and model code unchanged since `e908ec4`;
  - ruff clean, 1062 tests passed;
  - 37 relative links OK;
  - 7 screenshots present and referenced.
- **Obsolete branch reference** fixed in `CLAUDE.md`.
- **`protocol-v1` publish attempted again** (git push and two GitHub API routes): all refused
  with HTTP 403 by the session proxy. The tag remains local only. Owner commands are in
  `docs/release_notes.md`.
- Release summary and verification report: `docs/release_notes.md`.
- CI on `main` for release commit `ed839fc`: run 49147368285 **success** (branch `main`, event push; log: ruff clean, 1062 passed, frozen results unchanged).
