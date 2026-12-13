# Milestone 4: responsible decision support

> All data are SYNTHETIC. This milestone **interprets** the frozen Milestone 3 findings and
> explains individual simulated decisions. It does not add policies, optimisation or
> fairness-aware allocation, and it does not change the frozen evaluation.
> **This is not a Responsible-AI compliance assessment** under any regulation or standard.
> Fairness is described here; it is not claimed to be achieved.

Code: `src/circularmatch/explain.py` (tests: `tests/test_explain.py`) and
`src/circularmatch/presentation.py`.

## 1. Two kinds of output, kept apart

| | Frozen-benchmark summaries | Exploratory explanations |
|---|---|---|
| Source | Immutable files of run `final-20261213T011338Z-e908ec4` | New runs of the frozen model code on new synthetic environments |
| Seeds | 10001–10200 (read only) | Default from 900001. **Seeds 10001–10200 are refused** (`check_interactive_seed`) |
| Functions | `policy_effect_summary`, `tradeoff_table`, `group_summary_frozen` | `run_audited`, `explain_request`, `explanation_text`, `cancellation_table`, `lockin_summary`, `group_comparison`, `compare_policies` |
| Status | Confirmatory (reference contrasts) or exploratory, as in the protocol | Illustrative only; not part of the benchmark and no CIs claimed |

## 2. Structured allocation explanations
Every shipment already carries a structured `explanation` record, created when the decision is
made:
- the decision type (reactive match, reservation fulfilment, routing);
- the criteria checked (distance, arrival week, grades, window, unit cost);
- the supplier rank among feasible sources;
- the number of feasible sources;
- the priority rule;
- the rejected same-category sources, by reason.

`explain_request` combines these with three further sources:
- the request's reservations, their final status and each cancellation, with a plain-language
  reason;
- the **pre-matching audit** (below): in how many matching rounds the request had open need, in
  how many no same-category source was feasible, and the rejection reasons;
- lock-in records for the request.

`explanation_text` turns the structured record into sentences, ordered by week. No text is
generated beyond what the record contains.

**Pre-matching audit (`AuditedModel`).**
- The frozen model records rejection reasons only for requests that received an allocation.
  To explain rejected or unmet requests, `AuditedModel` adds an observe-only hook: before each
  matching step it re-checks every same-category source against every open request with the
  same `assess` function, records the result, and then runs the unchanged matching code.
- A test confirms that shipments, events and all metrics are identical to the frozen model for
  P0–P3.
- Counts are per source and round. One source can fail several criteria, so the counts are not
  tonnes or requests.

## 3. Reasons for rejected allocations

| Code | Meaning |
|---|---|
| `category` | different material category |
| `quality` | inspected grade below the request's minimum |
| `distance` | beyond the maximum transport distance |
| `too_early` / `too_late` | would arrive outside the request window |
| `cost` | delivered unit cost above the request's cost cap (hub lots carry their accumulated handling and storage cost) |
| `strict_hub_rule` | hub is not the request's nearest hub (strict-rule scenario only) |
| `announced_quality`, `expected_timing`, `beyond_reservation_horizon` | reservation-stage checks on *announced* information |

## 4. Reservation cancellations
Possible reasons (`CANCEL_TEXT`):
- timing;
- quality;
- quantity (latest reservations are cut first);
- deadline;
- on-site expiry;
- request already closed.

Frozen reference results, as a share of reserved tonnes (P1):
- timing 7.8%;
- quantity 5.3%;
- deadline 4.3%;
- quality 2.1%.

## 5. Binding reservation lock-in: observation, not causal attribution
- A **binding lock-in event** means the following: in a matching round, a request had
  unreserved need, and material reserved for *another* request would have passed every
  criterion for it.
- Frozen reference result: about 2.1 requests per environment under P1 had at least one such
  event. In about 70 further events per environment, the material reserved elsewhere would have
  been infeasible anyway.
- **These counts are observations. They do not estimate how much of the −2.74 pp reservation
  effect lock-in causes.** An attribution would need a counterfactual comparison (for example,
  the same environments with the lock-in removed), which was not part of the frozen protocol and
  has not been run. Blocking at the announcement stage is not detected at all.

## 6. Group-level outcome comparisons
`group_summary_frozen` (frozen reference) and `group_comparison` (one exploratory run) report
the following for small and large contractors:
- the number of requests;
- fulfilment;
- failure rate;
- waiting time;
- lock-in;
- cancellation shares.

Every display carries `FAIRNESS_CAVEAT`:
- contractor size is confounded with request quantity by design;
- the policy effects on the small-minus-large disparity are **inconclusive** in the frozen
  evaluation;
- no policy is shown to be fair or unfair.

## 7. Uncertainty-aware policy summaries
`policy_effect_summary` turns each frozen contrast into a statement containing:
- the estimate;
- the CI with its level (98.33% Bonferroni for the reference);
- the 1 pp interpretation category;
- the share of environments with the same sign.

Each statement adds that the CI describes the mean, not single environments.

## 8. Cost and environmental trade-offs
`tradeoff_table` lists, per policy, side by side with differences to P0:
- fulfilment;
- discard share;
- cohort cost;
- fixed-window system cost;
- unattributed hub cost;
- tonne-km;
- hypothetical CO₂e.

There is no ranking and no weighted score. `NO_RECOMMENDATION` states that no policy is
recommended as universally best.

## 9. Limits of this milestone
- The explanations describe the *model's* rules. They are not validated explanations of
  real-world decisions.
- Exploratory runs use the frozen model code on new seeds. They are demonstrations, not
  additional evidence, and no new scientific experiment was performed.
- There is no counterfactual attribution of the reservation penalty and no fairness
  intervention.
