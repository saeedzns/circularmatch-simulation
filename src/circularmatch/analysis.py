"""Statistical analysis of paired experiment results (see docs/experiment_protocol.md).

Unit of analysis: one environment (scenario, seed) with exactly one result per policy.
Per environment, the three factorial contrasts on the primary outcome are

    reservation = ((P1 - P0) + (P3 - P2)) / 2
    hub         = ((P2 - P0) + (P3 - P1)) / 2
    interaction = P3 - P2 - P1 + P0

Their means are estimated with a paired percentile bootstrap that resamples whole
environments (all three contrasts from the same resample). All data are SYNTHETIC.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

POLICIES = ("P0", "P1", "P2", "P3")
CONTRASTS = ("reservation", "hub", "interaction")
PRIMARY = "fulfilment_share_qty"
N_BOOT = 20_000
BOOTSTRAP_SEED = 5_000_001  # fixed separately from all scenario seeds
FAMILY_ALPHA = 0.05
CONFIRMATORY_CONF = 1 - FAMILY_ALPHA / len(CONTRASTS)  # Bonferroni: 0.98333...
EXPLORATORY_CONF = 0.95
HALF_WIDTH_TARGET = 0.01
N_MIN, N_MAX = 200, 1000
SESOI = 0.01  # owner decision: provisional smallest effect of practical interest (1 pp, synthetic)


def interpret_ci(lo: float, hi: float, sesoi: float = SESOI) -> str:
    """Classify an adjusted CI relative to 0 and +/- SESOI (owner decision, M3).

    No formal equivalence test is performed; "small" only means the CI lies within
    (-SESOI, +SESOI).
    """
    if math.isnan(lo) or math.isnan(hi):
        return "undefined"
    if lo > 0:
        if lo >= sesoi:
            return "positive, exceeds practical threshold"
        if hi < sesoi:
            return "positive, smaller than practical threshold"
        return "positive, size relative to threshold unclear"
    if hi < 0:
        if hi <= -sesoi:
            return "negative, exceeds practical threshold"
        if lo > -sesoi:
            return "negative, smaller than practical threshold"
        return "negative, size relative to threshold unclear"
    if lo > -sesoi and hi < sesoi:
        return "no clear direction; small (CI within +/- threshold; not formal equivalence)"
    return "inconclusive"


# ---------------------------------------------------------------- pairing
def paired_wide(df: pd.DataFrame, scenario: str, metric: str = PRIMARY):
    """Seed x policy table for one scenario, plus an exclusion record.

    Raises if any environment has more than one row for a policy (a pipeline error).
    Environments with a missing policy row or an undefined (NaN) outcome for any policy are
    excluded *as a whole* and listed with the reason; nothing is dropped silently.
    """
    d = df[df["scenario"] == scenario]
    counts = d.groupby(["seed", "policy"]).size()
    if (counts > 1).any():
        dup = counts[counts > 1].index.tolist()
        raise ValueError(f"duplicate policy results for {scenario}: {dup[:5]}")
    wide = d.pivot(index="seed", columns="policy", values=metric)
    wide = wide.reindex(columns=list(POLICIES))
    exclusions = []
    for seed, row in wide.iterrows():
        missing = [p for p in POLICIES if p not in set(d[d["seed"] == seed]["policy"])]
        if missing:
            exclusions.append({"scenario": scenario, "seed": seed, "reason": f"missing {missing}"})
        elif row.isna().any():
            exclusions.append(
                {"scenario": scenario, "seed": seed, "reason": f"undefined {metric} (NaN)"}
            )
    bad = {e["seed"] for e in exclusions}
    return wide.drop(index=sorted(bad)), exclusions


def contrasts(wide: pd.DataFrame) -> pd.DataFrame:
    p0, p1, p2, p3 = (wide[p].to_numpy(dtype=float) for p in POLICIES)
    return pd.DataFrame(
        {
            "reservation": ((p1 - p0) + (p3 - p2)) / 2,
            "hub": ((p2 - p0) + (p3 - p1)) / 2,
            "interaction": p3 - p2 - p1 + p0,
        },
        index=wide.index,
    )


# ---------------------------------------------------------------- bootstrap
def paired_bootstrap(
    values: np.ndarray,
    conf: float,
    n_boot: int = N_BOOT,
    seed: int = BOOTSTRAP_SEED,
    chunk: int = 1000,
) -> dict:
    """Percentile bootstrap CI for the mean of each column of ``values`` (n x k).

    Each resample draws n environment indices with replacement and applies them to all
    columns jointly (paired). Returns means, lower and upper bounds per column.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    n, k = values.shape
    if n == 0:
        nan = np.full(k, np.nan)
        return {"mean": nan, "lo": nan, "hi": nan, "boot_means": np.empty((0, k))}
    rng = np.random.default_rng(seed)
    boot = np.empty((n_boot, k))
    for start in range(0, n_boot, chunk):
        m = min(chunk, n_boot - start)
        idx = rng.integers(0, n, size=(m, n))
        boot[start : start + m] = values[idx].mean(axis=1)
    a = (1 - conf) / 2
    lo, hi = np.quantile(boot, [a, 1 - a], axis=0)
    return {"mean": values.mean(axis=0), "lo": lo, "hi": hi, "boot_means": boot}


