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
feasibility, strict-hub sensitivity rule, PC1/PC2 checks), after owner review of Milestone 1.
