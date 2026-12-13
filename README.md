# CircularMatch: Hybrid Agent-Based Simulation and Trustworthy Decision Support for Circular Construction Logistics

> **Independent portfolio research prototype. All data are SYNTHETIC. Empirical validation: NOT
> performed.** CircularMatch is **not affiliated with, commissioned or endorsed by the University
> of Twente, TNO or CIRCULOGIC** (or their partners). It is an agent-based simulation with
> stock-flow accounting of material flows, **not** a complete system-dynamics framework.

**Status:**
- The frozen evaluation (Milestone 3) is accepted in principle by the owner.
- The decision-support layer (Milestone 4) and the research demonstrator (Milestone 5) are
  delivered and awaiting the owner's review. They were added without changing the frozen
  results.

## Two-minute summary

- **Question.** When reclaimed construction material is announced before demolition, does it
  help to *reserve* it early for specific construction requests, or to buffer it in *regional
  hubs*? What does each cost, and who benefits?
- **Approach.**
  - A synthetic regional system is simulated: demolition firms supply batches of material;
    construction contractors request material with a grade, a time window and a cost cap.
  - Quantity, timing and quality are uncertain.
  - Four policies form a 2 × 2 design (reservation yes/no × hubs yes/no).
  - Before any final run, the experiment protocol was frozen: hypotheses, contrasts, the 1 pp
    threshold, n = 200 and the seeds.
  - It was then run once: 200 paired synthetic environments, 39 scenarios, 31,200 simulations,
    0 failures.
- **Findings** (reference scenario, Bonferroni-adjusted 98.33% CIs, percentage points (pp) of
  delivered/requested tonnes):

  | Effect on fulfilment | Estimate | 98.33% CI | Verdict |
  |---|---|---|---|
  | Early reservation | **−2.74 pp** | [−3.05, −2.44] | H1 not supported: reservation *reduced* fulfilment |
  | Regional hubs | **+4.86 pp** | [+4.48, +5.26] | H2 supported, at about 2.7× the system logistics cost |
  | Interaction | **−1.59 pp** | [−1.88, −1.31] | H3 not supported: no complementarity |

  - Reservation was negative in **all 39** tested scenarios, even with zero quantity and timing
    error.
  - Most hub cost (≈87% of hub cost not attributable to any request) was spent on material later
    discarded.
  - Effects on the small-vs-large contractor gap are **inconclusive**.
- **Why it matters.**
  - The study shows a disciplined workflow: a pre-registered protocol, an immutable benchmark,
    negative results reported, separate cost perspectives, and explanation tooling that keeps
    observations apart from causal claims.
  - It does not show that real reservation platforms or hubs work or fail.

## Dashboard

```bash
streamlit run dashboard/app.py
```

| Overview | Scientific results |
|---|---|
| ![Overview](docs/img/dashboard_overview.png) | ![Results](docs/img/dashboard_results.png) |
| **Economic trade-offs** | **Sensitivity analysis** |
| ![Costs](docs/img/dashboard_costs.png) | ![Sensitivity](docs/img/dashboard_sensitivity.png) |
| **Fairness and transparency** | **Allocation explanations** |
| ![Fairness](docs/img/dashboard_fairness.png) | ![Explanations](docs/img/dashboard_explanations.png) |
| **Interactive simulation (exploratory)** | |
| ![Interactive](docs/img/dashboard_interactive.png) | |

- **Frozen benchmark sections.** Every number is read from the frozen result files. At start-up
  the app checks file hashes and that each displayed estimate equals the frozen analysis.
- **Interactive section.** Runs *new* exploratory environments and is labelled as such. It
  refuses the protected final seeds 10001–10200 and shows no confidence intervals.
- **No recommendation.** No policy is recommended as universally best.

## Research question
Under uncertain construction-material supply and demand, which coordination strategies improve
reuse while balancing logistics cost, illustrative transport emissions, reliability and fairness
between contractor groups? Full design: [docs/research_design.md](docs/research_design.md).

