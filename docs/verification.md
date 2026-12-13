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
| Pattern-level comparison with S1 (not validation) | Predeclared checks PC1/PC2, development seeds 1–50 (`experiment_protocol.md` §11) | Development (seeds 1–50) and final (seeds 10001–10200) agree: PC2 consistent. PC1 **not consistent** at the default hub capacity (final P2: 12→18 weeks −0.29 pp, 18→24 −0.47 pp); consistent with unlimited capacity. Congestion at capacitated hubs is a plausible, not established, explanation. PC1 rule formulated post hoc. Model not tuned. See `results.md` §6 | Low–medium |

## 3. Computerized model verification (Milestones 1–2)
Milestone 1 (2026-12-12): `pytest -q` → 166 passed; five injected bugs each caught.

Milestone 2 (2026-12-12): `pytest -q` → see `progress.md` for the exact count and output. Mutation
check: eight injected bugs in the reservation and hub logic (cutting the earliest instead of the
latest reservation on a quantity shortfall, skipping the quality check at release, ignoring hub
capacity, ignoring the strict hub rule, leaving storage out of the hub unit cost, routing one week
early, using a stale believed release week, not charging storage). In the first pass, seven were
caught and the stale-belief bug **was not**; a targeted test
(`test_overdue_announced_batch_is_believed_to_release_from_now_on`) was added, after which all
eight were caught. The code was restored and re-tested after each mutation.

| Requirement (project brief §11) | Test(s) | Status |
|---|---|---|
| Material mass conservation | `test_stock_identities_every_week`; ledger asserts every week | ✓ |
| No negative inventories | same | ✓ |
| No duplicate allocations | `test_no_over_allocation_or_duplicates` | ✓ |
| No allocation above available supply | same; runtime guard in `model._ship` | ✓ |
| No fulfilment above requested demand | same | ✓ |
| Quality compatibility | `test_every_delivery_feasible`; toy R3 | ✓ |
| Delivery deadline compliance | `test_every_delivery_feasible` | ✓ |
| Hub capacity limits | `test_hub_capacity_never_exceeded_any_week` (every week, capacities 0/15/120), `test_relaxed_rule_uses_second_hub_when_nearest_is_full`, toy2 | ✓ |
| Reservation cancellation and release | `test_quantity_shortfall_cancels_latest_reservation_first`, `test_cancelled_demand_reopens_and_is_served_reactively_same_week`, `test_delay_beyond_deadline_cancels_and_frees_material`, `test_late_release_inside_horizon_cancels_on_timing`, `test_reservation_tags_bounded_every_week`, reservation closure accounting in `test_invariants.py`, toy2 (P1, P3) | ✓ |
| Reservations use announcements only | spy on reserve inputs in `test_leakage.py`; `test_overdue_announced_batch_is_believed_to_release_from_now_on` | ✓ |
| Hub two-leg feasibility and cost | `test_every_delivery_feasible` (recomputes hub unit cost per leg), `test_hub_extends_spatial_reach_via_two_legs`, `test_toy2_hub_lot_unit_cost_in_explanation` | ✓ |
| Strict vs relaxed hub rule | `test_relaxed_rule_uses_second_hub_when_nearest_is_full`; `small_strict_hubs` invariant variant | ✓ |
| Policy nesting (equivalences) | zero hub capacity: P2 = P0 and P3 = P1; announcement at release: P1 = P0 and P3 = P2 (shipments identical apart from the policy label) | ✓ |
| Expired material handling | `test_expiry_exact`; toy B2 | ✓ |
| Transport and cost accounting | `test_shipment_cost_and_vehicle_accounting`, toy | ✓ |
| Multi-week transit (in-transit stock) | `test_transport_time_delays_arrival_and_respects_window`, `slow_transport` variant | ✓ |
| Deterministic reproducibility | `test_deterministic_reproducibility` (4 configs) | ✓ |
| Common random numbers / scenario immutability | fingerprint tests; `test_running_a_policy_does_not_mutate_scenario` | ✓ |
| Correct metric denominators | `test_metric_cohort_uses_posting_week`, toy, zero-demand NaN | ✓ |
| Group fairness calculations | toy group metrics; missing-group NaN | ✓ |
| Information availability / no future leakage | spies on match and reserve inputs; `test_perturbing_future_realisations_does_not_change_past_decisions` (all four policies, cut-offs 20 and 40) | ✓ (P0–P3) |
| Agent events vs system stocks | `test_agent_events_match_stocks` | ✓ |
| Drain resolves all cohort requests | `test_cohort_requests_resolved_by_end`, `test_drain_covers_latest_cohort_deadline` | ✓ |
| Hand-calculated examples | `test_toy_example.py` (part 1, P0); `test_toy2_hand_calculation` (part 2, P0–P3) | ✓ |
| Extreme: zero supply, zero demand, no feasible match, D_max = 0, perfect compatibility | `test_extremes.py` | ✓ |
| Random streams: identical exogenous events for all policies; no feedback from decisions | `test_all_policies_see_identical_exogenous_events_and_cannot_alter_them`, fingerprint tests | ✓ |
| Random streams: longer horizon preserves earlier events; policy-side parameters do not regenerate events; common random numbers in sensitivity changes | `tests/test_scenario_randomness.py` | ✓ |
| Cost attribution identity (cohort + other requests + unattributed hub = whole run); drain deliveries counted | `tests/test_costs_fairness.py` | ✓ |
| Reservation horizon; lock-in diagnostic (binding vs independently infeasible; no effect on decisions) | `tests/test_costs_fairness.py` | ✓ |
| Experimental analysis: hand-calculated contrasts, pairing, exclusions, paired bootstrap, confidence levels, replication formula, runner immutability, final-seed guard, reproducibility | `tests/test_analysis_experiments.py` | ✓ |
| Pre-freeze (M3): warm-up 24, horizon levels, shock window, supply/demand ratio in expected tonnes, discarded vs end-of-run hub costs, 1 pp interpretation, coverage at 98.333%, final guards (exact frozen commit, spec correspondence, no re-run) | `tests/test_protocol_freeze.py` | ✓ |
| Extreme: unlimited / zero hub capacity | `test_unlimited_hub_capacity_routes_everything_reachable`; zero-capacity equivalence tests | ✓ |

