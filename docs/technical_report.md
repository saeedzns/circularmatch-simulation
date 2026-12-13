# CircularMatch technical report: interpreting the frozen Milestone 3 results

> All data are SYNTHETIC; empirical validation was NOT performed. The results describe how *this
> model* behaves under its implemented rules; they are not evidence about real reservation
> platforms or regional hubs. Numbers come from the frozen final evaluation (commit e908ec4,
> seeds 10001–10200, n = 200 paired environments). See `docs/results.md` and `docs/errata.md`.

Every statement below is tagged:
- **[Observed]** — a value read from the frozen outputs;
- **[Plausible]** — a mechanism that is consistent with the observations and with the model's
  rules, but has not been isolated by an experiment;
- **[Untested]** — an explanation that the current outputs cannot speak to.

No new simulation experiment was run for this report. Two descriptive tables (hub utilisation, §3)
were computed from the existing frozen `replications.csv.gz`.

## 1. Why early reservation can reduce fulfilment under the implemented rules

**What was observed**
- [Observed] Reservation effect, reference scenario: −2.74 pp, 98.33% CI [−3.05, −2.44].
  - It is negative in 98% of environments and in all 39 tested scenarios.
  - It ranges from −0.70 pp (25 km maximum distance) to −5.60 pp (demand shock with longer
    delays).
- [Observed] The penalty grows with the bundled forecast error (quantity σ and supply delay):
  −1.28, −1.72, −2.74 and −4.70 pp at 0×, 0.5×, 1× and 2×.
  - At 0× it is still negative. That condition removes quantity and timing error only; grade
    misclassification (probability 0.15) is still present.
- [Observed] About 19.5% of reserved tonnes were cancelled under P1:
  - timing 7.8%;
  - quantity 5.3%;
  - deadline 4.3%;
  - quality 2.1%.
- [Observed] Under P1 about 2.1 requests per environment had at least one *binding* lock-in
  event: material reserved for another request would otherwise have been feasible for them that
  week. In about 70 further events per environment, the material reserved elsewhere would have
  been infeasible anyway.

**How the implemented rules can produce a penalty** [Plausible, none isolated]
- *Commitment on announced, not realised, information.* A reservation fixes a batch-to-request
  pairing before the batch is released. When the realised batch differs from the announcement,
  the reservation is cancelled, and the cancelled tonnes reopen only at that point. Under
  reactive matching, the same tonnes would have been matched against all open requests at
  release.
- *Material held for one request is unavailable to others.* While a reservation is active, its
  tonnes cannot serve another request, even one that could use them now. The binding lock-in
  events are direct observations of this situation.
- *Ordering.* Reservations are made in request-priority order on announced information.
  Reactive matching works on released material, oldest release first. The two procedures can
  produce different pairings, and the model does not guarantee that the reservation pairing
  serves at least as many tonnes.

**What is not known** [Untested]
- **How much** each of these mechanisms contributes to the −2.74 pp. The frequencies of lock-in
  events and cancellations are not causal shares. Attributing the penalty would need
  counterfactual runs, for example with lock-in removed or with cancellations reopened earlier,
  under a new protocol.
- Whether the penalty would remain under other reservation designs (flexible cancellation,
  reserving hub stock, different priority). Those designs were not part of the frozen experiment.
- Which mechanism dominates is deliberately left open here. It is the subject of the owner's
  independent Milestone 3 exercise (`docs/exercises/milestone3.md`).

## 2. Why regional hubs can improve fulfilment while increasing system costs

**What was observed**
- [Observed] The hub effect is +4.86 pp, 98.33% CI [+4.48, +5.26], positive in 100% of
  environments.
- [Observed] Hubs lower the discard share by about 5 pp (hub contrast, 95% CI [−5.35, −4.61]).
- [Observed] Hubs raise cost considerably. Reference means per environment, synthetic EUR, P0 →
  P2:
  - cohort cost 14,064 → 17,684;
  - fixed-window system cost 14,019 → 38,145 (about 2.7×);
  - whole-run cost 23,046 → 61,301.
  - Unattributed hub cost is 32,496, of which 28,175 (≈87%) is for material that was moved to a
    hub, stored and later **discarded** without serving any request, and 4,320 is for stock still
    in hubs at the end of the run.
- [Observed] Higher hub costs remove the benefit: +1.16 pp at 2× and +0.03 pp at 4×. At 4×, the
  unattributed hub cost for P2 is still about 79,000 EUR per environment.