## Scientific literature foundation
Access levels are recorded honestly in [docs/source_register.md](docs/source_register.md). Only
sources actually read are used as support.
- **S1.** Yu, van den Berg & Yazan (2024), *Circular (de)construction matchmaking: A matter of
  space and time*, Journal of Industrial Ecology, doi:10.1111/jiec.13503. Read in full; it is
  the closest domain precedent.
  - Adopted from it: direct vs hub-mediated reuse, sojourn limits, distance feasibility, and
    spatial and temporal mismatch.
  - Used for pattern-level checks PC1 and PC2. These are diagnostics, not validation.
- **S2.** Sargent (2013), *Verification and validation of simulation models*, Journal of
  Simulation, doi:10.1057/jos.2012.20. Provides the verification and validation structure in
  [docs/verification.md](docs/verification.md).
- **S4.** Yu et al. (2022), a review of ICT decision-support tools for the circular economy in
  construction (selected sections read).
- **S8.** Grimm et al. (2020), the ODD protocol for describing agent-based models (selected
  sections read).

How the literature maps to design decisions: [docs/literature_to_design.md](docs/literature_to_design.md).

## Simulation architecture

```mermaid
flowchart LR
    subgraph Inputs["Scenario generator (seeded, pre-generated)"]
        G["Keyed random streams<br/>per seed and week"] --> B["Demolition batches<br/>announce, then release<br/>(quantity, delay, grade errors)"]
        G --> R["Construction requests<br/>category, tonnes, grade,<br/>window, cost cap"]
    end
    subgraph Model["Mesa agent-based model (weekly step)"]
        D["Demolition<br/>companies"] --> C{"Matching<br/>coordinator"}
        K["Construction<br/>contractors"] --> C
        C -->|"P1/P3: reserve announced batches"| RES["Reservations<br/>(cancel and reopen)"]
        C -->|"P0-P3: reactive match"| SHIP["Shipments<br/>direct / from hub"]
        C -->|"P2/P3: route unmatched material"| HUB["Capacitated<br/>regional hubs"]
        HUB --> C
        SL["Stock-flow ledger<br/>(conservation checked)"]
    end
    B --> D
    R --> K
    SHIP --> M["Metrics: fulfilment, waits,<br/>discard, 3 cost perspectives,<br/>groups, lock-in"]
    M --> E["Frozen experiment runner<br/>(guards, manifests, hashes)"]
    E --> A["Paired bootstrap analysis"]
    A --> PL["Presentation layer v1<br/>+ explanations (M4)"]
    PL --> UI["Streamlit dashboard (M5)"]
```

Code in `src/circularmatch/`:

| Module | Contents |
|---|---|
| `environment.py` | Scenario generator |
| `model.py`, `agents.py`, `policies.py`, `stocks.py` | Simulation |
| `metrics.py` | Outcome metrics |
| `experiments.py` | Runner and frozen-run guards |
| `analysis.py` | Statistics |
| `presentation.py` | Read-only presentation layer |
| `explain.py` | Decision-support explanations |

Model details: [docs/model_design.md](docs/model_design.md).

## Four experimental policies (2 × 2 factorial)

| Policy | Early reservation | Regional hubs | Rule summary |
|---|---|---|---|
| P0 reactive | – | – | Weekly greedy matching of released material (FIFO by posting week; oldest supply first) |
| P1 early reservation | ✓ | – | Direct site-to-site reservations made from *announced* information. On release they are reconciled with the actual batch; if they cannot hold, they are cancelled (latest first) and the material reopens immediately |
| P2 regional hubs | – | ✓ | In its last shippable week, unmatched material goes to a capacitated hub within reach. Hubs extend storage and split long trips into two legs |
| P3 both | ✓ | ✓ | P1 + P2. **No** hub-mediated reservations, so this is not integrated coordination |

## Statistical methodology
- **Frozen protocol** ([docs/experiment_protocol.md](docs/experiment_protocol.md)).
  - Protocol, seed list and scenario configuration hashes were fixed in commit
    `e908ec4aa0f4cd19728c14c923c3cbbf698670df` before any final run.
  - The runner refuses to run unless it is on that exact clean commit, with the frozen spec, and
    no earlier final run exists.
