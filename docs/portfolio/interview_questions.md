# Interview preparation: questions to practise (answers deliberately not provided)

Prepare your own answers. The "where to look" pointers show where the evidence is; they are not
answers.

## A. Research methodology
1. Why a 2 × 2 factorial design rather than comparing four policies pairwise? What does the
   interaction contrast estimate? *(experiment_protocol.md §8)*
2. What are common random numbers, and how did the scenario generator guarantee that all
   policies saw identical events? *(model_design.md, random streams)*
3. Why a paired percentile bootstrap? What does the CI describe: the mean effect or single
   environments? *(results.md §2)*
4. Why Bonferroni at 98.33%, and why only for the reference scenario?
5. How was n = 200 chosen, and why was it fixed before the final run? What assumption does the
   chi-square upper bound make? *(protocol §7)*
6. What is a smallest effect of practical interest? Why is "small" not the same as
   "equivalent"? *(protocol §8, errata E2)*
7. Why have a warm-up and a drain period? What would go wrong without them? *(protocol §3)*
8. What is the difference between verification, a pattern-level check and empirical validation
   (Sargent 2013)? *(verification.md)*
9. Why were the outputs frozen and checksummed, and how was a presentation error corrected
   without touching them? *(errata.md)*
10. What makes a dashboard run "exploratory", and why are seeds 10001–10200 refused there?

## B. Critical questions about assumptions and limitations
1. All parameters are synthetic. What, if anything, can a decision-maker learn from this model?
2. Reservation hurt even with zero quantity and timing error. Which model rules could produce
   that? Would a real platform share those rules? *(technical_report.md §1 — and see your own
   Milestone 3 exercise)*
3. P3 has no hub-mediated reservations. Is "P3 worse than P2" therefore a fair verdict on
   combining the two ideas?
4. Hub routing ignores cost. How much of the hub cost result is an artefact of that rule?
5. PC1 disagreed with S1. Why should we trust any other result if a literature pattern is not
   reproduced? Why is the congestion explanation only plausible?
6. The PC1 consistency rule was formulated after the development results were seen. Why does
   that matter?
7. Small contractors were better served. Why does that not show that the system is fair?
8. About 114 exploratory 95% CIs: how many would you expect to exclude zero by chance?
9. Lock-in events are rare. Can you conclude that lock-in explains little of the penalty?
   *(decision_support.md §5)*
10. What is the single most important threat to validity, in your view, and how would you
    address it with real data or stakeholders?
11. The project is AI-assisted. Which parts can you explain and defend without the assistant,
    and which can you not yet?
