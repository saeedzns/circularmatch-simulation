# Milestone 1 independent exercise (owner)

Do this without AI help. Record your attempt and answers in `docs/owner_contributions.md`.
Reference: `docs/toy_example.md` and `src/circularmatch/toy.py`.

## Part A: predict by hand (10–15 min)
In the toy scenario, change **R1** so that it is posted in week 2 and can accept deliveries from
week 2: `post_week = 2`, `earliest_week = 2` (deadline stays 3). Everything else is unchanged.

Without running code, write down:
1. which request(s) receive material in week 1 and in week 2, and how many tonnes each;
2. the new values of: overall fulfilment share (quantity), small-group and large-group fulfilment
   shares, their absolute disparity, and total tonne-km.
3. In one or two sentences: did the *overall* reuse change? Did the *distribution* between groups
   change? Why?

## Part B: verify with code (15 min)
Write a short Python script (not a test) that:
1. builds the toy with `build_toy_scenario()` (from `circularmatch.toy`);
2. sets `scenario.requests[0].post_week = 2` and `scenario.requests[0].earliest_week = 2`;
3. runs `CircularMatchModel(scenario).run(6)` and prints each shipment's
   `(request_id, tonnes, ship_week)` and the metrics from part A.2 using `compute_metrics`.

Run it with `PYTHONPATH=src python your_script.py` from the repository root. Compare with your
predictions; if they differ, explain why.

## Part C: FIFO vs EDF (10 min)
Start again from the **original** toy and change only **R2's deadline from 4 to 2**.
Run it once with `priority="fifo"` and once with `priority="edf"`.
1. Predict first, then run: which request is served first under each rule?
2. In 3–4 sentences: when do FIFO and earliest-deadline-first lead to different allocations, and
   why did the project choose FIFO as the baseline (see D4 in `owner_contributions.md`)?
