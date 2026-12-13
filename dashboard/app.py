"""CircularMatch research demonstrator (Streamlit). All data SYNTHETIC.

Run:  streamlit run dashboard/app.py
Every number in the first five sections is read from the frozen Milestone 3 results
(``results/final/final-20261213T011338Z-e908ec4*``) through ``circularmatch.presentation``.
The interactive section runs NEW exploratory simulations and never uses the protected
final evaluation seeds (10001-10200).
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from circularmatch import explain as X  # noqa: E402
from circularmatch import presentation as P  # noqa: E402
from circularmatch.experiments import _scale_forecast, _scale_hub_costs  # noqa: E402

SECTIONS = {
    "overview": "Overview",
    "results": "Scientific results",
    "costs": "Economic trade-offs",
    "sensitivity": "Sensitivity analysis",
    "fairness": "Fairness and transparency",
    "interactive": "Interactive simulation (exploratory)",
}
BANNER = (
    "**SYNTHETIC data. Empirical validation: NOT performed.** Independent portfolio research "
    "prototype; not affiliated with or endorsed by the University of Twente, TNO or CIRCULOGIC."
)

st.set_page_config(page_title="CircularMatch (synthetic)", layout="wide")


# ---------------------------------------------------------------- cached data
@st.cache_data(show_spinner=False)
def effects() -> pd.DataFrame:
    return P.effects_table()


@st.cache_data(show_spinner=False)
def secondary() -> pd.DataFrame:
    return P.secondary_effects_table()


@st.cache_data(show_spinner="Loading frozen replication results ...")
def replications() -> pd.DataFrame:
    return P.load_replications()


@st.cache_data(show_spinner=False)
def frozen_checks() -> list[str]:
    return P.verify_manifest_hashes() + P.verify_against_frozen()


@st.cache_resource(show_spinner="Running one exploratory example environment ...")
def example_model(seed: int, policy: str):
    return X.run_audited(seed=seed, policy=policy)


def show(fig) -> None:
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)


def fmt_ci(r) -> str:
    return f"{r.estimate:+.2f} [{r.ci_low:+.2f}, {r.ci_high:+.2f}]"


def scenario_label(name: str) -> str:
    fam, lvl = P.scenario_meta(name)
    return f"{P.FACTOR_LABELS[fam]}: {lvl}" if fam != "reference" else "Reference (baseline)"


# ---------------------------------------------------------------- sections
def overview() -> None:
    st.header("CircularMatch: coordinating construction-material reuse under uncertainty")
    e = effects()
    ref = e[e.scenario == "reference"].set_index("contrast")
    pm = P.policy_means()
    st.markdown(
        """
**Research question.** In a synthetic regional construction system, how do *early reservation*
of announced reclaimed material and *regional storage hubs* change how much requested material
is delivered in time, at what logistics cost, and for whom?

**Model.** An agent-based simulation (Mesa) with stock-flow accounting of material:
demolition companies announce and release batches; construction contractors post requests with
category, quantity, minimum grade, time window and cost cap; a coordinator matches supply and
demand weekly. Uncertainty enters through quantity error, release delay and grade
misclassification. It is **not** a complete system-dynamics model.
"""
    )
    st.markdown("**Four coordination policies (2 × 2 factorial)**")
    st.table(
        pd.DataFrame(
            {
                "Early reservation": ["no", "yes", "no", "yes"],
                "Regional hubs": ["no", "no", "yes", "yes"],
                "Description": [
                    "Reactive matching of released material only",
                    "Direct site-to-site reservations from announcements",
                    "Unmatched material routed to capacitated hubs before on-site expiry",
                    "P1 + P2 combined (no hub-mediated reservations)",
                ],
            },
            index=[P.POLICY_NAMES[p] for p in P.POLICIES],
        )
    )
    st.markdown("**Main findings of the frozen evaluation** (reference scenario, n = 200)")
    c = st.columns(3)
    for col, k, title in zip(
        c, P.CONTRASTS, ("Reservation effect", "Hub effect", "Interaction"), strict=True
    ):
        r = ref.loc[k]
        col.metric(title, f"{r.estimate:+.2f} pp", help=r.interpretation)
        col.caption(f"98.33% CI [{r.ci_low:+.2f}, {r.ci_high:+.2f}] pp")
    st.markdown(
        f"""
- Early reservation **lowered** fulfilment (mean {pm.loc["P0", "fulfilment_share_qty_mean"]:.3f}
  under P0 vs {pm.loc["P1", "fulfilment_share_qty_mean"]:.3f} under P1). It was negative in all
  39 tested scenarios, including zero quantity and timing error.
