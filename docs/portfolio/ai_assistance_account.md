# Account of AI-assisted implementation and the owner's contributions

This account is based on the project record (`docs/owner_contributions.md`, `docs/progress.md`,
git history). Where the record does not show a contribution, none is claimed.

## What the owner did (documented)
- **Initiated and framed the project.** Wrote the project brief: research topic, milestone plan,
  integrity rules (synthetic data only, no fabricated results, negative results reported, no
  tuning after final results), and the technical constraints.
- **Made or approved every research-design decision.**
  - The Milestone 0 answers (Q1–Q5), decisions D1–D13 and hypotheses H1–H3 are recorded, at the
    owner's instruction, as *AI-assisted recommendations that the owner reviewed and approved*.
    They are not independently authored answers.
  - The owner chose among options, for example FIFO as the baseline priority rule with EDF as a
    sensitivity analysis, and added requirements.
- **Reviewed each milestone and set binding conditions.** These are recorded verbatim or as
  approved recommendations:
  - Milestone 2 review: the implementation choices, evaluation boundaries, randomness
    requirements, seed policy and statistical plan;
  - Milestone 3 conditions (12 decisions): warm-up 24, n rule, horizon levels, hub-cost
    perspectives, 1 pp threshold, final-run guards;
  - Milestone 3 review and the Milestone 4–5 scope.
- **Accepted the negative findings** and instructed that the model must not be changed to
  produce more favourable results.

## What the AI assistant (Claude, Anthropic) did
- Drafted the research-design questions, default decisions and protocol text for the owner's
  review.
- Wrote the source register and the literature reviews, with access levels recorded.
- Wrote all code:
  - simulation, scenario generator, metrics;
  - experiment runner with frozen-run guards;
  - statistical analysis, presentation layer, explanation module;
  - Streamlit dashboard;
  - the test suite.
- Ran the development and final experiments under the owner-approved protocol, and wrote the
  results report, errata, technical report and these portfolio materials.
- Proposed methodological safeguards. Each became binding only after the owner approved it.

## Not yet done by the owner (as of this release)
- The independent exercises for Milestones 0, 1, 2, 3 and 4–5 are **not submitted**
  (`docs/exercises/`). They test whether the owner can reproduce and defend the work without AI
  help.
- No code was written by the owner, as far as the git history shows.

## Suggested honest phrasing
"I directed an AI-assisted simulation project: I defined the research question, hypotheses and
integrity rules, reviewed and approved the methodology at each milestone, and interpreted the
results; an AI coding assistant implemented the model, experiments and dashboard."

Use stronger wording (for example "implemented" or "analysed") only after completing the
corresponding exercises.
