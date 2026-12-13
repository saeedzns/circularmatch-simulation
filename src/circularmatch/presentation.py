"""Presentation layer v1 over the FROZEN Milestone 3 results (read-only).

Nothing here simulates or re-estimates anything. Every number comes from the
immutable files in ``results/final/<run>`` and ``results/final/<run>__analysis``.
Only labels, units, the threshold interpretation for non-share metrics, and plot
layout are corrected (see ``docs/errata.md``). ``verify_against_frozen`` checks that
all presented estimates and CIs equal the original analysis outputs.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .analysis import SESOI, interpret_ci
from .experiments import SCENARIOS

ROOT = Path(__file__).resolve().parents[2]
FROZEN_COMMIT = "e908ec4aa0f4cd19728c14c923c3cbbf698670df"
FINAL_RUN_ID = "final-20261213T011338Z-e908ec4"
FINAL_RUN = ROOT / "results" / "final" / FINAL_RUN_ID
FINAL_ANALYSIS = ROOT / "results" / "final" / f"{FINAL_RUN_ID}__analysis"
CHECKSUM_FILE = ROOT / "results" / "checksums" / "frozen_results.sha256"
PRESENTATION_VERSION = "v1"
PRESENTATION_DIR = ROOT / "results" / "presentation" / PRESENTATION_VERSION
PROTECTED_SEEDS = range(10001, 10201)  # final evaluation seeds: never interactive defaults
CONTRASTS = ("reservation", "hub", "interaction")
POLICIES = ("P0", "P1", "P2", "P3")
POLICY_NAMES = {
    "P0": "P0 reactive",
    "P1": "P1 early reservation",
    "P2": "P2 regional hubs",
    "P3": "P3 reservation + hubs",
}
# Categorical slots 1-4 of the dataviz reference palette (adjacent-pair validated).
POLICY_COLORS = {"P0": "#257de0", "P1": "#f47230", "P2": "#00b894", "P3": "#f2a600"}
INK = "#191919"
INK_2 = "#666666"
GRID = "#e6e6e6"


@dataclass(frozen=True)
class Metric:
    label: str
    unit: str
    kind: str  # "share" (threshold applies) or "level" (no practical threshold defined)
    scale: float = 1.0  # display multiplier (share -> percentage points)


METRICS: dict[str, Metric] = {
    "fulfilment_share_qty": Metric("Fulfilment share (quantity-weighted)", "pp", "share", 100),
    "fulfilment_share_request_mean": Metric(
        "Fulfilment share (mean over requests)", "pp", "share", 100
    ),
    "full_fill_share": Metric("Share of requests fully filled", "pp", "share", 100),
    "discard_share": Metric("Discarded share of released supply", "pp", "share", 100),
    "signed_disparity_fulfilment_share_qty": Metric(
        "Fulfilment disparity, small minus large contractors", "pp", "share", 100
    ),
    "cohort_logistics_cost_per_delivered_t": Metric(
        "Cohort logistics cost per delivered tonne", "EUR/t (synthetic)", "level"
    ),
    "cohort_tonne_km": Metric("Cohort transport work", "tonne-km", "level"),
}

FACTOR_LABELS = {
    "reference": "Reference",
    "forecast_error": "Forecast error (quantity σ and supply delay, bundled)",
    "hub_capacity": "Hub capacity (× 300 t per hub)",
    "hub_cost": "Hub costs (× handling and storage)",
    "supply_demand_ratio": "Supply/demand ratio (expected tonnes)",
    "onsite_storage": "On-site storage duration",
    "d_max": "Maximum transport distance",
    "quality_error": "Grade misclassification probability",
    "priority": "Request priority rule",
    "hub_rule": "Hub eligibility rule",
    "environment": "Spatial environment",
    "reservation_horizon": "Reservation horizon (weeks)",
    "stress": "Stress scenarios",
    "pc1_hub_sojourn": "PC1: hub storage duration (weeks)",
    "pc1_uncapacitated": "PC1 diagnostic: hub storage, unlimited capacity (weeks)",
    "pc2_hub_layout": "PC2: hub layout at 600 t total",
}
FACTOR_ORDER = list(FACTOR_LABELS)
REFERENCE_LEVEL = {  # the reference value of each one-factor sweep, for display
    "forecast_error": "1x",
    "hub_capacity": "1x",
    "hub_cost": "1x",
    "supply_demand_ratio": "1.0",
    "onsite_storage": "4 weeks",
    "d_max": "50 km",
    "quality_error": "0.15",
    "priority": "FIFO",
    "hub_rule": "relaxed",
    "environment": "structured",
    "reservation_horizon": "unrestricted",
    "pc1_hub_sojourn": "12",
    "pc2_hub_layout": "2 hubs (35,50),(65,50) x 300 t",
}
SCENARIO_NOTES = {
    "forecast_x0": (
        "Removes quantity error and supply delay only. Grade misclassification "
        "(probability 0.15) is still present."
    ),
    "forecast_x0.5": "Quantity σ and mean delay both halved; grade misclassification unchanged.",
    "forecast_x2": "Quantity σ and mean delay both doubled; grade misclassification unchanged.",
    "hubcap_x0": "No hub capacity: P2 = P0 and P3 = P1 by construction.",
    "stress_forecast_capacity": "Grade misclassification unchanged (0.15).",
}


# ---------------------------------------------------------------- integrity
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_checksums(checksum_file: Path = CHECKSUM_FILE, root: Path = ROOT) -> list[str]:
    """Return a list of problems (empty = every frozen result file is unchanged)."""
    problems = []
    for line in checksum_file.read_text().splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(maxsplit=1)
        p = root / rel.strip()
        if not p.exists():
            problems.append(f"missing: {rel}")
        elif sha256(p) != digest:
            problems.append(f"changed: {rel}")
    return problems


def verify_manifest_hashes(run: Path = FINAL_RUN) -> list[str]:
    m = json.loads((run / "manifest.json").read_text())
    return [
        f"manifest hash mismatch: {name}"
        for name, digest in m["results_sha256"].items()
        if sha256(run / name) != digest
    ]


# ---------------------------------------------------------------- loading
def load(name: str, analysis: Path = FINAL_ANALYSIS) -> pd.DataFrame:
    return pd.read_csv(analysis / f"{name}.csv")


def load_manifest(run: Path = FINAL_RUN) -> dict:
    return json.loads((run / "manifest.json").read_text())


def load_replications(run: Path = FINAL_RUN) -> pd.DataFrame:
    return pd.read_csv(run / "replications.csv.gz")


def level_sort_key(level: str) -> tuple[int, float, str]:
    """Numeric order for tested levels ("2 weeks" < "8 weeks"); text levels keep name order."""
    m = re.match(r"\s*([0-9]*\.?[0-9]+)", level)
    return (0, float(m.group(1)), level) if m else (1, 0.0, level)


def scenario_meta(name: str) -> tuple[str, str]:
    family, level = SCENARIOS[name][0], SCENARIOS[name][1]
    if name.startswith("pc1u_"):
        family = "pc1_uncapacitated"
    return family, level


# ---------------------------------------------------------------- interpretation
def interpret(metric: str, lo: float, hi: float) -> str:
    """Corrected interpretation: the 1 pp threshold applies to share metrics only."""
    m = METRICS.get(metric)
    if m is not None and m.kind == "share":
        return interpret_ci(lo, hi, SESOI)
    if math.isnan(lo) or math.isnan(hi):
        return "undefined"
    if lo > 0:
        return "positive (CI excludes 0); no practical threshold defined"
    if hi < 0:
        return "negative (CI excludes 0); no practical threshold defined"
    return "no clear direction (CI includes 0); no practical threshold defined"


def _present_effects(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    meta = out.scenario.map(scenario_meta)
    out.insert(1, "factor", meta.map(lambda x: x[0]))
    out.insert(2, "factor_label", out.factor.map(FACTOR_LABELS))
    out.insert(3, "level", meta.map(lambda x: x[1]))
    out["metric_label"] = out.metric.map(lambda k: METRICS[k].label)
    out["unit"] = out.metric.map(lambda k: METRICS[k].unit)
    scale = out.metric.map(lambda k: METRICS[k].scale)
    out["estimate"] = out["mean"] * scale
    out["ci_low"] = out.ci_lo * scale
    out["ci_high"] = out.ci_hi * scale
    out["ci_level_pct"] = out.ci_conf * 100
    out["original_interpretation"] = out.interpretation
    out["interpretation"] = [
        interpret(m, lo, hi) for m, lo, hi in zip(out.metric, out.ci_lo, out.ci_hi, strict=True)
    ]
    out["note"] = out.scenario.map(SCENARIO_NOTES).fillna("")
    return out


def effects_table(analysis: Path = FINAL_ANALYSIS) -> pd.DataFrame:
    """All 39 scenarios x 3 contrasts, primary metric, with corrected labels."""
    return _present_effects(load("effects", analysis))


def secondary_effects_table(analysis: Path = FINAL_ANALYSIS) -> pd.DataFrame:
    return _present_effects(load("effects_secondary", analysis))


def policy_means(scenario: str = "reference", analysis: Path = FINAL_ANALYSIS) -> pd.DataFrame:
    p = load("policy_table", analysis)
    return p[p.scenario == scenario].set_index("policy").loc[list(POLICIES)]


def cost_perspectives(
    scenario: str = "reference", reps: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Mean cost per environment under each perspective (synthetic EUR), policy columns."""
    d = load_replications() if reps is None else reps
    rows = {
        "cohort_logistics_cost": "Evaluation-cohort cost (attributable to cohort requests)",
        "sys_logistics_cost": "Fixed-window system cost (evaluation weeks, by ship week)",
        "horizon_logistics_cost": "Whole-run cost (warm-up + evaluation + drain)",
        "unattributed_hub_logistics_cost": "Unattributed hub cost, whole run",
        "unattributed_hub_discarded_logistics_cost": "  of which: material later discarded",
        "unattributed_hub_end_of_run_logistics_cost": "  of which: inventory left at end of run",
        "cohort_logistics_cost_per_delivered_t": "Cohort cost per delivered tonne (EUR/t)",
        "cohort_tonne_km": "Cohort transport work (tonne-km)",
        "cohort_illustrative_co2e_kg_tkm_based": "Cohort CO2e, hypothetical factor (kg)",
    }
    g = d[d.scenario == scenario].groupby("policy")[list(rows)].mean().T
    g = g[list(POLICIES)]
    g.index = [rows[k] for k in g.index]
    return g.clip(lower=0) + 0.0  # removes -0.0 from summed zero floats