**Mechanism** [Plausible; the first two points are built into the model's rules]
- Hubs give material a second, longer storage period (12 weeks instead of 4 on site). They also
  split a long trip into two legs, each within the maximum distance. Material that has no
  matching request when it is released can therefore wait for a later request, reaching
  requests that are farther away or later in time.
- The cost increase follows from the routing rule. In the last shippable week, P2 sends *all*
  unmatched material to a hub with spare capacity. The rule does not check whether a later
  request is likely, or whether the accumulated handling and storage cost will still fit under
  requests' cost caps. Much of the routed material is never used, which explains why most hub
  cost is unattributed and why higher hub costs remove the benefit while the cost remains
  (hub lots then exceed the cost caps).

**Not established** [Untested]
- Whether a cost-aware admission rule would keep most of the benefit at lower cost. That is a
  roadmap item and needs a new protocol.

## 3. Why finite hub capacity may create inventory congestion (PC1)

**What was observed** (P2; the P3 results are similar)

| Hub storage (weeks) | Fulfilment change from the previous level (pp, 95% CI) | Hub utilisation | Tonnes routed to hubs | Unlimited capacity: fulfilment change |
|---|---|---|---|---|
| 6 | – | 0.28 | 1,618 | – |
| 12 (reference) | +0.69 [+0.50, +0.89] | 0.48 | 1,489 | +0.99 [+0.83, +1.16] |
| 18 | −0.29 [−0.42, −0.17] | 0.62 | 1,313 | +0.10 [+0.06, +0.16] |
| 24 | −0.47 [−0.59, −0.36] | 0.71 | 1,147 | 0.00 [0.00, +0.01] |

- Utilisation and routed tonnes are means per environment, routed tonnes counted over evaluation
  weeks.
- With unlimited capacity, routed tonnes stay at about 1,687 t at every storage duration. In this
  test, longer storage never lowered fulfilment.
- **PC1 is therefore not consistent at finite capacity** with the pattern reported in the
  literature (S1). It is consistent with unlimited capacity. Remember that the PC1 rule was
  formulated *after* the development results were seen.

**Mechanism** [Plausible]
- Capacity counts stock on hand plus stock in transit. Longer storage keeps older lots in the
  hub, which fills it, so less newly released material can be admitted. Fewer fresh lots are
  then available for later requests.
- The rising utilisation, the falling admissions, and the absence of the decline with unlimited
  capacity are all consistent with this congestion explanation.

**Not established** [Untested]
- That congestion is *the* cause. No experiment isolated it, for example by holding admissions
  fixed. Other capacity-related interactions cannot be excluded.

## 4. Why more coordination does not necessarily improve performance

**What was observed**
- [Observed] P3 (reservation and hubs) had a fulfilment share of 0.494, below P2 (hubs only, 0.529).
- [Observed] The interaction is −1.59 pp, 98.33% CI [−1.88, −1.31]. Adding reservation costs
  more fulfilment with hubs (P3 − P2 = −3.5 pp) than without them (P1 − P0 = −1.9 pp).
- [Observed] The interaction is negative or practically zero in every tested scenario; no
  scenario showed complementarity.

**Mechanism** [Plausible]
- The two mechanisms act on the same tonnes. Reservations commit material directly to specific
  requests. In P3 those tonnes are no longer available to be routed to a hub and matched later.
- When a reservation is cancelled late, the material may also be too close to its on-site expiry
  to be routed usefully.
- Adding a coordination instrument therefore changes the material flows that the other
  instrument relies on; the effects do not simply add up.

**Not established** [Untested]
- Whether *integrated* coordination (hub-mediated reservations, joint optimisation) would behave
  differently. P3 is deliberately not integrated, so this result speaks only to combining the
  two rules as implemented.

## 5. Why the fairness evidence remains inconclusive

- [Observed] Small contractors had *higher* quantity fulfilment than large ones under every
  policy, by about 8–9 pp (signed disparity small − large: P0 8.85, P1 8.75, P2 8.73, P3 8.06).
- [Observed] The policy effects on that disparity have 95% CIs that include 0 and extend beyond
  ±1 pp:
  - reservation −0.38 [−1.16, +0.40];
  - hub −0.40 [−1.07, +0.28];
  - interaction −0.57 [−1.24, +0.06].

  The data neither show a change nor rule out a change of about 1 pp.
- **Confounding by design.** Small contractors place smaller requests (about 27 small vs 55
  large requests per environment), and smaller requests are easier to fill completely.
  Contractor size and request size cannot be separated in this design. The stratified table has
  only 57–75 small-contractor requests per high-quantity cell across 200 environments.
- **Scope.** No fairness-aware policy was tested, and the disparity metric is one of many
  possible ones. **No policy is shown to be fair or unfair**, and no fairness property is
  claimed.

## 6. Limitations that apply throughout
- Synthetic parameters, no stakeholder input, empirical validation not performed.
- P1 is direct-only and uses announced information; P3 has no hub-mediated reservations. P2's
  routing is cost-blind.
- The warm-up of 24 weeks is an approximation. The forecast sweep is bundled. Lock-in does not
  include blocking at the announcement stage.
- About 114 exploratory 95% CIs are unadjusted for multiplicity.
- The pattern checks are diagnostics, not validation. The PC1 rule is post hoc.
- The `protocol-v1` git tag exists locally; pushing it was refused, so the frozen identity
  is the commit hash e908ec4 (see `docs/progress.md`).