def effect_table(
    df: pd.DataFrame,
    scenario: str,
    conf: float,
    metric: str = PRIMARY,
    n_boot: int = N_BOOT,
    seed: int = BOOTSTRAP_SEED,
):
    wide, excl = paired_wide(df, scenario, metric)
    c = contrasts(wide)
    b = paired_bootstrap(c.to_numpy(), conf, n_boot, seed)
    rows = []
    for j, name in enumerate(CONTRASTS):
        sd = float(c[name].std(ddof=1)) if len(c) > 1 else math.nan
        rows.append(
            {
                "scenario": scenario,
                "metric": metric,
                "contrast": name,
                "n_valid": len(c),
                "n_excluded": len(excl),
                "mean": float(b["mean"][j]),
                "mean_pp": 100 * float(b["mean"][j]),
                "sd": sd,
                "ci_conf": conf,
                "ci_lo": float(b["lo"][j]),
                "ci_hi": float(b["hi"][j]),
                "ci_half_width": float(b["hi"][j] - b["lo"][j]) / 2,
                "interpretation": interpret_ci(float(b["lo"][j]), float(b["hi"][j])),
                "share_env_positive": float((c[name] > 1e-12).mean()) if len(c) else math.nan,
                "share_env_negative": float((c[name] < -1e-12).mean()) if len(c) else math.nan,
            }
        )
    return pd.DataFrame(rows), c, excl


# ---------------------------------------------------------------- replication count
def required_replications(
    sd: float, half_width: float = HALF_WIDTH_TARGET, conf: float = CONFIRMATORY_CONF
) -> int:
    """n with z_{1-a/2} * sd / sqrt(n) <= half_width (normal approximation of the CI)."""
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    return int(math.ceil((z * sd / half_width) ** 2))


def sd_upper_bound(sd: float, n_pilot: int, level: float = 0.90) -> float:
    """One-sided upper confidence bound for a normal SD from a pilot of n_pilot values."""
    return sd * math.sqrt((n_pilot - 1) / stats.chi2.ppf(1 - level, n_pilot - 1))


def plan_replications(pilot: pd.DataFrame, level: float = 0.90) -> pd.DataFrame:
    """Replication plan from development-stage contrasts (columns = CONTRASTS)."""
    n_pilot = len(pilot)
    rows = []
    for name in CONTRASTS:
        sd = float(pilot[name].std(ddof=1))
        sd_u = sd_upper_bound(sd, n_pilot, level)
        rows.append(
            {
                "contrast": name,
                "n_pilot": n_pilot,
                "pilot_sd": sd,
                f"sd_upper_{int(level * 100)}": sd_u,
                "n_required_point": required_replications(sd),
                "n_required_upper": required_replications(sd_u),
            }
        )
    t = pd.DataFrame(rows)
    need = int(t["n_required_upper"].max())
    t.attrs["n_proposed"] = int(min(N_MAX, max(N_MIN, need)))
    t.attrs["target_reachable"] = need <= N_MAX
    return t