def fairness_reference(scenario: str = "reference", analysis: Path = FINAL_ANALYSIS):
    f = load("fairness", analysis)
    return f[f.scenario == scenario].set_index("policy").loc[list(POLICIES)]


# ---------------------------------------------------------------- verification
def verify_against_frozen(analysis: Path = FINAL_ANALYSIS) -> list[str]:
    """Presented estimates/CIs must equal the frozen analysis values (to float precision)."""
    problems = []
    for name, table in (("effects", effects_table), ("effects_secondary", secondary_effects_table)):
        orig = load(name, analysis)
        pres = table(analysis)
        if len(orig) != len(pres):
            problems.append(f"{name}: row count {len(pres)} != {len(orig)}")
            continue
        scale = pres.metric.map(lambda k: METRICS[k].scale)
        for col_p, col_o in (("estimate", "mean"), ("ci_low", "ci_lo"), ("ci_high", "ci_hi")):
            diff = (pres[col_p] / scale - orig[col_o]).abs().max()
            if not diff <= 1e-12:
                problems.append(f"{name}: {col_p} differs from {col_o} by {diff}")
        if not (pres.ci_conf == orig.ci_conf).all():
            problems.append(f"{name}: CI levels differ")
        shares = pres.metric.map(lambda k: METRICS[k].kind) == "share"
        if not (pres.interpretation[shares] == orig.interpretation[shares]).all():
            problems.append(f"{name}: share-metric interpretation changed")
    return problems


