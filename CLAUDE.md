# CLAUDE.md — working rules for CircularMatch

Independent portfolio research prototype. Not affiliated with, commissioned or endorsed by the
University of Twente, TNO or their partners.

## Start of every session / milestone
1. Read this file and `docs/progress.md`.
2. `git status`, `git log --oneline -5`, confirm branch.
3. Summarise the last *verified* state and the current milestone's acceptance criteria.

## Scientific integrity (non-negotiable)
- All data are SYNTHETIC and labelled as such. No claim that parameters reflect real Dutch industry data.
- No invented results, citations, test logs, CI status or benchmark values. Report only what was run.
- Never imply a source was read if only its title/abstract was accessible (see `docs/literature_review.md`).
- Negative / inconclusive results are reported. No selective seeds. Final evaluation seeds are used
  only after `docs/experiment_protocol.md` is frozen (tagged commit).
- Owner decisions go in `docs/owner_contributions.md` verbatim or with approved edits. Claude must not
  answer the owner's research-design questions on their behalf.
- Empirical validation: NOT PERFORMED (no industry data / stakeholder consultation).

## Engineering
- Python 3.12 target (Mesa 3.x requires >=3.12). Pinned deps in `requirements.lock`.
- Policies consume no randomness: all stochastic exogenous inputs are pre-generated per scenario seed.
- Deterministic tie-breaking (by id). Units: tonnes, km, weeks, EUR (synthetic), kg CO2e (hypothetical).
- `ruff check` + `pytest` must pass before commit. Do not claim CI success without a completed run.

## Commands
```bash
. .venv/bin/activate   # created with: uv venv -p /usr/bin/python3.12 .venv; uv pip install -r requirements.lock; uv pip install -e . --no-deps
ruff check . && ruff format --check . && pytest -q
python -m circularmatch.cli toy
```

## Workflow
- The repository's only branch is `main` (renamed by the owner on 2026-12-13 from the former
  session branch). Commit to the branch the owner authorises; push with `git push -u origin <branch>`.
- After each milestone: tests → update `docs/progress.md` → commit → verify remote hash →
  plain-English explanation → one exercise for the owner.
