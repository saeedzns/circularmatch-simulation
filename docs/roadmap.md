# Future research roadmap (documented, NOT implemented in this release)

> These directions are motivated by results already seen in the frozen Milestone 3 evaluation.
> Any test of them is therefore **post hoc** and needs:
> - a new, versioned experiment protocol (for example, `protocol-v2`), frozen before any
>   evaluation run;
> - development on development seeds only;
> - **previously unused evaluation seeds**: not 1–50 (development), not 10001–10200 (frozen
>   final), and not the interactive range used by the dashboard (900001+);
> - pre-declared contrasts, thresholds and replication counts.
>
> The frozen v1 results stay as they are. New results are reported alongside them, never in
> place of them. All data remain synthetic.

| # | Direction | Motivating observation (frozen v1) | What a new protocol would need to specify |
|---|---|---|---|
| 1 | **Cost-aware hub admission** | P2 routes all unmatched material to hubs. About 87% of unattributed hub cost is for material later discarded. At 4× hub cost, the benefit is +0.03 pp while about 79k EUR of hub cost remains. | The admission rule and the information it may use; cost and fulfilment outcomes under all three cost perspectives; capacity interactions. |
| 2 | **Flexible reservation cancellation** | About 19.5% of reserved tonnes were cancelled, with timing the largest reason (7.8%). | The cancellation and reopening rules, and how the cost of a broken commitment is represented; it must remain a pre-declared rule, not tuned to v1. |
| 3 | **Hub-mediated reservations** | P3 does not reserve hub stock; the interaction was negative everywhere. | Whether hub lots can be reserved, and how the lock-in diagnostics extend to hubs. |
| 4 | **Dynamic capacity allocation** | PC1: at finite capacity, longer hub storage lowered fulfilment, with utilisation rising from 0.28 to 0.71. Congestion is plausible, not established. | Capacity rules (eviction, reserved capacity per category or hub); an experiment that isolates congestion, for example with admissions held fixed. |
| 5 | **Alternative matching priorities** | EDF vs FIFO changed little (reservation −2.96 vs −2.74 pp). Priority interacts with reservation order. | The candidate rules; equal treatment of P0–P3. |
| 6 | **Fairness-aware allocation** | Disparity effects were inconclusive; contractor size is confounded with request size. | A design that separates size from quantity (for example, stratified generation); fairness metrics and thresholds defined in advance; trade-offs against total fulfilment. No fairness claim without that design. |
| 7 | **Separate quality, quantity and timing uncertainty** | The v1 forecast sweep bundles quantity σ and delay; grade misclassification is varied separately. The reservation penalty persists at zero quantity and timing error. | A factorial or one-at-a-time design over the three channels; a counterfactual attribution of the reservation penalty. |

Cross-cutting items:
- **Counterfactual attribution of lock-in.** Lock-in frequencies are observations, not causal
  shares (see `docs/decision_support.md` §5).
- **Empirical grounding.** Stakeholder consultation and real data, if they become available, are
  needed before any claim about practice.
