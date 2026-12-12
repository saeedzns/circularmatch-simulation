# Analysis of dev-all-20261212T172546Z-b630f15

**DEVELOPMENT RUN (seeds < 10001): for planning and verification only, NOT results.** All data SYNTHETIC.

- stage: dev; seeds: 50 (1–50); scenarios: 35
- code commit: b630f15dbcdeb45022acb9b92ee3f1aec5ce9d67 (dirty: False)
- one result per policy per environment: True
- failures: 0; excluded environments: 0
- bootstrap: 20000 paired resamples, seed 5000001; confirmatory scenario 'reference' at 98.333% (Bonferroni, 3 contrasts); others 95% unadjusted
- wall clock: 62.5 s with 4 worker(s)

## Replication plan (from development contrasts)

| contrast | n_pilot | pilot_sd | sd_upper_90 | n_required_point | n_required_upper |
|---|---|---|---|---|---|
| reservation | 50 | 0.0173 | 0.0200 | 18 | 23 |
| hub | 50 | 0.0232 | 0.0268 | 31 | 42 |
| interaction | 50 | 0.0175 | 0.0202 | 18 | 24 |

Proposed n = 200 (target reachable within 1000: True).
