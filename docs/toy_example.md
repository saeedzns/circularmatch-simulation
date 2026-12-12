# Hand-calculated toy example (P0, FIFO)

Reproduce: `python -m circularmatch.cli toy`. Asserted in `tests/test_toy_example.py`.
SYNTHETIC values chosen so every number can be checked by hand.

## Inputs
Parameters: D_max = 50 km, on-site sojourn = 2 weeks, transport 0.10 €/tkm, same-week delivery,
payload 25 t, empty return factor 1 (vehicle-km = trips × distance × 2). Evaluation cohort =
requests posted in weeks 0–2 (warm-up 0, evaluation 3 weeks). The model runs weeks 0–5.

| Batch | Category | Location | Released | Tonnes | Grade | Handling €/t | Expiry week (exclusive) |
|---|---|---|---|---|---|---|---|
| B1 | structural | (0, 0) | 1 | 30 | 3 | 5 | 3 |
| B2 | interior | (10, 0) | 2 | 10 | 2 | 4 | 4 |

| Request | Group | Category | Location | Posted | Window | Tonnes | Min grade | Max €/t |
|---|---|---|---|---|---|---|---|---|
| R1 | small | structural | (30, 40) | 0 | [0, 3] | 20 | 2 | 15 |
| R2 | large | structural | (0, 30) | 1 | [1, 4] | 20 | 3 | 10 |
| R3 | small | interior | (10, 10) | 1 | [2, 2] | 15 | 3 | 20 |

## Feasibility by hand
- B1→R1: distance √(30²+40²) = 50 km ≤ 50 ✓; grade 3 ≥ 2 ✓; unit cost 5 + 0.10×50 = 10 ≤ 15 ✓.
- B1→R2: distance 30 km ✓; grade 3 ≥ 3 ✓; unit cost 5 + 3 = 8 ≤ 10 ✓.
- B2→R3: grade 2 < 3 ✗ (quality). No other interior supply, so R3 is infeasible.

## Week by week
| Week | Events |
|---|---|
| 0 | R1 posted. No supply. |
| 1 | R2, R3 posted; B1 released (30 t). FIFO: R1 (posted 0) before R2 (posted 1). R1 gets 20 t from B1 (arrives week 1; waits 1 − 0 = 1 week). R2 gets the remaining 10 t (wait 0). B1 is exhausted. |
| 2 | B2 released (10 t). R2 has no structural supply left; R3 rejects B2 on quality. |
| 3 | R3 closes (3 > deadline 2): **15 t unmet**. B1 expiry is irrelevant (already exhausted). |
| 4 | B2 reaches its expiry week (2 + 2 = 4): **10 t discarded**. |
| 5 | R2 closes (5 > deadline 4): **10 t unmet**. |

## Expected results
| Metric | Calculation | Value |
|---|---|---|
| Requested (cohort) | 20 + 20 + 15 | 55 t |
| Delivered | 20 + 10 | 30 t |
| Fulfilment share (quantity) | 30 / 55 | 0.5455 |
| Request-level mean fulfilment | (1 + 0.5 + 0) / 3 | 0.5 |
| Fully served requests | R1 only: 1 / 3 | 0.3333 |
| Allocation failure rate | R3 only: 1 / 3 | 0.3333 |
| Unmet | 15 + 10 | 25 t |
| Released / discarded / discard share | 40 / 10 / 10 ÷ 40 | 0.25 |
| Tonne-km | 20×50 + 10×30 | 1300 |
| Vehicle-km | 1 trip×50×2 + 1 trip×30×2 | 160 |
| Transport cost | 0.10 × 1300 | 130 € |
| Handling cost | 5 × 30 | 150 € |
| Mean wait per delivered tonne | (20×1 + 10×0) / 30 | 0.667 weeks |
| Small group fulfilment (qty) | R1+R3: 20 / 35 | 0.5714 |
| Large group fulfilment (qty) | R2: 10 / 20 | 0.5 |
| Absolute disparity (qty) | 0.5714 − 0.5 | 0.0714 |
| Request-level disparity | small (1+0)/2 = 0.5 vs large 0.5 | 0 |

Interpretation: the qty-weighted disparity (0.07) and the request-level disparity (0) disagree.
This is exactly the situation Q4 anticipates. The gap comes from R3 being *infeasible* (a quality
requirement), not from a size-based priority. A disparity alone is not evidence of unfairness.

Stock check at week 5: released 40 = on site 0 + in transit 0 + delivered 30 + discarded 10 ✓;
posted 55 = open 0 + in transit 0 + delivered 30 + unmet 25 ✓.
