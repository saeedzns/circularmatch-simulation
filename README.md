# CircularMatch: Hybrid Agent-Based Simulation and Trustworthy Decision Support for Circular Construction Logistics

**Status: Milestone 3 final evaluation complete (frozen protocol, commit e908ec4); results in
[docs/results.md](docs/results.md), awaiting owner review. No Milestone 4–5 work yet.**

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
python -m circularmatch.cli toy                    # hand-calculated toy example (P0)
python -m circularmatch.cli toy2 --policy P3       # hand-calculated toy for P0-P3
python -m circularmatch.cli run --seed 1 --policy P2   # one synthetic scenario
python -m circularmatch.cli experiment --stage dev --label demo --scenarios reference --seeds 1-5
python -m circularmatch.cli analyse results/dev/<run_dir>   # tables and plots
```

## Documentation
- Research design (approved): [docs/research_design.md](docs/research_design.md)
- Model design, boundary conventions and edge cases: [docs/model_design.md](docs/model_design.md)
- Hand-calculated examples (P0 and P0–P3): [docs/toy_example.md](docs/toy_example.md)
- Experiment protocol (DRAFT): [docs/experiment_protocol.md](docs/experiment_protocol.md)
- Verification status: [docs/verification.md](docs/verification.md)
- Literature: [review](docs/literature_review.md), [source register](docs/source_register.md),
  [traceability matrix](docs/literature_to_design.md)
- Progress: [docs/progress.md](docs/progress.md)
- Owner decisions and AI-assistance disclosure: [docs/owner_contributions.md](docs/owner_contributions.md)

## Authorship
Code and technical documentation were written with Claude (Anthropic) under the owner's direction.
The owner's research decisions are recorded separately in `docs/owner_contributions.md`.
