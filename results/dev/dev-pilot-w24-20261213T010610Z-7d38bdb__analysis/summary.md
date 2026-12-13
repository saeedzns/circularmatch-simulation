# Analysis of dev-pilot-w24-20261213T010610Z-7d38bdb

**DEVELOPMENT RUN (seeds < 10001): for planning and verification only, NOT results.** All data SYNTHETIC.

- stage: dev; seeds: 50 (1–50); scenarios: 39
- code commit: 7d38bdbb486f0c02e88be88677513603a4f793ce (dirty: False)
- one result per policy per environment: True
- failures: 0; excluded environments: 0
- bootstrap: 20000 paired resamples, seed 5000001; confirmatory scenario 'reference' at 98.333% (Bonferroni, 3 contrasts); others 95% unadjusted
- wall clock: 88.1 s with 4 worker(s)

## Replication plan (from development contrasts)

| contrast | n_pilot | pilot_sd | sd_upper_90 | n_required_point | n_required_upper |
|---|---|---|---|---|---|
| reservation | 50 | 0.0165 | 0.0190 | 16 | 21 |
| hub | 50 | 0.0294 | 0.0339 | 50 | 66 |
| interaction | 50 | 0.0182 | 0.0210 | 19 | 26 |

Proposed n = 200 (target reachable within 1000: True).
