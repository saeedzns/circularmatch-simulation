# CircularMatch portfolio release v1.0: release summary and verification report

> Independent portfolio research prototype. All data are SYNTHETIC; empirical validation was
> NOT performed. Not affiliated with or endorsed by the University of Twente, TNO or CIRCULOGIC.
> Code and documentation were written with an AI assistant (Claude, Anthropic) under the owner's
> direction (`docs/portfolio/ai_assistance_account.md`).

## Release summary
- **What it is.** An agent-based simulation (Mesa) with stock-flow accounting of
  construction-material reuse. It evaluates four coordination policies (reactive, early
  reservation, regional hubs, both) in a pre-registered 2 × 2 experiment.
- **Frozen evaluation.**
  - Run once at commit `e908ec4aa0f4cd19728c14c923c3cbbf698670df`: seeds 10001–10200, 39
    scenarios, 31,200 simulations, 0 failures, 0 exclusions.
  - Run `results/final/final-20261213T011338Z-e908ec4`.
- **Confirmatory results** (reference scenario, Bonferroni 98.33% CIs):
  - early reservation −2.74 pp [−3.05, −2.44];
  - regional hubs +4.86 pp [+4.48, +5.26], at about 2.7× the fixed-window system logistics cost;
  - interaction −1.59 pp [−1.88, −1.31].
  - H1 and H3 are not supported; H2 is supported in the reference scenario. Fairness effects are
    inconclusive.
- **Included:**
  - the frozen benchmark with SHA-256 checks;
  - presentation layer v1 with errata;
  - Milestone 4 decision-support explanations;
  - a Milestone 5 Streamlit dashboard;
  - a technical report;
  - a roadmap (documented only);
  - portfolio and interview materials;
  - unanswered owner exercises.
- **Not included:**
  - no new experiments after the freeze;
  - no changes to the frozen results, protocol, spec, dependency lock or model code;
  - no policy recommendation, fairness claim or compliance claim.

## Repository verification report (2026-12-13)

| Check | Result |
|---|---|
| Branch | `main` is the repository's only and default branch. The owner renamed it from the former session branch. Local `main` tracks `origin/main`. |
| Commit history | 19 commits from `ac60c11` (Milestone 0) to `cae3dc0`, before this release commit. The frozen commit `e908ec4` is an ancestor of `main`. Every commit is authored "Claude", which matches the AI-assistance disclosure. |
| Frozen result files | `sha256sum -c results/checksums/frozen_results.sha256`: **all 79 files OK**. The run-manifest hashes (`results_sha256`) match. `git diff` shows no change to `results/final`, `results/dev` or `results/checksums`. |
| Frozen code and protocol | `git diff e908ec4 HEAD` is **empty** for `docs/experiment_protocol.md`, `configs/final_protocol.json`, `requirements.lock` and the model code (`model.py`, `policies.py`, `environment.py`, `metrics.py`, `experiments.py`, `analysis.py`, `config.py`, `agents.py`, `stocks.py`). |
| Presented values | `python -m circularmatch.cli verify-frozen`: "frozen results unchanged; presented values OK". |
| Lint and tests | `ruff check .` and `ruff format --check .` clean; `pytest -q`: **1062 passed** (2 deprecation warnings from multiprocessing fork in the runner test). |
| Clean installation | Fresh Python 3.12 virtual environment with `requirements.lock` + `requirements-dashboard.lock` and an editable install: lint clean, 1062 passed, `verify-frozen` OK, toy examples OK. Run before the branch rename, at the same code (`cae3dc0`). |
| CI compatibility with `main` | `.github/workflows/ci.yml` triggers on every `push` and `pull_request`, with no branch filter, so it applies to `main` unchanged. It installs both lock files, then runs lint, tests, `verify-frozen` and the toy examples. The CI result of this release commit on `main` is recorded in `docs/progress.md` after the run completes. |
| Obsolete branch references | Only `CLAUDE.md` referred to the session branch; it now names `main`. The frozen result files were not edited, and none of them contained the branch name. |
| README links | 37 relative links in `README.md`, `CLAUDE.md` and `docs/**` resolve. There are no external Markdown links. |
| Dashboard screenshots | The 7 PNGs in `docs/img/` (2880 × 3000 px; 2880 × 2200 for explanations) are all referenced by the README. They were captured from the running app (Playwright, headless Chromium) at the committed dashboard code (`214436f`), and their headline values match the frozen results. Headless dashboard tests pass for all six sections. |
| `protocol-v1` tag | **Not published; permission refused.** See below. |

