# Errata: presentation of the frozen Milestone 3 results

All data are SYNTHETIC.

## Scope of these corrections

- The corrections concern **presentation only**: labels, units, threshold wording and plot
  layout.
- **No estimate, confidence interval, seed or simulation result was changed.**
- The original analysis outputs in `results/final/final-20261213T011338Z-e908ec4__analysis/`
  remain unchanged.
- The corrected versions are a separate, versioned layer: `results/presentation/v1/`, built by
  `src/circularmatch/presentation.py`.
- **Checksums.** Every frozen result file (79 files under `results/final` and `results/dev`) is
  listed with its SHA-256 in `results/checksums/frozen_results.sha256`.
  - That list was generated *before* any presentation work.
  - The three run-file hashes in it equal the `results_sha256` entries of the frozen run manifest.
  - `tests/test_presentation.py` re-checks all 79 hashes on every test run.
- **Estimates unchanged.** The same tests check that every presented estimate and CI equals the
  frozen values to within 1e-12, after unit scaling.

| # | Original issue | Correction | Estimates unchanged? |
|---|---|---|---|
| E1 | `sensitivity.png` had no y-axis labels for the tested levels. A reader could not tell which row was which level. | `sensitivity_labelled.png` has a labelled row per tested level. Factor headings are bold, and each sweep includes the reference row, in black. Levels are sorted numerically. The dashed line marks the reference estimate and the dotted lines ±1 pp. No line connects levels, so nothing is interpolated. | Yes. Points and bars come from `effects.csv` unchanged (`verify_against_frozen`). |
| E2 | `effects_secondary.csv` and `docs/results.md` §2 applied the 1 percentage-point (pp) threshold labels ("exceeds practical threshold") to cohort cost per tonne (EUR/t) and cohort tonne-km. A 0.01 threshold has no meaning in those units. | For non-share metrics the label is now "positive / negative (CI excludes 0); no practical threshold defined" or "no clear direction (CI includes 0)". The original label is kept in a column `original_interpretation`. Share metrics keep the original classification unchanged. | Yes. Only the text label changed, and only for the 6 EUR/t and tonne-km rows. |
| E3 | Mixed or ambiguous units. Effects were stored as fractions (`mean`, `ci_lo`, `ci_hi`) next to `mean_pp`, and some labels were bare metric keys (for example `fulfilment_share_qty`). | Presented tables give `estimate`, `ci_low` and `ci_high` in the metric's display unit: pp for shares, EUR/t (synthetic) or tonne-km for the others. They add a `unit` column, a plain-language `metric_label`, `factor_label` / `level`, and `ci_level_pct` (98.33 or 95). | Yes. The values are the originals multiplied by 100 for shares, otherwise unscaled (checked). |
| E4 | The forecast-error sweep could be read as removing *all* information error. | Labels and a scenario note state the following. "Forecast error 0×" sets the quantity-error σ and the mean supply delay to zero. **Grade misclassification (probability 0.15) is still present**, because it is varied separately in the grade-misclassification sweep. The sweep is bundled: quantity and timing error change together. | Not applicable (wording only). |
| E5 | The cost-reuse figure could be read as showing all hub costs in one perspective. | `cost_perspectives.png` shows five separate panels: cohort, fixed-window system, whole-run, unattributed-discarded and unattributed-end-of-run. Its caption states that cohort cost is not the full operating cost of hubs. | Yes. Values are means of `replications.csv.gz` columns. A test checks them against the raw rows and that the discarded and end-of-run parts sum to the unattributed total. |

## Corrections to `docs/results.md` (wording only)
- §2, the secondary-metrics caveat: now points to E2 and the corrected labels. The numbers are
  unchanged.
- §3 and §7: the forecast-sweep wording follows E4 ("announcement-error σ" became "quantity-error
  σ"; grade misclassification is unchanged in that sweep).
- §3: the missing-labels note now points to `sensitivity_labelled.png` (E1).

## Not changed
- The 1 pp threshold for the secondary *share* metrics was kept, as in the original analysis: full
  fill, discard share and signed disparity. Your 1 pp decision was made for fulfilment, so this
  extension to the other share metrics is a presentation convention, not a separate decision of
  yours.
- The reference rows inside each sweep in `sensitivity_labelled.png` show the confirmatory 98.33%
  CI; the other levels show 95% CIs. This matches the frozen analysis.
