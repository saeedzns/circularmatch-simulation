# Progress log

Durable state for resuming work. Only verified facts.

## Milestone 0 — Research design (IN PROGRESS: awaiting owner answers and approval)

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
| Owner answers recorded verbatim in owner_contributions.md | **NOT MET**, pending |
| Owner approval of design defaults D1–D13 | **NOT MET**, pending |

Blocking: owner answers to Q1–Q5 and decisions D1–D13 (especially D4, D9–D12).

Next: Milestone 1 (environment generator, agents, P0, stock accounting, verification tests, toy
example) only after approval.
