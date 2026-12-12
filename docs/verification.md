# Verification and validation status

Structured after Sargent (2013) (S2): data validity, conceptual model validity, computerized model
verification and operational validity. **Empirical validation: NOT PERFORMED.** No industry data
or stakeholder consultation is available, and the real system is not observable by this project
(S2, PDF p8).

The owner's requirement 4 distinguishes three things kept separate here:
1. **Implementation verification**: does the code do what the design says? (§3)
2. **Conceptual plausibility**: are the assumptions reasonable and traceable? (§2)
3. **Empirical validation**: does the model match the real world? (§4: not performed)

## 1. Data validity
| Item | Status | Confidence |
|---|---|---|
| Input data | All SYNTHETIC; no empirical data are used | N/A: nothing to validate. Results are conditional on synthetic inputs |
| Generator correctness | Determinism and fingerprint tests; edge cases tested | Medium (distributional properties not yet tested statistically) |

## 2. Conceptual model validity (plausibility, not validation)
| Item | Technique | Result | Confidence |
|---|---|---|---|
| Mechanisms (sojourn, distance, direct vs hub, quality, ordering) | Literature traceability (`literature_to_design.md`) | Traced to S1 or marked independent | Medium |
| Assumptions list | Owner review (Milestone 0, Q5) | Approved, with limitations recorded | Low–medium (no domain expert) |
| Structured walkthrough | Owner reading of `model_design.md` | Pending (Milestone 1 exercise) | — |
| Pattern-level comparison with S1 | Predeclared checks PC1/PC2 | Milestone 2–3 | — |

## 3. Computerized model verification (Milestone 1)
Run on 2026-12-12 with Python 3.12, `pytest -q`: **166 passed** (see `progress.md` for the exact
command and output). Mutation check: five deliberately injected bugs (ignoring the quality check,
expiry off by one, skipping arrival accounting, over-allocating supply, ignoring the deadline)
were each caught by the suite. The code was then restored and re-tested.

| Requirement (project brief §11) | Test(s) | Status |
|---|---|---|
| Material mass conservation | `test_stock_identities_every_week`; ledger asserts every week | ✓ |
| No negative inventories | same | ✓ |
| No duplicate allocations | `test_no_over_allocation_or_duplicates` | ✓ |
| No allocation above available supply | same; runtime guard in `model._ship` | ✓ |
| No fulfilment above requested demand | same | ✓ |
| Quality compatibility | `test_every_allocation_feasible`; toy R3 | ✓ |
| Delivery deadline compliance | `test_every_allocation_feasible` | ✓ |
| Hub capacity limits | — | Milestone 2 |
| Reservation cancellation and release | — | Milestone 2 |
| Expired material handling | `test_expired_material_never_allocated_and_discarded_on_time`; toy B2 | ✓ |
| Transport and cost accounting | `test_shipment_cost_and_vehicle_accounting`, toy | ✓ |
| Multi-week transit (in-transit stock) | `test_transport_time_delays_arrival_and_respects_window`, `slow_transport` variant | ✓ |
| Deterministic reproducibility | `test_deterministic_reproducibility` (4 configs) | ✓ |
| Common random numbers / scenario immutability | fingerprint tests; `test_running_a_policy_does_not_mutate_scenario` | ✓ |
| Correct metric denominators | `test_metric_cohort_uses_posting_week`, toy, zero-demand NaN | ✓ |
| Group fairness calculations | toy group metrics; missing-group NaN | ✓ |
| Information availability / no future leakage | `test_matcher_only_sees_released_material_and_posted_requests`, `test_perturbing_future_realisations_does_not_change_past_decisions` | ✓ (P0) |
| Agent events vs system stocks | `test_agent_events_match_stocks` | ✓ |
| Drain resolves all cohort requests | `test_cohort_requests_resolved_by_end`, `test_drain_covers_latest_cohort_deadline` | ✓ |
| Hand-calculated example | `test_toy_example.py` (`docs/toy_example.md`) | ✓ |
| Extreme: zero supply, zero demand, no feasible match, D_max = 0, perfect compatibility | `test_extremes.py` | ✓ |
| Extreme: unlimited / zero hub capacity | — | Milestone 2 |

The invariant tests run on a grid of 4 configurations (default, less-structured, slow transport,
tight) × 3 test seeds (101–103, disjoint from experiment seeds) × 2 priority rules (FIFO, EDF).

## 4. Operational validity
| Item | Status |
|---|---|
| Comparison with real system data | **NOT PERFORMED**: no data |
| Comparison with other models | Pattern-level only (PC1/PC2 vs S1), planned; this does not count as validation |
| Model behaviour exploration / sensitivity | Milestone 3 |
