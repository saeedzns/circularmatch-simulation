# CircularMatch: Hybrid Agent-Based Simulation and Trustworthy Decision Support for Circular Construction Logistics

**Status: Milestone 1 complete (minimal simulation, P0 baseline, verification tests). No policy
comparison or experimental results yet.**

An independent portfolio research prototype studying how coordination policies (early reservation,
regional storage hubs) affect construction-material reuse under uncertainty, using **synthetic data
only**. It is not affiliated with, commissioned or endorsed by the University of Twente, TNO or
their partners. **Empirical validation: not performed.** The model is agent-based simulation with
stock-flow accounting, not a comprehensive system dynamics model.

## Quick start (Python 3.12)
```bash
uv venv -p 3.12 .venv && . .venv/bin/activate     # or: python3.12 -m venv .venv
uv pip install -r requirements.lock && uv pip install -e . --no-deps
pytest -q                                          # verification suite
python -m circularmatch.cli toy                    # hand-calculated toy example
python -m circularmatch.cli run --seed 1           # one synthetic scenario (P0)
```

## Documentation
- Research design (approved): [docs/research_design.md](docs/research_design.md)
- Model design, boundary conventions and edge cases: [docs/model_design.md](docs/model_design.md)
- Hand-calculated example: [docs/toy_example.md](docs/toy_example.md)
- Verification status: [docs/verification.md](docs/verification.md)
- Literature: [review](docs/literature_review.md), [source register](docs/source_register.md),
  [traceability matrix](docs/literature_to_design.md)
- Progress: [docs/progress.md](docs/progress.md)
- Owner decisions and AI-assistance disclosure: [docs/owner_contributions.md](docs/owner_contributions.md)

## Authorship
Code and technical documentation were written with Claude (Anthropic) under the owner's direction.
The owner's research decisions are recorded separately in `docs/owner_contributions.md`.
