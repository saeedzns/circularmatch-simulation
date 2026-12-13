# Five-minute technical presentation (outline and speaker notes)

All numbers are from the frozen evaluation (`docs/results.md`). All data are SYNTHETIC. Use
`docs/img/` and `results/presentation/v1/` for visuals.

| Time | Slide | Content | Visual |
|---|---|---|---|
| 0:00–0:30 | 1. Problem | Reclaimed construction material is announced before it is available. Supply and demand mismatch in space, time, quantity and quality. Two coordination ideas: reserve early, or buffer in hubs. | One sentence with the research question |
| 0:30–1:15 | 2. Model | Agent-based (Mesa) with stock-flow accounting. Demolition firms announce, then release batches with quantity, delay and grade errors. Contractors post requests (grade, window, cost cap). A weekly coordinator matches them. It is not system dynamics and not empirically validated. | Architecture diagram (README) |
| 1:15–1:45 | 3. Design | A 2 × 2 factorial: P0 reactive, P1 reservation, P2 hubs, P3 both (no hub-mediated reservations). Common random numbers. Protocol frozen before evaluation: n = 200, seeds 10001–10200, Bonferroni 98.33% CIs, 1 pp threshold. | Policy table |
| 1:45–2:45 | 4. Confirmatory results | Reservation −2.74 pp [−3.05, −2.44]; hub +4.86 [+4.48, +5.26]; interaction −1.59 [−1.88, −1.31]. H1 and H3 not supported; H2 supported. Show the per-environment spread: reservation negative in 98% of environments. | `dashboard_results.png` / contrast distributions |
| 2:45–3:30 | 5. Costs | Three perspectives. P2 cohort cost +26%, but window system cost about 2.7×. About 87% of hub cost not attributable to any request is for material later discarded. Hub routing ignores cost. | `cost_perspectives.png` |
| 3:30–4:10 | 6. Robustness | Reservation is negative in all 39 scenarios, even with zero quantity and timing error (grade error remained). The penalty grows with forecast error. Horizons 2/4/6 do not remove it. Hub benefit vanishes at 4× hub cost. PC1 disagrees with the literature at finite capacity; congestion is plausible, not established. | `sensitivity_labelled.png` (selected factors) |
| 4:10–4:40 | 7. Fairness and transparency | Small contractors are about 9 pp better served, but this is confounded by request size. Policy effects on the gap are inconclusive. Explanations show reasons and cancellations; lock-in counts are observations, not causal shares. | `dashboard_explanations.png` |
| 4:40–5:00 | 8. Takeaways and limits | Adding coordination is not automatically better. Integrity measures: frozen benchmark, errata, separate exploratory runs. Limits: synthetic data, simplified policy rules, no validation. Next steps need a new protocol and unused seeds (roadmap). | Roadmap bullets |

**Speaker notes on tone:**
- Say "in this synthetic model" whenever you state an effect.
- Do not imply that real platforms reduce reuse.
- When asked *why* reservation hurts, separate what was observed (cancellations, lock-in
  events) from mechanisms that were not isolated (see `docs/technical_report.md` §1).