# ---------------------------------------------------------------- plots
def _style(ax) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelcolor=INK, labelsize=8)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def sensitivity_figure(eff: pd.DataFrame | None = None, factors: list[str] | None = None):
    """Forest plot: one labelled row per tested level, columns = contrasts.

    The reference estimate is a dashed line; the 1 pp thresholds are dotted. No line
    connects levels: nothing is interpolated between tested levels.
    """
    import matplotlib.pyplot as plt

    eff = effects_table() if eff is None else eff
    eff = eff[eff.metric == "fulfilment_share_qty"]
    factors = factors or [f for f in FACTOR_ORDER if f in set(eff.factor)]
    ref = eff[eff.scenario == "reference"].set_index("contrast").estimate
    rows: list[tuple[str, str | None]] = []  # (label, scenario or None for a header)
    for f in factors:
        sub = eff[(eff.factor == f) & (eff.contrast == "reservation")]
        rows.append((FACTOR_LABELS[f], None))
        if f == "reference":
            rows.append(("   baseline (98.33% CI)", "reference"))
            continue
        levels = list(zip(sub.level, sub.scenario, strict=True))
        if f in REFERENCE_LEVEL:
            levels.append((REFERENCE_LEVEL[f], "reference"))
        for lvl, sc in sorted(levels, key=lambda x: level_sort_key(x[0])):
            rows.append((f"   {lvl}" + (" (reference)" if sc == "reference" else ""), sc))
    fig, axes = plt.subplots(
        1, 3, figsize=(13, 0.24 * len(rows) + 1.6), sharey=True, layout="constrained"
    )
    y = list(range(len(rows)))[::-1]
    for ax, c in zip(axes, CONTRASTS, strict=True):
        _style(ax)
        sub = eff[eff.contrast == c].set_index("scenario")
        for yi, (_label, sc) in zip(y, rows, strict=True):
            if sc is None:
                continue
            r = sub.loc[sc]
            color = INK if sc == "reference" else POLICY_COLORS["P0"]
            ax.plot([r.ci_low, r.ci_high], [yi, yi], color=color, linewidth=2)
            ax.plot(r.estimate, yi, "o", color=color, markersize=4)
        ax.axvline(0, color=INK_2, linewidth=1)
        ax.axvline(ref[c], color=INK_2, linewidth=0.8, linestyle="--")
        for s in (-1, 1):
            ax.axvline(s * SESOI * 100, color=INK_2, linewidth=0.6, linestyle=":")
        ax.set_title(f"{c.capitalize()} effect", fontsize=10, color=INK)
        ax.set_xlabel("effect on fulfilment share (percentage points)", fontsize=8, color=INK)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([lbl for lbl, _ in rows], fontsize=7)
    for tick, (_lbl, sc) in zip(axes[0].get_yticklabels(), rows, strict=True):
        if sc is None:
            tick.set_fontweight("bold")
    axes[0].set_ylim(-0.7, len(rows) - 0.3)
    fig.suptitle(
        "Frozen final evaluation (SYNTHETIC data, n = 200 paired environments). Point = mean "
        "paired effect; bar = CI\n(reference: Bonferroni 98.33%, black; all other scenarios: "
        "95% unadjusted, exploratory). Dashed = reference estimate; dotted = ±1 pp threshold.",
        fontsize=8,
        color=INK_2,
    )
    return fig


