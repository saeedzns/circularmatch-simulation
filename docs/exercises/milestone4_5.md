# Milestones 4–5 independent exercises (owner)

Do these without AI help. Record your attempts in `docs/owner_contributions.md`. **No solutions
are provided.** Never use the final evaluation seeds (10001–10200) for anything except reading
the frozen results.

## Programming
1. **Read the frozen data yourself.** Using only pandas, load
   `results/final/final-20261213T011338Z-e908ec4/replications.csv.gz`. Recompute the
   per-environment reservation contrast for the `reference` scenario and its mean, and check it
   against `effects.csv`. Write down every step where you could have made an error.
2. **Explain one request.** Run `circularmatch.explain.run_audited(seed=900002, policy="P1")`.
   Pick one request that was *not* fully met. By reading `model.events`, `model.shipments` and
   `model.lockin_records` directly (not `explain_request`), reconstruct why. Then compare your
   account with `explanation_text`.
3. **Write a test.** Add a test that would fail if the dashboard ever showed a sensitivity
   estimate that differs from `effects.csv`. Run it, then deliberately break the app (in a
   scratch copy) to show that the test catches the change.

## Statistics
4. **Bootstrap by hand.** For the reference hub contrast, write your own paired percentile
   bootstrap (2,000 resamples, any seed). Compare your 95% CI with the frozen exploratory
   intervals. Explain why the confirmatory CI is wider than yours.
5. **Multiplicity.** Of the 114 exploratory estimates, count how many have 95% CIs that exclude
   zero. Estimate how many of those could arise by chance if no effects existed, and say what
   assumption that calculation needs.
6. **Confounding.** Using `fairness_stratified.csv`, describe in your own words why the
   small-minus-large disparity cannot be read as a policy-fairness result. Sketch a synthetic
   design that would separate contractor size from request quantity. Do not run it: it would
   need a new protocol.

_Owner's attempts:_ not submitted.