- **Design.**
  - Common random numbers: all four policies see identical synthetic events in each
    environment.
  - n = 200 environments (final seeds 10001–10200), chosen in advance from development-seed
    variance.
  - Warm-up 24 weeks, evaluation 52 weeks, then a drain period.
- **Contrasts on the primary metric** (quantity-weighted fulfilment share of cohort requests):
  - reservation = ½[(P1−P0)+(P3−P2)];
  - hub = ½[(P2−P0)+(P3−P1)];
  - interaction = P3−P2−P1+P0.
- **Inference.**
  - Paired percentile bootstrap, 20,000 resamples, fixed seed.
  - Confirmatory: Bonferroni 98.33% CIs for the reference scenario.
  - All sensitivity, stress and secondary results are exploratory, with unadjusted 95% CIs.
  - Smallest effect of practical interest: 1 pp (a synthetic convention). Results are
    interpreted relative to 0 and ±1 pp; no equivalence claims are made.

## Main numerical results (frozen, reference scenario, n = 200)

| | P0 | P1 | P2 | P3 |
|---|---|---|---|---|
| Fulfilment share (quantity) | 0.472 | 0.453 | **0.529** | 0.494 |
| Full-fill share | 0.404 | 0.361 | 0.466 | 0.402 |
| Mean wait (weeks per tonne) | 1.32 | 1.48 | 1.06 | 1.39 |
| Discard share of supply | 0.535 | 0.553 | 0.477 | 0.510 |

Full report: [docs/results.md](docs/results.md). Presentation corrections, with estimates
unchanged: [docs/errata.md](docs/errata.md).

## Economic and fairness findings

**Costs, three perspectives** (synthetic EUR per environment, P0 / P1 / P2 / P3):

| Perspective | P0 | P1 | P2 | P3 |
|---|---|---|---|---|
| Evaluation-cohort cost | 14,064 | 13,498 | 17,684 | 15,578 |
| Fixed-window system cost | 14,019 | 13,484 | 38,145 | 37,715 |
| Whole-run cost | 23,046 | 22,137 | 61,301 | 60,686 |
| Unattributed hub cost | 0 | 0 | 32,496 | 35,238 |

- Of the unattributed hub cost (P2 / P3), 28,175 / 30,754 is for material later discarded and
  4,320 / 4,484 for stock left at the end of the run.
- **Cohort cost is not the full operating cost of hubs.**

**Fairness** (descriptive only):
- Small contractors received about 8–9 pp *higher* fulfilment than large ones under every
  policy.
- That difference is confounded with request size by design.
- The policy effects on the gap are inconclusive: all 95% CIs include 0 and extend beyond ±1 pp.
- No fairness property is claimed.

**Lock-in:**
- About 2 requests per environment under P1 had material locked in by another request's
  reservation.
- These are observations; they do not estimate how much of the reservation penalty lock-in
  causes.

## Negative and inconclusive findings
- **H1 not supported.** Early reservation reduced fulfilment in all 39 scenarios. It did so even
  without quantity and timing error; grade misclassification was still present.
- **H3 not supported.** Combining reservation and hubs was worse than hubs alone.
- **PC1 not consistent** with the literature pattern at finite hub capacity: longer hub storage
  slightly *lowered* fulfilment. It is consistent with unlimited capacity. Congestion is a
  plausible, not established, explanation, and the PC1 rule was formulated post hoc.
- **Hubs at 4× cost** gave no meaningful benefit (+0.03 pp) while still incurring large hub costs.
- **Fairness effects inconclusive.**
- Mechanisms are discussed in [docs/technical_report.md](docs/technical_report.md), which
  separates observations, plausible mechanisms and untested explanations.

## Reproduction

```bash
# Python 3.12
uv venv -p 3.12 .venv && . .venv/bin/activate          # or: python3.12 -m venv .venv
uv pip install -r requirements.lock -r requirements-dashboard.lock
uv pip install -e . --no-deps
ruff check . && ruff format --check . && pytest -q      # full verification suite
python -m circularmatch.cli verify-frozen               # frozen result hashes + presented values
python -m circularmatch.cli toy                         # hand-calculated toy example
python -m circularmatch.cli run --seed 1 --policy P2    # one synthetic environment
python -m circularmatch.cli experiment --stage dev --label demo --scenarios reference --seeds 1-5
python -m circularmatch.cli analyse results/dev/<new_run_dir>   # development runs only
streamlit run dashboard/app.py                          # dashboard
```