# ---------------------------------------------------------------- descriptive tables
KEY_METRICS = (
    PRIMARY,
    "fulfilment_share_request_mean",
    "full_fill_share",
    "allocation_failure_rate",
    "mean_wait_weeks_per_tonne",
    "discard_share",
    "cohort_logistics_cost",
    "cohort_logistics_cost_per_delivered_t",
    "cohort_tonne_km",
    "cohort_illustrative_co2e_kg_tkm_based",
    "sys_logistics_cost",
    "unattributed_hub_logistics_cost",
    "reservation_cancellation_share",
    "lockin_requests",
    "runtime_s",
)


def policy_table(df: pd.DataFrame, metrics=KEY_METRICS) -> pd.DataFrame:
    cols = [m for m in metrics if m in df.columns]
    g = df.groupby(["scenario", "policy"])[cols]
    out = g.mean().add_suffix("_mean").join(g.std().add_suffix("_sd"))
    out["n_env"] = df.groupby(["scenario", "policy"]).size()
    return out.reset_index()


GROUP_METRICS = (
    "fulfilment_share_qty",
    "fulfilment_share_request_mean",
    "allocation_failure_rate",
    "mean_wait_weeks_per_tonne",
    "reservation_cancellation_share",
    "lockin_request_share",
    "n_requests",
)


def fairness_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (scenario, policy), d in df.groupby(["scenario", "policy"]):
        row = {"scenario": scenario, "policy": policy, "n_env": len(d)}
        for g in ("small", "large"):
            for m in GROUP_METRICS:
                col = f"{g}__{m}"
                if col in d:
                    row[f"{g}_{m}_mean"] = d[col].mean()
                    row[f"{g}_{m}_n_defined"] = int(d[col].notna().sum())
        for k in ("fulfilment_share_qty", "fulfilment_share_request_mean"):
            row[f"signed_disparity_{k}_mean"] = d[f"signed_disparity_{k}"].mean()
            row[f"abs_disparity_{k}_mean"] = d[f"abs_disparity_{k}"].mean()
        row["lockin_requests_mean"] = d["lockin_requests"].mean()
        row["lockin_requests_with_unmet_mean"] = d["lockin_requests_with_unmet"].mean()
        row["lockin_binding_events_mean"] = d["lockin_binding_events"].mean()
        row["reserved_elsewhere_but_infeasible_events_mean"] = d[
            "reserved_elsewhere_but_infeasible_events"
        ].mean()
        rows.append(row)
    return pd.DataFrame(rows)


QTY_BANDS = ((0.0, 0.75, "low"), (0.75, 1.25, "mid"), (1.25, math.inf, "high"))


def stratified_fairness(requests: pd.DataFrame) -> pd.DataFrame:
    """Group fulfilment within comparable demand profiles: category x relative-quantity band
    (quantity / category mean tonnes). Pooled over environments; descriptive only."""
    r = requests.copy()
    r["qty_band"] = pd.cut(
        r["relative_quantity"],
        [b[0] for b in QTY_BANDS] + [math.inf],
        labels=[b[2] for b in QTY_BANDS],
        right=False,
    )
    g = r.groupby(["scenario", "policy", "category", "qty_band", "size_group"], observed=True)
    out = g.agg(
        n_requests=("request_id", "size"),
        requested_t=("quantity", "sum"),
        delivered_t=("delivered", "sum"),
        lockin_share=("lockin", "mean"),
    )
    out["fulfilment_share_qty"] = out["delivered_t"] / out["requested_t"]
    return out.reset_index()


