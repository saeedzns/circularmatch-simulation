# Owner contributions and AI-assistance disclosure

## Disclosure
Code implementation and technical documentation are assisted by Claude (Anthropic) under the
repository owner's direction. This file keeps the owner's research decisions separate from
AI-generated material.

## Milestone 0: research decisions and design approval (2026-12-12)

**Provenance (at the owner's instruction):** the answers, decisions and hypotheses below are
recorded as **AI-assisted recommendations that the owner reviewed and approved**. They are not
claimed as independently authored owner answers. The questions and design defaults D1–D13 were
drafted by Claude. The text below is the owner's approved wording, reproduced verbatim.

### Q1 — Stakeholder objectives
I would prioritize timely material reuse as the primary objective because the central problem is
matching available reusable materials with actual construction demand.

However, increasing reuse does not necessarily mean improving the entire system. A policy may
increase reuse while generating excessive transportation costs, emissions or unequal access to
materials.

I therefore prefer to evaluate cost, reliability, environmental impact and fairness separately
rather than combine them into a single weighted score. This would make the results more
transparent and useful for decision-makers.

### Q2 — Expected policy performance
My initial hypothesis is that P3 will achieve the highest timely material reuse under moderate
uncertainty.

Early reservation addresses information and coordination problems, while regional hubs address
physical storage, distance and timing constraints.

I expect these mechanisms to complement each other in some scenarios, but their benefits may
overlap in others. I want to estimate their individual effects and interaction statistically
rather than assume that combining them always produces better outcomes.

P3 may achieve the highest reuse without necessarily being the most economically or
environmentally efficient policy.

### Q3 — Conditions under which my hypothesis might fail
I expect P3 to become less attractive when:

* Forecast errors cause frequent reservation cancellations.
* Reservations prevent other contractors from accessing available materials.
* Hub capacity is insufficient.
* Additional transportation, handling and storage costs exceed the benefits.
* Supply and demand are already well aligned.
* Material quality information is unreliable.
* Supply delays make reservations difficult to fulfil.

I am particularly interested in identifying conditions where a simpler policy performs as well as
or better than a more complex one.

### Q4 — Fairness
I consider equal access to feasible matching opportunities more important than necessarily
achieving identical fulfilment rates.

Small and large contractors may have different demand quantities, locations, material
requirements and delivery windows.

I would therefore compare both quantity-weighted and request-level fulfilment rates, waiting times
and allocation failure rates.

Where sufficient comparable observations exist, investigate whether disparities remain after
accounting for these differences.

A disparity is not automatically evidence of unfairness, and an absence of disparity does not
prove fairness. The allocation rules and their consequences should both be examined.

Contractor size should not directly influence the baseline allocation priority.

### Q5 — Unrealistic assumptions
The main limitations I see are:

* A centralized coordinator with access to all information permitted by the model.
* Fully cooperative stakeholders without strategic behaviour.
* Simplified geographic distances and transport constraints.
* Fixed transportation and storage costs.
* No gradual material quality deterioration.
* Limited representation of certification and regulatory requirements.
* Synthetic supply, demand and forecast distributions.
* No alternative market for discarded materials within the system boundary.

These assumptions are acceptable for a controlled research prototype, provided their implications
are documented and investigated through sensitivity analysis where possible.

### Technical decisions (owner verdicts on AI-proposed defaults)
| Decision | Owner verdict (verbatim) |
|---|---|
| D1 | Accept. Define the evaluation cohort by request posting time. Preserve inventory between warm-up and evaluation. Ensure the drain period resolves all evaluation requests without using future information. Explicitly document whether new requests and supply continue during the drain. |
| D2 | Accept. |
| D3 | Accept. |
| D4 | Choose FIFO by posting time as the literature-aligned baseline. Evaluate earliest-deadline-first as a sensitivity analysis. Use deterministic tie-breaking that does not explicitly depend on contractor size. |
| D5 | Accept. Clarify that discarded material leaves the simulated reuse system and does not necessarily become landfill waste. |
| D6 | Accept. Describe the core model as agent-based simulation with stock-flow accounting, not comprehensive system dynamics. |
| D7 | Accept. |
| D8 | Accept. Prioritize verified core experiments before optional optimization, fairness-aware allocation or dashboard development. |
| D9 | Accept. Investigate sensitivity to maximum transport distance and explain its operational interpretation. |
| D10 | Accept. Enforce feasibility, capacity and cost constraints consistently across both transport legs. Retain the strict closest-hub rule as a sensitivity analysis. |
| D11 | Accept. Separate announced and inspected quality information and verify reservation cancellation behaviour. |
| D12 | Accept. Distinguish temporal mismatch caused by release and need ordering from spatial mismatch caused by clustered demand. Include a less structured environment as a comparison. |
| D13 | Accept. Retain the three primary factorial contrasts: reservation main effect, hub main effect and their interaction. Use Bonferroni-adjusted confidence intervals providing simultaneous 95% coverage across these contrasts. Keep secondary analyses descriptive and exploratory. |

### Hypotheses (owner-approved)
- **H1:** Early reservation improves timely material fulfilment under moderate forecast uncertainty.
- **H2:** Regional hubs improve timely material fulfilment when substantial spatial or temporal
  mismatch exists.
- **H3:** Reservation and regional hubs may produce complementary benefits, but their interaction
  depends on forecast accuracy, storage constraints and transport feasibility.

"Do not treat these hypotheses as predetermined conclusions."

### Additional requirements (owner, verbatim)
1. Clearly define inclusive and exclusive deadline, expiry and acceptance boundaries.
2. Select the evaluation replication count using development experiments before inspecting final
   results.
3. Document how infeasible requests, zero-demand environments and missing group comparisons are
   handled.
4. Distinguish implementation verification, conceptual plausibility and empirical validation.
5. Report negative and inconclusive results without modifying the experimental protocol to obtain
   favourable findings.
6. Make every important modelling assumption traceable to literature or an explicitly justified
   synthetic design choice.
7. Record these decisions as AI-assisted recommendations reviewed and approved by the owner,
   rather than independently authored owner answers.

Where each requirement is implemented: 1 and 3 → `model_design.md` §3–§5; 2 →
`experiment_protocol.md` (Milestone 3); 4 → `verification.md`; 5 → `CLAUDE.md`; 6 →
`literature_to_design.md` and `model_design.md` §7; 7 → this section.

## Milestone 2 review (owner, 2026-12-12)
"Milestone 2 is approved in principle, subject to the following methodological clarifications."

### 1. Implementation decisions (owner, verbatim)
"Accept the following implementation choices:
* Direct-only reservations for the core P1 and P3 policies.
* Last-shippable-week hub routing.
* Latest-reservation-first cancellation when realised quantities are insufficient.
* Immediate reopening of cancelled demand.
* Reservations represented as labels rather than additional physical stock.

Explicitly document that P3 does not implement hub-mediated reservations. Do not interpret its
results as evidence about fully integrated reservation and hub coordination.

Retain earlier hub routing and limited reservation horizons as possible sensitivity analyses."

These five choices were proposed by the AI in Milestone 2 and accepted by the owner.

### Owner requirements for the Milestone 3 protocol
The owner set requirements 2–10 of the review: evaluation boundaries and the two cost
perspectives; keyed and reproducible randomness; development seeds 1–50 and final seeds from
10001; at least 200 and at most 1000 replications, with n chosen from development SDs and a
1 pp half-width target; paired percentile bootstrap with 20,000 resamples and Bonferroni across
the three contrasts; the sensitivity factors and stress scenarios; the exploratory fairness and
lock-in analysis; PC1/PC2; outputs and acceptance criteria. These are the owner's own
requirements; the full text is in the conversation record of 2026-12-12.

### Status of the protocol proposals
Reviewed and decided by the owner on 2026-12-13 (see the next section).

## Milestone 3 protocol decisions (owner, 2026-12-13)
**These are AI-assisted recommendations reviewed and approved by the owner.** The AI proposed
them in the draft protocol of 2026-12-12; the owner decided as follows (summary of the owner's
message; the frozen wording is in `experiment_protocol.md`):

1. **Warm-up:** 12 → 24 weeks approved. Check P2 and P3 trajectories; document 24 weeks as a
   practical approximation, not proof of steady state in every scenario. Keep the 52-week
   evaluation and the required drain; re-estimate development SDs.
2. **Replication count:** keep the rule (at least 200, at most 1000, ±1 pp adjusted half-width,
   largest requirement across the three contrasts). If 200 suffices, freeze n = 200 and seeds
   10001–10200. Never change n after seeing final outcomes; document it if the budget prevents
   reaching the target.
3. **Upper-bound inflation:** one-sided 90% chi-square upper bound approved, documented as a
   planning approximation that assumes roughly normal contrasts.
4. **Reservation horizons:** 2, 4, 6 weeks and unrestricted (8 replaced by 6). Report honestly if
   6 is non-binding; add no levels after the final results.
5. **Storage duration:** on-site 2 / 4 / 8 weeks with hub 12 fixed; the PC1 hub-sojourn
   experiment is kept separately.
6. **Stress scenarios:** all three approved. State that the forecast sweep is bundled; define
   the shock relative to the evaluation window; verify that the supply/demand ratio refers to
   expected quantities.
7. **PC1/PC2:** exploratory pattern-level diagnostics only. Record that the PC1 rule was
   formulated after the development checks. Describe the congestion explanation as plausible,
   not established. Report all outcomes; do not modify the model to reproduce published
   findings.
8. **Hub costs:** no arbitrary allocation. Keep the three perspectives; distinguish discarded
   from end-of-run inventory; do not imply cohort costs are the full system cost; report system
   cost alongside cohort efficiency.
9. **Smallest effect of practical interest:** 1 percentage point, a synthetic interpretation
   threshold. Interpret CIs relative to 0 and ±1 pp; no equivalence claims without a predefined
   equivalence test.
10. **Statistics:** retain paired contrasts, 20,000 resamples, seed 5000001, individual 98.333%
    CIs (Bonferroni), and exploratory status for everything else. Clarify the coverage-test level.
11. **Integrity:** the conditions listed in protocol §14.
12. **Approval:** freeze, tag `protocol-v1` and run the final evaluation once the conditions are
    met. Do not start Milestones 4–5 before the Milestone 3 results are reviewed.

## Milestone 3 review and authorisation of Milestones 4–5 (owner, 2026-12-13)
Recorded as written by the owner (condensed headings; wording of the decisions unchanged):

- "The frozen Milestone 3 evaluation is accepted in principle. The negative reservation and
  interaction effects are legitimate research findings. Do not modify the model to produce more
  favourable results."
- **Preserve the frozen experiment:** frozen commit e908ec4, original protocol and scenario
  specifications, seeds 10001–10200, manifests and file hashes, replication-level results,
  analysis outputs, failure and exclusion records, documented limitations. "Do not rerun the
  final simulations, overwrite their results, modify the frozen protocol or reuse the final
  evaluation seeds to optimize new policies." Verify checksums before and after.
- **Presentation corrections** in a separately versioned layer, documented in an errata file:
  sensitivity-plot labels; no 1 pp threshold on EUR and tonne-km; units and labels. Clarify that
  zero forecast error does not remove quality misclassification.
- **Milestone 4:** interpret existing findings: allocation explanations, rejection reasons,
  cancellation explanations, binding lock-in diagnostics, group comparisons, uncertainty-aware
  summaries, cost and environmental trade-offs. Distinguish observed lock-in events from causal
  contribution. Do not claim fairness achieved or regulatory Responsible-AI compliance. No new
  optimisation or fairness-aware policies in the frozen evaluation.
- **Milestone 5:** a Streamlit dashboard (overview, scientific results, economic trade-offs,
  sensitivity, fairness and transparency, interactive simulation separated from the benchmark and
  not defaulting to the protected seeds); no universal policy recommendation; a README for a
  selection committee; a technical report; a future-research roadmap (documented, not
  implemented, requiring a new protocol and unused seeds); final verification; a pull request to
  main, keeping the `protocol-v1` tag issue separate; CV and interview materials without
  fabricated contributions or answers to the owner's exercises.
- "Stop before undertaking new scientific experiments."

## Independent exercises
| Milestone | Exercise | Owner's attempt | Date |
|---|---|---|---|
| 0 | Why could P2 show no benefit over P0 without an earliest-acceptance week? | _not submitted_ | |
| 1 | See `docs/exercises/milestone1.md` | _not submitted_ | |
| 2 | See `docs/exercises/milestone2.md` | _not submitted_ | |
| 3 | Reservation penalty under perfect forecasts (`docs/exercises/milestone3.md`) | _not submitted_ | |
| 4–5 | Programming and statistics (`docs/exercises/milestone4_5.md`) | _not submitted_ | |