- `requirements.lock` is unchanged since the freeze, because its hash is recorded in the frozen
  manifests. Dashboard dependencies are in `requirements-dashboard.lock`.
- Development runs use seeds below 10001 (the runner enforces this). `analyse` writes a new
  `__analysis` folder and refuses to overwrite an existing one, so the frozen final analysis
  cannot be replaced.
- **Independent re-run of the final evaluation** (not done in this release):
  1. Clone the repository fresh and check out commit `e908ec4`.
  2. Create the tag locally: `git tag protocol-v1 e908ec4`.
  3. Run `python -m circularmatch.cli experiment --stage final --label final --workers 4 --confirm-final`.
  4. Compare the output with `results/final/.../manifest.json` (about 6 minutes on 4 cores).

## Limitations
- Synthetic parameters; no stakeholder or industry data; **empirical validation not
  performed**.
- Policy scope:
  - reservation is direct-only and uses announced information;
  - P3 is not integrated coordination;
  - hub routing ignores cost.
- Warm-up is an approximation. The forecast sweep bundles quantity and timing error. Lock-in
  excludes blocking at the announcement stage.
- Fairness groups are confounded with request size.
- About 114 exploratory CIs are unadjusted for multiplicity.
- CO₂e uses a hypothetical tonne-km factor and is not an emissions assessment.
- The explanations describe the model's rules, not real decisions. The Milestone 4 layer is not
  a Responsible-AI compliance assessment.
- **`protocol-v1` tag.**
  - The annotated tag was created locally on commit e908ec4 before the final run, but pushing it
    to GitHub was refused by the session's proxy (HTTP 403).
  - The frozen identity is therefore the commit hash, which was on the remote branch, with CI
    passing, before the final run.
  - A remote tag, if the owner adds one, will postdate the final evaluation.
- Future directions (not implemented): [docs/roadmap.md](docs/roadmap.md).

## AI-assistance disclosure
- **Written by Claude.** The code, tests, analysis scripts and most documentation were written by
  Claude (an AI assistant by Anthropic), working under the repository owner's direction across
  milestone reviews.
- **The owner's contributions:**
  - the project idea and brief;
  - answers to the research-design questions;
  - approval or modification of each methodological decision;
  - the hypotheses;
  - milestone reviews and acceptance.

  These are recorded in [docs/owner_contributions.md](docs/owner_contributions.md), verbatim or
  as AI-assisted recommendations the owner approved.
- **Exercises.** The owner's independent exercises are listed there and are still unanswered.
  No owner contribution beyond those records is claimed.

## Documentation index
| Document | Contents |
|---|---|
| [docs/research_design.md](docs/research_design.md) | Research design (Milestone 0) |
| [docs/model_design.md](docs/model_design.md) | Model design and conventions |
| [docs/toy_example.md](docs/toy_example.md) | Hand-calculated examples |
| [docs/experiment_protocol.md](docs/experiment_protocol.md) | Frozen experiment protocol |
| [docs/results.md](docs/results.md) | Final results |
| [docs/errata.md](docs/errata.md) | Presentation errata |
| [docs/technical_report.md](docs/technical_report.md) | Mechanisms: observed / plausible / untested |
| [docs/decision_support.md](docs/decision_support.md) | Milestone 4 decision support |
| [docs/roadmap.md](docs/roadmap.md) | Future research (not implemented) |
| [docs/verification.md](docs/verification.md) | Verification and validation status |
| [docs/literature_review.md](docs/literature_review.md), [docs/source_register.md](docs/source_register.md) | Literature |
| [docs/progress.md](docs/progress.md) | Progress log |
| [docs/owner_contributions.md](docs/owner_contributions.md) | Owner decisions and AI-assistance record |
| [docs/portfolio/](docs/portfolio/) | CV and interview preparation |
| [docs/release_notes.md](docs/release_notes.md) | Release summary, verification report and `protocol-v1` tag status |

License: MIT (see [LICENSE](LICENSE)).
