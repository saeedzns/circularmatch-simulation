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
