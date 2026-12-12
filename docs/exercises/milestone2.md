# Milestone 2 independent exercise (owner)

Do this without AI help. Record your attempt and answers in `docs/owner_contributions.md`.
Reference: `docs/toy_example.md` part 2 and `build_toy2_scenario()` in `src/circularmatch/toy.py`.

## Part A: a smaller hub (predict by hand, 15 min)
Start from the original toy 2 and change only the hub capacity from 15 t to **5 t**.
For **P2** only, write down without running code:
1. every shipment as (week, leg, batch, request, tonnes);
2. delivered tonnes, fulfilment share, discarded tonnes and total logistics cost
   (transport + handling + storage). Show the cost calculation line by line.

## Part B: an honest announcement (predict by hand, 15 min)
Start again from the original toy 2 and change only **B2's inspected grade from 2 to 3**
(so the announcement was right). For **P1** and **P3**, write down:
1. the reservations made in week 0 and whether any is cancelled;
2. every shipment, the fulfilment share and discarded tonnes;
3. in one or two sentences: compared with the original toy, what changed for R4, and why does
   P3 now deliver more than P1?

## Part C: verify with code (15 min)
Write a short script (not a test) that builds `build_toy2_scenario()`, applies the change, and
runs `CircularMatchModel(scenario, policy=...).run()`. For Part A, use
`dataclasses.replace(scenario.config, hub_capacity_tonnes=5.0)` and assign the result to
`scenario.config`. For Part B, set `scenario.batches[1].inspected_grade = 3`. Print each
shipment's `(ship_week, leg, batch_id, request_id, tonnes)` and the metrics from parts A and B
using `compute_metrics`. Run with `PYTHONPATH=src python your_script.py`. Where your predictions
differ from the output, find which rule in `docs/model_design.md` explains the difference.

## Part D: a research-design question (written, 10 min; your own view)
In toy 2, under P1 the large contractor's early request (R1) reserves all of B1 before the small
contractor's urgent request (R2) is posted. Write down (a) whether you consider this an acceptable
consequence of early reservation or a fairness problem, and (b) one design change you could test
in Milestone 3 to examine it (for example, a limit on how far ahead reservations may be made),
and which metric would show its effect. There is no single correct answer; this is your design
decision, and it will be recorded as such.