- Regional hubs **raised** fulfilment ({pm.loc["P2", "fulfilment_share_qty_mean"]:.3f} under P2),
  at roughly 2.7× the fixed-window system logistics cost of P0.
- Combining both (P3) was **worse than hubs alone**: the interaction is negative.
- Effects on the small-vs-large contractor disparity are **inconclusive**.

These are properties of this synthetic model under its implemented rules, not evidence about
real platforms or hubs. No policy is recommended as universally best.
"""
    )
    problems = frozen_checks()
    if problems:
        st.error("Frozen-result check failed: " + "; ".join(problems))
    else:
        st.success(
            "Frozen-result check passed: run-file hashes match the manifest and all displayed "
            f"estimates equal the frozen analysis (commit {P.FROZEN_COMMIT[:7]})."
        )


def results() -> None:
    st.header("Scientific results (frozen final evaluation)")
    st.caption(
        "Confirmatory family: reference scenario, 3 contrasts, paired percentile bootstrap "
        "(20,000 resamples), Bonferroni-adjusted 98.33% CIs. Practical threshold (SESOI, "
        "predefined, synthetic): 1 percentage point."
    )
    show(P.policy_means_figure())
    pm = P.policy_means()
    st.dataframe(
        pd.DataFrame(
            {
                "fulfilment share (mean)": pm.fulfilment_share_qty_mean,
                "SD across environments": pm.fulfilment_share_qty_sd,
                "full-fill share": pm.full_fill_share_mean,
                "mean wait (weeks per t)": pm.mean_wait_weeks_per_tonne_mean,
                "discard share": pm.discard_share_mean,
                "environments": pm.n_env,
            }
        ).rename(index=P.POLICY_NAMES),
        width="stretch",
    )
    e = effects()
    ref = e[e.scenario == "reference"].set_index("contrast")
    st.subheader("Factorial effects on fulfilment (percentage points)")
    st.dataframe(
        pd.DataFrame(
            {
                "estimate (pp)": ref.estimate,
                "98.33% CI low": ref.ci_low,
                "98.33% CI high": ref.ci_high,
                "CI half-width": ref.ci_half_width * 100,
                "SD across environments (pp)": ref.sd * 100,
                "share of environments < 0": ref.share_env_negative,
                "interpretation vs 0 and ±1 pp": ref.interpretation,
            }
        ),
        width="stretch",
    )
    st.caption(
        "Reservation = ½[(P1−P0)+(P3−P2)]; Hub = ½[(P2−P0)+(P3−P1)]; Interaction = P3−P2−P1+P0. "
        "No equivalence test was performed; 'small' never means 'equivalent'."
    )
    show(P.distribution_figure())
    st.subheader("Owner-approved hypotheses")

    def verdict(k: str, want: str) -> str:
        r = ref.loc[k]
        if (want == "pos" and r.ci_low > 0) or (want == "neg" and r.ci_high < 0):
            return "supported in the reference scenario"
        if (want == "pos" and r.ci_high < 0) or (want == "neg" and r.ci_low > 0):
            return "not supported (effect in the opposite direction)"
        return "inconclusive"

    st.table(
        pd.DataFrame(
            {
                "Hypothesis": [
                    "H1: early reservation improves timely fulfilment",
                    "H2: regional hubs improve timely fulfilment",
                    "H3: reservation and hubs are complementary (positive interaction)",
                ],
                "Evidence (reference)": [fmt_ci(ref.loc[k]) + " pp" for k in P.CONTRASTS],
                "Verdict": [
                    verdict("reservation", "pos"),
                    verdict("hub", "pos") + "; at substantially higher system cost",
                    verdict("interaction", "pos"),
                ],
            }
        )
    )
    with st.expander("Secondary metrics (exploratory, 95% CIs, corrected units)"):
        s = secondary()
        st.dataframe(
            s[["metric_label", "contrast", "unit", "estimate", "ci_low", "ci_high"]].assign(
                interpretation=s.interpretation
            ),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "The 1 pp threshold applies to share metrics only. EUR/t and tonne-km have no "
            "practical threshold (errata E2)."
        )


def costs() -> None:
    st.header("Economic and environmental trade-offs")
    st.warning(
        "Cohort cost covers only deliveries to evaluation-cohort requests. It is **not** the "
        "full operating cost of hubs: most hub cost is unattributed (material routed to a hub "
        "and later discarded, or still in stock at the end of the run)."
    )
    reps = replications()
    names = list(P.effects_table().scenario.unique())
    sc = st.selectbox("Scenario", names, index=names.index("reference"), format_func=scenario_label)
    show(P.cost_figure(sc, reps))
    t = P.cost_perspectives(sc, reps)
    t.columns = [P.POLICY_NAMES[c] for c in t.columns]
    st.dataframe(t.style.format("{:,.2f}"), width="stretch")
    st.subheader("Side-by-side trade-offs (differences to P0)")
    st.dataframe(X.tradeoff_table(sc, reps).style.format("{:,.3f}"), width="stretch")
    st.caption(
        X.NO_RECOMMENDATION + " CO2e uses a hypothetical tonne-km factor and is not an "
        "emissions assessment. All EUR values are synthetic."
    )


def sensitivity() -> None:
    st.header("Sensitivity analysis: all 39 tested scenarios (exploratory)")
    st.info(
        "Only the tested levels are shown. Nothing is interpolated between levels, and no "
        "tipping point is estimated. All non-reference CIs are 95% and unadjusted for the "
        "~114 exploratory comparisons."
    )
    e = effects()
    fams = [f for f in P.FACTOR_ORDER if f in set(e.factor) and f != "reference"]
    default = [
        "forecast_error",
        "hub_capacity",
        "onsite_storage",
        "d_max",
        "hub_cost",
        "reservation_horizon",
        "stress",
    ]
    chosen = st.multiselect(
        "Factors", fams, default=default, format_func=lambda f: P.FACTOR_LABELS[f]
    )
    if chosen:
        show(P.sensitivity_figure(e, ["reference", *chosen]))
    sub = e[e.factor.isin(["reference", *chosen])]
    st.dataframe(
        sub[
            [
                "factor_label",
                "level",
                "contrast",
                "estimate",
                "ci_low",
                "ci_high",
                "ci_level_pct",
                "interpretation",
                "note",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "Forecast error 0× removes quantity error and supply delay only; grade "
        "misclassification (probability 0.15) is still present (errata E4)."
    )


def fairness() -> None:
    st.header("Fairness and transparency (descriptive)")
    st.warning(X.FAIRNESS_CAVEAT)
    g = X.group_summary_frozen()
    g.index = [P.POLICY_NAMES[i] for i in g.index]
    st.subheader("Small vs large contractors, frozen reference (means per environment)")
    st.dataframe(g.style.format("{:,.3f}"), width="stretch")
    s = secondary()
    d = s[s.metric == "signed_disparity_fulfilment_share_qty"]
    st.markdown("**Policy effects on the signed disparity (small − large), 95% CI, pp**")
    st.dataframe(
        d[["contrast", "estimate", "ci_low", "ci_high", "interpretation"]],
        width="stretch",
        hide_index=True,
    )
    st.subheader("Reservation lock-in and cancellations (frozen reference)")
    f = P.fairness_reference()
    st.dataframe(
        pd.DataFrame(
            {
                "requests with binding lock-in": f.lockin_requests_mean,
                "of which with unmet demand": f.lockin_requests_with_unmet_mean,
                "binding lock-in events": f.lockin_binding_events_mean,
                "reserved elsewhere but infeasible anyway": (
                    f.reserved_elsewhere_but_infeasible_events_mean
                ),
            }
        ).rename(index=P.POLICY_NAMES),
        width="stretch",
    )
    st.caption(X.LOCKIN_CAVEAT)
    c = P.load("cancellation_reasons")
    c = c[c.scenario == "reference"].assign(
        explanation=lambda x: x.reason.map(X.CANCEL_TEXT),
        share_pct=lambda x: x.share_of_reserved_t * 100,
    )
    st.dataframe(
        c[["policy", "reason", "cancelled_t", "share_pct", "explanation"]],
        width="stretch",
        hide_index=True,
    )
    st.caption("cancelled_t: tonnes summed over 200 environments; share_pct: % of reserved tonnes.")

    st.subheader("Allocation explanation examples (exploratory environment)")
    st.caption(
        f"One NEW synthetic environment (seed {X.INTERACTIVE_SEED_START}, default settings), "
        "re-run with the frozen model code. Not part of the benchmark."
    )
    pol = st.radio("Policy", list(P.POLICIES), index=3, horizontal=True, key="expl_policy")
    m = example_model(X.INTERACTIVE_SEED_START, pol)
    ex = X.example_requests(m)
    if not ex:
        st.write("No cohort requests in this environment.")
        return
    kind = st.selectbox("Example type", list(ex))
    rid = ex[kind][0]
    e = X.explain_request(m, rid)
    for line in X.explanation_text(e):
        st.markdown(f"- {line}")
    with st.expander("Structured explanation record (JSON)"):
        st.json(e)


def interactive() -> None:
    st.header("Interactive simulation: EXPLORATORY, separate from the frozen benchmark")
    st.warning(
        "Runs here are new synthetic environments. They are **not** part of the frozen "
        "evaluation, have no confirmatory status, and must not be used to tune policies. "
        "Protected final evaluation seeds (10001–10200) are refused."
    )
    with st.form("sim"):
        a, b, c = st.columns(3)
        fe = a.select_slider("Forecast error (× quantity σ and delay)", [0.0, 0.5, 1.0, 2.0], 1.0)
        cap = a.select_slider("Hub capacity per hub (t)", [0.0, 150.0, 300.0, 600.0], 300.0)
        hc = b.select_slider("Hub cost factor", [0.5, 1.0, 2.0, 4.0], 1.0)
        sd = b.select_slider("Supply/demand ratio", [0.5, 0.75, 1.0, 1.25, 1.5], 1.0)
        onsite = c.select_slider("On-site storage (weeks)", [2, 4, 8], 4)
        dmax = c.select_slider("Max transport distance (km)", [25.0, 50.0, 75.0], 50.0)
        hz = a.selectbox("Reservation horizon (weeks)", ["unrestricted", 2, 4, 6])
        n = b.slider("Environments", 2, 20, 6)
        s0 = c.number_input("First seed", min_value=1, value=X.INTERACTIVE_SEED_START, step=1)
        go = st.form_submit_button("Run P0–P3")
    if not go:
        st.caption("Choose settings and press Run (about 0.2 s per environment).")
        return
    seeds = list(range(int(s0), int(s0) + n))
    bad = [s for s in seeds if s in P.PROTECTED_SEEDS]
    if bad:
        st.error(f"Seeds {bad[0]}–{bad[-1]} are protected final evaluation seeds. Choose others.")
        return
    overrides = {
        **_scale_forecast(fe),
        **_scale_hub_costs(hc),
        "hub_capacity_tonnes": cap,
        "supply_demand_ratio": sd,
        "onsite_sojourn_weeks": onsite,
        "d_max_km": dmax,
        "reservation_horizon_weeks": None if hz == "unrestricted" else int(hz),
    }
    try:
        df = X.compare_policies(overrides, seeds)
    except ValueError as exc:
        st.error(str(exc))
        return
    means = df.groupby("policy").mean(numeric_only=True).drop(columns="seed")
    means.index = [P.POLICY_NAMES[i] for i in means.index]
    means = means.rename(
        columns={
            "fulfilment_share_qty": "fulfilment share",
            "full_fill_share": "full-fill share",
            "discard_share": "discard share",
            "cohort_logistics_cost": "cohort cost (EUR)",
            "sys_logistics_cost": "fixed-window system cost (EUR)",
            "unattributed_hub_logistics_cost": "unattributed hub cost (EUR)",
            "cohort_tonne_km": "cohort tonne-km",
            "lockin_requests": "lock-in requests",
        }
    )
    st.subheader(f"Means over {n} exploratory environments (seeds {seeds[0]}–{seeds[-1]})")
    st.dataframe(means.style.format("{:,.3f}"), width="stretch")
    c = X.paired_contrasts(df) * 100
    st.subheader("Paired factorial contrasts per environment (pp)")
    st.dataframe(
        c.describe().loc[["count", "mean", "min", "max"]].T.assign(share_negative=(c < 0).mean()),
        width="stretch",
    )
    st.caption(
        "No confidence intervals are shown: a handful of environments cannot support "
        "inference, and these runs were not pre-registered. " + X.NO_RECOMMENDATION
    )


# ---------------------------------------------------------------- layout
params = st.query_params
current = params.get("section", "overview")
if current not in SECTIONS:
    current = "overview"
st.sidebar.title("CircularMatch")
choice = st.sidebar.radio(
    "Section", list(SECTIONS), index=list(SECTIONS).index(current), format_func=SECTIONS.get
)
if choice != current:
    st.query_params["section"] = choice
st.sidebar.caption(
    f"Frozen benchmark: commit {P.FROZEN_COMMIT[:7]}, seeds 10001–10200, 39 scenarios, "
    "4 policies. Presentation layer v1 (see docs/errata.md)."
)
st.info(BANNER)
{
    "overview": overview,
    "results": results,
    "costs": costs,
    "sensitivity": sensitivity,
    "fairness": fairness,
    "interactive": interactive,
}[choice]()