def distribution_figure(scenario: str = "reference", analysis: Path = FINAL_ANALYSIS):
    import matplotlib.pyplot as plt

    c = load("contrasts_per_environment", analysis)
    c = c[c.scenario == scenario]
    eff = effects_table(analysis)
    eff = eff[eff.scenario == scenario].set_index("contrast")
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.2), layout="constrained")
    for ax, k in zip(axes, CONTRASTS, strict=True):
        _style(ax)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        v = c[k] * 100
        ax.hist(v, bins=30, color=POLICY_COLORS["P0"], edgecolor="white", linewidth=0.5)
        r = eff.loc[k]
        ax.axvline(0, color=INK_2, linewidth=1)
        ax.axvspan(r.ci_low, r.ci_high, color=INK, alpha=0.15, linewidth=0)
        ax.axvline(r.estimate, color=INK, linewidth=1.5)
        ax.set_title(
            f"{k.capitalize()}: mean {r.estimate:+.2f} pp\n"
            f"{r.ci_level_pct:.2f}% CI [{r.ci_low:+.2f}, {r.ci_high:+.2f}]; "
            f"{(v < 0).mean():.0%} of environments < 0",
            fontsize=9,
            color=INK,
        )
        ax.set_xlabel("paired effect in one environment (pp)", fontsize=8, color=INK)
    axes[0].set_ylabel("environments (of 200)", fontsize=8, color=INK)
    fig.suptitle(
        f"Per-environment paired effects, scenario '{scenario}' (SYNTHETIC). Black line = mean; "
        "shaded band = CI of the mean (not of single environments).",
        fontsize=8,
        color=INK_2,
    )
    return fig