The invariant tests run on a grid of 5 configurations (default, less-structured, slow transport,
tight, small strict hubs with 50% grade misclassification) × 3 test seeds (101–103, disjoint from
experiment seeds) × 4 policies (P0–P3), with EDF in addition for P0 and P3.

## 4. Operational validity
| Item | Status |
|---|---|
| Comparison with real system data | **NOT PERFORMED**: no data |
| Comparison with other models | Pattern-level only (PC1/PC2 vs S1), run on final seeds (`results.md` §6); this does not count as validation |
| Model behaviour exploration / sensitivity | Frozen final evaluation run (commit e908ec4, 200 seeds, 39 scenarios); results in `results.md`. Behaviour exploration of the model, not validation |

## 5. Verification of the presentation, explanation and dashboard layers (Milestones 4–5)
These checks concern software correctness of layers built *on top of* the frozen results. They
are not model validation.

| Item | Technique | Result |
|---|---|---|
| Frozen results unchanged | SHA-256 of all 79 result files, recorded before any presentation work (`results/checksums/frozen_results.sha256`), plus the run manifest hashes; re-checked by tests, by `cli verify-frozen` and in CI | Unchanged (see `progress.md` for the run) |
| Presented estimates equal frozen estimates | `presentation.verify_against_frozen` (all 117 primary and 18 secondary rows; tolerance 1e-12 after unit scaling) | Equal |
| Corrected interpretation labels | Tests: share metrics keep the original category; the 6 EUR/t and tonne-km rows get "no practical threshold defined" | Pass |
| Observe-only audit | `AuditedModel` vs `CircularMatchModel` for P0–P3: shipments, events and all metrics identical | Pass |
| Protected seeds | Exploratory functions and the dashboard refuse seeds 10001–10200 | Pass |
| Dashboard | Headless `streamlit.testing` for all six sections (no exceptions or errors); displayed confirmatory estimates and CIs equal the frozen values; protected-seed refusal; screenshots of the running app (`docs/img/`) | Pass |