def cancellation_reasons(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (scenario, policy), d in df.groupby(["scenario", "policy"]):
        tot: dict[str, float] = defaultdict(float)
        for js in d["reservation_cancelled_t_by_reason"].dropna():
            for k, v in json.loads(js).items():
                tot[k] += v
        reserved = d["reserved_t"].sum()
        for k, v in sorted(tot.items()):
            rows.append(
                {
                    "scenario": scenario,
                    "policy": policy,
                    "reason": k,
                    "cancelled_t": v,
                    "share_of_reserved_t": v / reserved if reserved else math.nan,
                }
            )
    return pd.DataFrame(
        rows, columns=["scenario", "policy", "reason", "cancelled_t", "share_of_reserved_t"]
    )


def runtime_summary(df: pd.DataFrame) -> pd.DataFrame:
    env = df.groupby(["scenario", "seed"]).agg(
        generation_s=("generation_s", "first"), policies_s=("runtime_s", "sum")
    )
    env["env_s"] = env["generation_s"] + env["policies_s"]
    return env.groupby("scenario")["env_s"].describe()[["count", "mean", "50%", "max"]]


# ---------------------------------------------------------------- plots
def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def plot_contrast_distributions(c: pd.DataFrame, path: Path, title: str) -> None:
    plt = _plt()
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
    for ax, name in zip(axes, CONTRASTS, strict=True):
        ax.hist(100 * c[name], bins=25, color="#4C78A8")
        ax.axvline(0, color="k", lw=0.8)
        ax.axvline(100 * c[name].mean(), color="#E45756", lw=1.5, label="mean")
        ax.set_title(name)
        ax.set_xlabel("paired effect per environment (pp)")
    axes[0].set_ylabel("environments")
    axes[0].legend(frameon=False)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_sensitivity(effects: pd.DataFrame, scenarios: dict, path: Path, title: str) -> None:
    """Effect estimate and CI per scenario, grouped by family; reference line in each panel."""
    plt = _plt()
    fams = [
        f for f in dict.fromkeys(scenarios[s][0] for s in effects["scenario"]) if f != "reference"
    ]
    fig, axes = plt.subplots(
        len(fams), 3, figsize=(12, 1.7 * len(fams) + 1.0), squeeze=False, sharey="row"
    )
    ref = effects[effects["scenario"] == "reference"].set_index("contrast")
    for i, fam in enumerate(fams):
        has_ref = "reference" in set(effects["scenario"])
        names = (["reference"] if has_ref else []) + [
            s for s in effects["scenario"].unique() if scenarios[s][0] == fam
        ]
        labels = [("baseline" if s == "reference" else scenarios[s][1]) for s in names]
        for j, con in enumerate(CONTRASTS):
            ax = axes[i][j]
            e = effects[effects["contrast"] == con].set_index("scenario").loc[names]
            y = np.arange(len(names))
            ax.errorbar(
                100 * e["mean"],
                y,
                xerr=[100 * (e["mean"] - e["ci_lo"]), 100 * (e["ci_hi"] - e["mean"])],
                fmt="o",
                ms=3,
                color="#4C78A8",
            )
            ax.axvline(0, color="k", lw=0.6)
            if con in ref.index:
                ax.axvline(100 * ref.loc[con, "mean"], color="#999", lw=0.6, ls="--")
            ax.set_yticks(y, labels if j == 0 else [""] * len(y), fontsize=7)
            if i == 0:
                ax.set_title(con)
            if j == 0:
                ax.set_ylabel(fam, fontsize=8)
            ax.grid(axis="x", lw=0.3, alpha=0.5)
    for ax in axes[-1]:
        ax.set_xlabel("effect on fulfilment (pp)")
    fig.suptitle(
        title + "\npoint = mean paired effect, bar = CI (reference: Bonferroni "
        "98.33%, others 95% unadjusted); dashed = reference estimate",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_tradeoff(ptab: pd.DataFrame, path: Path, title: str, scenario="reference") -> None:
    """Reuse vs cost. Left: cohort-attributable cost per delivered tonne (efficiency for the
    cohort). Right: full system cost in the evaluation window and whole-run unattributed hub
    cost. Cohort-attributable cost is NOT the full cost of operating the hub system."""
    plt = _plt()
    d = ptab[ptab["scenario"] == scenario]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    x = 100 * d[f"{PRIMARY}_mean"]
    panels = (
        (
            axes[0],
            d["cohort_logistics_cost_per_delivered_t_mean"],
            "cohort-attributable cost per delivered t",
        ),
        (axes[1], d["sys_logistics_cost_mean"] / 1000, "system cost, evaluation window (kEUR)"),
    )
    for ax, y, lab in panels:
        ax.scatter(x, y, s=30, color="#4C78A8")
        for xi, yi, p in zip(x, y, d["policy"], strict=True):
            ax.annotate(p, (xi, yi), xytext=(4, 4), textcoords="offset points", fontsize=8)
        ax.set_xlabel("cohort fulfilment (%)")
        ax.set_ylabel(lab + " (synthetic)", fontsize=8)
    ax = axes[1]
    ax.scatter(
        x,
        d["unattributed_hub_logistics_cost_mean"] / 1000,
        s=30,
        marker="x",
        color="#E45756",
        label="unattributed hub cost, whole run (kEUR)",
    )
    ax.legend(frameon=False, fontsize=7)
    fig.suptitle(
        title + "\ncohort-attributable cost is not the full cost of operating hubs", fontsize=9
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_fairness(ftab: pd.DataFrame, path: Path, title: str, scenario="reference") -> None:
    plt = _plt()
    d = ftab[ftab["scenario"] == scenario].set_index("policy").loc[list(POLICIES)]
    x = np.arange(len(POLICIES))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for ax, m, lab in (
        (axes[0], "fulfilment_share_qty", "quantity-weighted"),
        (axes[1], "fulfilment_share_request_mean", "request-level mean"),
    ):
        ax.bar(x - 0.2, 100 * d[f"small_{m}_mean"], 0.4, label="small", color="#4C78A8")
        ax.bar(x + 0.2, 100 * d[f"large_{m}_mean"], 0.4, label="large", color="#F58518")
        ax.set_xticks(x, POLICIES)
        ax.set_ylabel(f"fulfilment, {lab} (%)")
    axes[0].legend(frameon=False)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_cancellations(ctab: pd.DataFrame, path: Path, title: str, scenario="reference") -> None:
    plt = _plt()
    d = ctab[(ctab["scenario"] == scenario) & ctab["policy"].isin(["P1", "P3"])]
    piv = d.pivot(index="policy", columns="reason", values="share_of_reserved_t").fillna(0)
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    bottom = np.zeros(len(piv))
    for reason in piv.columns:
        ax.bar(piv.index, 100 * piv[reason], bottom=bottom, label=reason)
        bottom += 100 * piv[reason].to_numpy()
    ax.set_ylabel("cancelled, % of reserved tonnes")
    ax.legend(frameon=False, fontsize=7)
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- pattern checks (S1)
PC1_LEVELS = (
    ("pc1_hubsojourn_6", 6),
    ("reference", 12),
    ("pc1_hubsojourn_18", 18),
    ("pc1_hubsojourn_24", 24),
)
PC2_LEVELS = (
    ("pc2_1hub", "1 hub x 600 t, centre"),
    ("reference", "2 hubs x 300 t"),
    ("pc2_4hubs", "4 hubs x 150 t"),
    ("pc2_2hubs_outer", "2 hubs x 300 t, outer"),
)
PC_METRICS = (PRIMARY, "full_fill_share")


def _paired_diff(df, sc_a, sc_b, policy, metric, conf=EXPLORATORY_CONF):
    a = df[(df.scenario == sc_a) & (df.policy == policy)].set_index("seed")[metric]
    b = df[(df.scenario == sc_b) & (df.policy == policy)].set_index("seed")[metric]
    d = (b - a).dropna()
    bs = paired_bootstrap(d.to_numpy(), conf)
    lo, hi = float(bs["lo"][0]), float(bs["hi"][0])
    verdict = "higher" if lo > 0 else ("lower" if hi < 0 else "no clear difference")
    return {
        "n": len(d),
        "mean_diff": float(d.mean()),
        "ci_lo": lo,
        "ci_hi": hi,
        "share_env_lower": float((d < -1e-12).mean()),
        "verdict": verdict,
    }


def pattern_checks(df: pd.DataFrame) -> pd.DataFrame:
    """PC1 (consecutive hub-sojourn steps) and PC2 (layouts vs the 2-hub reference) for the
    hub policies P2 and P3: paired differences with 95% bootstrap CIs. Plausibility checks
    only; results are reported whatever they show."""
    rows = []
    have = set(df.scenario)
    for policy in ("P2", "P3"):
        for metric in PC_METRICS:
            if all(sc in have for sc, _ in PC1_LEVELS):
                for (sa, la), (sb, lb) in zip(PC1_LEVELS[:-1], PC1_LEVELS[1:], strict=True):
                    rows.append(
                        {
                            "check": "PC1",
                            "policy": policy,
                            "metric": metric,
                            "comparison": f"hub sojourn {la} -> {lb} weeks",
                            **_paired_diff(df, sa, sb, policy, metric),
                        }
                    )
            unc = [(f"pc1u_hubsojourn_{w}", w) for w in (6, 12, 18, 24)]
            if all(sc in have for sc, _ in unc):
                for (sa, la), (sb, lb) in zip(unc[:-1], unc[1:], strict=True):
                    rows.append(
                        {
                            "check": "PC1-diagnostic (unlimited capacity)",
                            "policy": policy,
                            "metric": metric,
                            "comparison": f"hub sojourn {la} -> {lb} weeks",
                            **_paired_diff(df, sa, sb, policy, metric),
                        }
                    )
            if all(sc in have for sc, _ in PC2_LEVELS):
                for sc, lab in PC2_LEVELS:
                    if sc != "reference":
                        rows.append(
                            {
                                "check": "PC2",
                                "policy": policy,
                                "metric": metric,
                                "comparison": f"2 hubs x 300 t -> {lab}",
                                **_paired_diff(df, "reference", sc, policy, metric),
                            }
                        )
                rows.append(
                    {
                        "check": "PC2",
                        "policy": policy,
                        "metric": metric,
                        "comparison": "1 hub x 600 t -> 4 hubs x 150 t",
                        **_paired_diff(df, "pc2_1hub", "pc2_4hubs", policy, metric),
                    }
                )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- whole-run analysis
def md_table(df: pd.DataFrame, fmt: str = "{:.4f}") -> str:
    def cell(v):
        return fmt.format(v) if isinstance(v, float) else str(v)

    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, sep, *body])


SECONDARY = (
    "fulfilment_share_request_mean",
    "full_fill_share",
    "discard_share",
    "cohort_logistics_cost_per_delivered_t",
    "cohort_tonne_km",
    "signed_disparity_fulfilment_share_qty",
)


def check_final_analysis(manifest: dict) -> None:
    """Final results are analysed only with the frozen code and frozen statistical settings."""
    from .experiments import provenance

    spec = manifest["final_spec"]
    now = provenance()
    if now["git_commit"] != manifest["provenance"]["git_commit"] or now["git_dirty"]:
        raise PermissionError("final analysis must run on the exact, clean frozen commit")
    b = spec["bootstrap"]
    if (b["n_boot"], b["seed"], b["confirmatory_conf"], b["exploratory_conf"], spec["sesoi"]) != (
        N_BOOT,
        BOOTSTRAP_SEED,
        CONFIRMATORY_CONF,
        EXPLORATORY_CONF,
        SESOI,
    ):
        raise ValueError("analysis settings differ from the frozen protocol")


def analyse_run(
    run_dir: str | Path, out_dir: str | Path | None = None, confirmatory_scenario: str = "reference"
) -> Path:
    """Write tables, plots and a summary for one result directory. Never overwrites."""
    from .experiments import SCENARIOS

    run_dir = Path(run_dir)
    out = Path(out_dir) if out_dir else run_dir.parent / f"{run_dir.name}__analysis"
    if out.exists():
        raise FileExistsError(f"{out} exists; analysis outputs are never overwritten")
    out.mkdir(parents=True)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    stage = manifest["stage"]
    if stage == "final":
        check_final_analysis(manifest)
    banner = (
        "DEVELOPMENT RUN (seeds < 10001): for planning and verification only, NOT results"
        if stage == "dev"
        else "FINAL EVALUATION"
    )
    df = pd.read_csv(run_dir / "replications.csv.gz")
    scenarios = list(dict.fromkeys(df["scenario"]))

    # pairing check: exactly one row per policy per environment
    per_env = df.groupby(["scenario", "seed"])["policy"].agg(lambda s: tuple(sorted(s)))
    pairing_ok = bool((per_env == tuple(POLICIES)).all())

    eff, excl, conts = [], [], {}
    for sc in scenarios:
        conf = CONFIRMATORY_CONF if sc == confirmatory_scenario else EXPLORATORY_CONF
        t, c, e = effect_table(df, sc, conf)
        t["family"] = "confirmatory" if sc == confirmatory_scenario else "exploratory"
        eff.append(t)
        excl.extend(e)
        conts[sc] = c
    effects = pd.concat(eff, ignore_index=True)
    effects.to_csv(out / "effects.csv", index=False)
    pd.DataFrame(excl, columns=["scenario", "seed", "reason"]).to_csv(
        out / "exclusions.csv", index=False
    )
    pd.concat(conts, names=["scenario"]).to_csv(out / "contrasts_per_environment.csv")

    sec = []
    if confirmatory_scenario in scenarios:
        for m in SECONDARY:
            t, _, _ = effect_table(df, confirmatory_scenario, EXPLORATORY_CONF, metric=m)
            sec.append(t.assign(family="secondary (exploratory, unadjusted 95%)"))
        pd.concat(sec, ignore_index=True).to_csv(out / "effects_secondary.csv", index=False)

    ptab = policy_table(df)
    ptab.to_csv(out / "policy_table.csv", index=False)
    ftab = fairness_table(df)
    ftab.to_csv(out / "fairness.csv", index=False)
    ctab = cancellation_reasons(df)
    ctab.to_csv(out / "cancellation_reasons.csv", index=False)
    rt = runtime_summary(df)
    rt.to_csv(out / "runtime.csv")
    if (run_dir / "requests.csv.gz").exists():
        stratified_fairness(pd.read_csv(run_dir / "requests.csv.gz")).to_csv(
            out / "fairness_stratified.csv", index=False
        )
    pcs = pattern_checks(df)
    if len(pcs):
        pcs.to_csv(out / "pattern_checks.csv", index=False)
    plan = None
    if stage == "dev" and confirmatory_scenario in conts:
        plan = plan_replications(conts[confirmatory_scenario])
        plan.to_csv(out / "replication_plan.csv", index=False)

    if confirmatory_scenario in conts:
        plot_contrast_distributions(
            conts[confirmatory_scenario],
            out / "contrast_distributions.png",
            f"{banner}\npaired effects per environment, {confirmatory_scenario}",
        )
        plot_tradeoff(ptab, out / "cost_reuse_tradeoff.png", banner)
        plot_fairness(ftab, out / "group_fulfilment.png", banner)
        plot_cancellations(ctab, out / "cancellation_reasons.png", banner)
    if len(scenarios) > 1:
        plot_sensitivity(effects, SCENARIOS, out / "sensitivity.png", banner)

    lines = [
        f"# Analysis of {manifest['run_id']}",
        "",
        f"**{banner}.** All data SYNTHETIC.",
        "",
        f"- stage: {stage}; seeds: {len(manifest['seeds'])} "
        f"({min(manifest['seeds'])}–{max(manifest['seeds'])}); scenarios: {len(scenarios)}",
        f"- code commit: {manifest['provenance']['git_commit']} "
        f"(dirty: {manifest['provenance']['git_dirty']})",
        f"- one result per policy per environment: {pairing_ok}",
        f"- failures: {manifest['n_failures']}; excluded environments: {len(excl)}",
        f"- bootstrap: {N_BOOT} paired resamples, seed {BOOTSTRAP_SEED}; "
        f"confirmatory scenario '{confirmatory_scenario}' at "
        f"{100 * CONFIRMATORY_CONF:.3f}% (Bonferroni, 3 contrasts); others 95% unadjusted",
        f"- wall clock: {manifest['wall_clock_s']:.1f} s with {manifest['workers']} worker(s)",
        "",
    ]
    if plan is not None:
        lines += [
            "## Replication plan (from development contrasts)",
            "",
            md_table(plan),
            "",
            f"Proposed n = {plan.attrs['n_proposed']} "
            f"(target reachable within {N_MAX}: {plan.attrs['target_reachable']}).",
            "",
        ]
    (out / "summary.md").write_text("\n".join(lines))
    return out