## `protocol-v1` tag status
- **The local tag.** An annotated tag object `d4bf3df` points at
  `e908ec4aa0f4cd19728c14c923c3cbbf698670df`. Its tagger time is **2026-12-13 01:13:14 UTC**,
  about 24 seconds before the final run started (run id `…T011338Z`).
- **Publishing attempts on 2026-12-13, after the branch rename. All three failed:**
  1. `git push origin refs/tags/protocol-v1`: HTTP 403.
  2. `POST repos/{owner}/{repo}/git/tags`: HTTP 403, "Write access to this GitHub API path is
     not permitted through this proxy."
  3. `POST repos/{owner}/{repo}/git/refs`: HTTP 403, same message.
- **Why.** This session's GitHub proxy does not allow tag creation. Reconnecting the account
  would not change that.
- **The frozen identity is the commit hash `e908ec4`.** It was pushed and passed CI (run
  49049774788) before the final evaluation.
- **No remote tag existed before the final evaluation.** If the owner now publishes the tag, it
  will point at the correct commit but will have been *published* after the evaluation.
- To publish it from a machine with push rights:

  ```bash
  git fetch origin
  git tag -a protocol-v1 e908ec4aa0f4cd19728c14c923c3cbbf698670df \
      -m "Experiment protocol v1 (frozen, owner-approved 2026-12-13): n=200, seeds 10001-10200. Tag published after the final evaluation; frozen identity = this commit."
  git push origin protocol-v1
  ```

  Alternatively, use the GitHub web UI: Releases → "Draft a new release" → new tag `protocol-v1`.
  This only works if the UI lets you select commit `e908ec4` as the target, and it creates a
  lightweight tag. Check afterwards that the tag resolves to `e908ec4`.

## Suggested GitHub release (to be created by the owner)
- **Tag:** `v1.0-portfolio` on the `main` commit that contains this file. It is separate from
  `protocol-v1`.
- **Title:** "CircularMatch v1.0: portfolio release (synthetic data)".
- **Body:** the *Release summary* above, plus a link to `docs/results.md` and
  `docs/errata.md`.

## Final CV bullets
These are maintained in `docs/portfolio/cv_and_pitch.md`. They are based only on the verified
figures above, and they keep the AI-assistance disclosure.

- **Directed CircularMatch**, an independent, AI-assisted portfolio project. It is a synthetic
  agent-based simulation (Python, Mesa) of construction-material reuse that compares early
  reservation and regional storage hubs in a pre-registered 2 × 2 experiment (200 paired
  environments × 39 scenarios; 31,200 runs, 0 failures).
  - Early reservation *reduced* fulfilment: −2.7 pp, 98.3% CI −3.1 to −2.4.
  - Hubs raised fulfilment by 4.9 pp (CI 4.5 to 5.3), at about 2.7× the system logistics cost.
  - Both negative findings were reported.
- **Set and enforced research-integrity requirements** for an AI coding assistant:
  - a frozen protocol and seed list before evaluation;
  - an immutable benchmark protected by SHA-256 checks;
  - three separate cost perspectives instead of one;
  - observed lock-in kept apart from causal claims;
  - over 1,000 automated tests passing in CI.

  The project also has a Streamlit dashboard that separates the frozen benchmark from
  exploratory runs.

## Unresolved items
1. **`protocol-v1` remote tag.** Owner action needed (see above).
2. **Owner's independent exercises** (Milestones 0–5): not submitted, deliberately left
   unanswered.
3. **Owner review** of Milestones 4–5 is pending.
