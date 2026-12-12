# Hand-calculated toy examples

# Part 1: reactive matching (P0, FIFO)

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


# Part 2: reservation and hubs (P0, P1, P2, P3)

Reproduce: `python -m circularmatch.cli toy2 --policy P0` (or P1, P2, P3). Asserted in
`tests/test_hubs_reservations.py::test_toy2_hand_calculation`. SYNTHETIC values chosen so that
each policy changes something that can be checked by hand.

## Inputs
D_max = 40 km on **every leg**, on-site sojourn 3 weeks, transport 0.10 €/tkm, same-week delivery,
payload 25 t, vehicle-km = trips × distance × 2. One hub **H0 at (40, 0)**: capacity 15 t, hub
sojourn 6 weeks, inbound and outbound handling 1 €/t each, storage 0.5 €/t per week (charged at
the end of each week on hub inventory). Cohort: requests posted in weeks 0–5 (all four).
Both batches are at (0, 0), announced in week 0 with the correct quantity and release week,
handling 2 €/t. Every request has a cost tolerance of 30 €/t.

| Batch | Category | Released | Tonnes | Announced grade | Inspected grade | Shippable weeks |
|---|---|---|---|---|---|---|
| B1 | structural | 2 | 20 | 3 | 3 | 2, 3, 4 (expiry 5) |
| B2 | envelope | 1 | 10 | 3 | **2** | 1, 2, 3 (expiry 4) |

| Request | Group | Category | Location | Posted | Window | Tonnes | Min grade | Distance from (0,0) |
|---|---|---|---|---|---|---|---|---|
| R1 | large | structural | (30, 0) | 0 | [4, 8] | 20 | 2 | 30 km |
| R2 | small | structural | (0, 30) | 2 | [2, 3] | 10 | 1 | 30 km |
| R3 | small | envelope | (80, 0) | 0 | [5, 7] | 10 | 2 | **80 km > 40** (direct infeasible) |
| R4 | small | envelope | (10, 0) | 0 | [1, 2] | 5 | 3 | 10 km |

Direct unit costs: 2 + 0.1 × 30 = 5 €/t (R1, R2), 2 + 0.1 × 10 = 3 €/t (R4). Via the hub to R3:
site → H0 is 40 km ✓ and H0 → R3 is 40 km ✓.

## P0: reactive, no hubs
| Week | Events |
|---|---|
| 1 | B2 released (grade 2). R4 needs grade 3 ✗ (quality); R3 is 80 km away ✗ (distance). |
| 2 | R2 posted; B1 released. FIFO tries R1 first, but arrival 2 < earliest 4 (too early). R2 gets **10 t** of B1. |
| 3 | R4 closes (3 > 2): **5 t unmet**. |
| 4 | B2 expires: **10 t discarded**. R1 gets the remaining **10 t** of B1. |
| 8, 9 | R3 closes (10 t unmet); R1 closes (10 t unmet). |

## P1: early reservation
| Week | Events |
|---|---|
| 0 | Reservation uses announced data only. R1 ← B1: ship week 4 gives arrival 4 in [4, 8], announced grade 3 ≥ 2 → **reserve all 20 t**. R3 ← B2: 80 km ✗. R4 ← B2: ship week 1, announced grade 3 ≥ 3 → **reserve 5 t**. |
| 1 | B2 released and inspected: grade 2 < 3 → R4's reservation **cancelled (quality)**. R4 re-opens but B2 still fails quality. |
| 2 | R2 posted, B1 released, but all 20 t are reserved for R1, so R2 gets **nothing**. |
| 3 | R4 closes: 5 t unmet. |
| 4 | B2 discarded (10 t). Reservation fulfilled: R1 gets **20 t** (one truck). R2 closes: 10 t unmet. |

## P2: hubs, no reservation
Same as P0 up to week 2. Then:
| Week | Events |
|---|---|
| 3 | B2 is in its last shippable week (expiry 4 − 1), unreserved and unmatched → **routed to H0** (40 km, 15 t spare). Sunk cost of the hub lot = origin handling 2 + inbound 1 + leg-1 transport 4 = **7 €/t**. End-of-week storage 0.5 × 10 = 5 €. |
| 4 | R1 gets 10 t of B1 directly. Hub lot → R3 would arrive 4 < earliest 5 (too early). Storage 5 €. |
| 5 | Hub lot → R3: grade 2 ≥ 2, 40 km, unit cost 7 + 0.5 × (5 − 3) + 1 + 0.1 × 40 = **13 ≤ 30** → **10 t delivered**. Hub empty. |

## P3: reservation and hubs
Week 0 to 2 as P1; week 3 B2 (whose R4 reservation was cancelled) goes to H0; week 4 R1 gets
20 t; week 5 H0 → R3 10 t.

## Expected results
| Metric | P0 | P1 | P2 | P3 |
|---|---|---|---|---|
| Delivered (t) | 20 | 20 | 30 | 30 |
| Fulfilment share (qty, ÷ 45) | 0.4444 | 0.4444 | 0.6667 | 0.6667 |
| Small group (÷ 25) | 10 → 0.4 | 0 → 0 | 20 → 0.8 | 10 → 0.4 |
| Large group (÷ 20) | 10 → 0.5 | 20 → 1.0 | 10 → 0.5 | 20 → 1.0 |
| Discarded (t) | 10 | 10 | 0 | 0 |
| Tonne-km | 300 + 300 = 600 | 600 | 600 + 400 + 400 = 1400 | 1400 |
| Vehicle-km | 2 trips × 60 = 120 | 1 × 60 = 60 | 120 + 80 + 80 = 280 | 60 + 160 = 220 |
| Transport cost (€) | 60 | 60 | 140 | 140 |
| Handling cost (€) | 2 × 20 = 40 | 40 | 40 + 20 + 10 + 10 = 80 | 80 |
| Hub storage cost (€) | 0 | 0 | 5 + 5 = 10 | 10 |
| Logistics cost (€) | 100 | 100 | 230 | 230 |
| Reserved / cancelled (t) | — | 25 / 5 (quality) | — | 25 / 5 |
| Mean hub inventory, weeks 0–5 (t) | NaN | NaN | (10 + 10) / 6 = 3.333 | 3.333 |

Stock check (P2, end of run): released 30 = on site 0 + to hub 0 + hub 0 + in transit 0 +
delivered 30 + discarded 0 ✓; posted 45 = open 0 + in transit 0 + delivered 30 + unmet 15 ✓.

## What this toy shows (and does not show)
- **Hubs** (P2, P3) save B2 from being discarded and **extend spatial reach**: R3 is 80 km away,
  beyond D_max, but two 40 km legs are each feasible. The cost is extra transport, handling and
  storage (230 vs 100 €).
- **Reservation** (P1, P3) does not change *total* reuse here. It changes *who* is served:
  R1 (large, posted early, deadline late) reserves all of B1 before R2 (small, urgent) is even
  posted. This is the trade-off in owner answer Q3. It is a property of this hand-built case,
  not evidence about how reservation affects groups in general; that is a Milestone 3 question.
- **Announced grades can be wrong**: R4's reservation was cancelled when B2's inspected grade
  turned out lower.
- In this toy the reservation and hub effects on fulfilment add up exactly (interaction 0). That
  is a consequence of the hand-built numbers, not a general finding.