def policy_means_figure(scenario: str = "reference"):
    import matplotlib.pyplot as plt

    p = policy_means(scenario)
    fig, ax = plt.subplots(figsize=(6.5, 2.6), layout="constrained")
    _style(ax)
    y = list(range(len(POLICIES)))[::-1]
    for yi, pol in zip(y, POLICIES, strict=True):
        m = p.loc[pol, "fulfilment_share_qty_mean"] * 100
        ax.barh(yi, m, color=POLICY_COLORS[pol], height=0.6)
        ax.text(m + 0.6, yi, f"{m:.1f}%", va="center", fontsize=8, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([POLICY_NAMES[q] for q in POLICIES], fontsize=8)
    ax.set_xlim(0, 65)
    ax.set_xlabel(
        "mean quantity-weighted fulfilment share of cohort requests (%)", fontsize=8, color=INK
    )
    ax.set_title(f"Policy means, '{scenario}', n = 200 (SYNTHETIC)", fontsize=9, color=INK)
    return fig


def cost_figure(scenario: str = "reference", reps: pd.DataFrame | None = None):
    """Small multiples, one per cost perspective (never a single stacked 'total')."""
    import matplotlib.pyplot as plt

    t = cost_perspectives(scenario, reps)
    panels = [
        "Evaluation-cohort cost (attributable to cohort requests)",
        "Fixed-window system cost (evaluation weeks, by ship week)",
        "Whole-run cost (warm-up + evaluation + drain)",
        "  of which: material later discarded",
        "  of which: inventory left at end of run",
    ]
    titles = [
        "Cohort cost",
        "Fixed-window system cost",
        "Whole-run cost",
        "Unattributed hub cost:\nmaterial later discarded",
        "Unattributed hub cost:\ninventory at end of run",
    ]
    vmax = max(t.loc[panels].max()) * 1.18
    fig, axes = plt.subplots(1, 5, figsize=(14, 2.8), sharey=True, layout="constrained")
    y = list(range(len(POLICIES)))[::-1]
    for ax, row, title in zip(axes, panels, titles, strict=True):
        _style(ax)
        for yi, pol in zip(y, POLICIES, strict=True):
            v = t.loc[row, pol]
            ax.barh(yi, v, color=POLICY_COLORS[pol], height=0.6)
            ax.text(v + vmax * 0.02, yi, f"{v:,.0f}", va="center", fontsize=7, color=INK)
        ax.set_xlim(0, vmax)
        ax.xaxis.set_major_formatter(lambda v, _pos: f"{v:,.0f}")
        ax.set_title(title, fontsize=9, color=INK)
        ax.set_xlabel("EUR per environment (synthetic)", fontsize=7, color=INK)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([POLICY_NAMES[q] for q in POLICIES], fontsize=8)
    fig.suptitle(
        f"Cost perspectives, '{scenario}', mean of 200 environments (SYNTHETIC EUR). "
        "Cohort cost is NOT the full operating cost of hubs.",
        fontsize=8,
        color=INK_2,
    )
    return fig


# ---------------------------------------------------------------- build
def build(out_dir: Path = PRESENTATION_DIR) -> Path:
    """Write the versioned presentation layer. Refuses to overwrite an existing version."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    problems = verify_checksums() + verify_manifest_hashes() + verify_against_frozen()
    if problems:
        raise RuntimeError("frozen results check failed: " + "; ".join(problems))
    if out_dir.exists():
        raise FileExistsError(f"{out_dir} exists; presentation versions are never overwritten")
    out_dir.mkdir(parents=True)
    reps = load_replications()
    effects_table().to_csv(out_dir / "effects_presented.csv", index=False)
    secondary_effects_table().to_csv(out_dir / "effects_secondary_presented.csv", index=False)
    cost_perspectives("reference", reps).to_csv(out_dir / "cost_perspectives_reference.csv")
    figs = {
        "sensitivity_labelled.png": sensitivity_figure(),
        "contrast_distributions.png": distribution_figure(),
        "policy_means.png": policy_means_figure(),
        "cost_perspectives.png": cost_figure("reference", reps),
    }
    for name, fig in figs.items():
        fig.savefig(out_dir / name, dpi=150)
        plt.close(fig)
    manifest = {
        "presentation_version": PRESENTATION_VERSION,
        "data_label": "SYNTHETIC",
        "source_run": FINAL_RUN_ID,
        "source_commit": FROZEN_COMMIT,
        "source_files_sha256": {p.name: sha256(p) for p in sorted(FINAL_ANALYSIS.glob("*.csv"))}
        | {"replications.csv.gz": sha256(FINAL_RUN / "replications.csv.gz")},
        "checks": {
            "frozen_checksums": "ok",
            "manifest_hashes": "ok",
            "estimates_equal_frozen": "ok",
        },
        "corrections": "docs/errata.md",
        "outputs": sorted(p.name for p in out_dir.iterdir()),
    }
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return out_dir
