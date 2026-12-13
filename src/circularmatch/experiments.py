"""Experiment runner: scenario registry, paired replications, versioned result directories.

Every environment (scenario, seed) is generated once and all four policies run on it
(common random numbers). Results go to ``results/<stage>/<run_id>/``, which must not exist
yet; files are made read-only after writing. Development and final outputs are separate
stages. The final stage refuses to run unless the protocol is frozen (see
``check_final_allowed``). All data are SYNTHETIC.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import math
import os
import platform
import stat
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from .config import ModelConfig
from .environment import generate_scenario
from .metrics import cohort_requests, compute_metrics
from .model import CircularMatchModel

POLICIES = ("P0", "P1", "P2", "P3")
DEV_SEEDS = tuple(range(1, 51))
FINAL_SEED_START = 10001
FROZEN_TAG = "protocol-v1"
PROTOCOL_PATH = "docs/experiment_protocol.md"
REPO = Path(__file__).resolve().parents[2]

_B = ModelConfig()
_EVAL = (_B.eval_start, _B.eval_end)


def _scale_hub_costs(f: float) -> dict:
    return {
        "hub_inbound_handling_per_t": _B.hub_inbound_handling_per_t * f,
        "hub_outbound_handling_per_t": _B.hub_outbound_handling_per_t * f,
        "hub_storage_cost_per_t_week": _B.hub_storage_cost_per_t_week * f,
    }


def _scale_forecast(f: float) -> dict:
    return {
        "quantity_error_sigma": _B.quantity_error_sigma * f,
        "mean_supply_delay_weeks": _B.mean_supply_delay_weeks * f,
    }


# name -> (family, factor level label, config overrides, priority)
# Absolute values derive from the defaults in config.py (see docs/experiment_protocol.md §6).
SCENARIOS: dict[str, tuple[str, str, dict, str]] = {
    "reference": ("reference", "baseline", {}, "fifo"),
    # one-factor sweeps (exploratory)
    "forecast_x0": ("forecast_error", "0x", _scale_forecast(0.0), "fifo"),
    "forecast_x0.5": ("forecast_error", "0.5x", _scale_forecast(0.5), "fifo"),
    "forecast_x2": ("forecast_error", "2x", _scale_forecast(2.0), "fifo"),
    "hubcap_x0": ("hub_capacity", "0x", {"hub_capacity_tonnes": 0.0}, "fifo"),
    "hubcap_x0.5": ("hub_capacity", "0.5x", {"hub_capacity_tonnes": 150.0}, "fifo"),
    "hubcap_x2": ("hub_capacity", "2x", {"hub_capacity_tonnes": 600.0}, "fifo"),
    "hubcost_x0.5": ("hub_cost", "0.5x", _scale_hub_costs(0.5), "fifo"),
    "hubcost_x2": ("hub_cost", "2x", _scale_hub_costs(2.0), "fifo"),
    "hubcost_x4": ("hub_cost", "4x", _scale_hub_costs(4.0), "fifo"),
    "sdratio_0.5": ("supply_demand_ratio", "0.5", {"supply_demand_ratio": 0.5}, "fifo"),
    "sdratio_0.75": ("supply_demand_ratio", "0.75", {"supply_demand_ratio": 0.75}, "fifo"),
    "sdratio_1.25": ("supply_demand_ratio", "1.25", {"supply_demand_ratio": 1.25}, "fifo"),
    "sdratio_1.5": ("supply_demand_ratio", "1.5", {"supply_demand_ratio": 1.5}, "fifo"),
    "onsite_short": ("onsite_storage", "2 weeks", {"onsite_sojourn_weeks": 2}, "fifo"),
    "onsite_long": ("onsite_storage", "8 weeks", {"onsite_sojourn_weeks": 8}, "fifo"),
    "dmax_x0.5": ("d_max", "25 km", {"d_max_km": 25.0}, "fifo"),
    "dmax_x1.5": ("d_max", "75 km", {"d_max_km": 75.0}, "fifo"),
    "quality_err_0": ("quality_error", "0", {"grade_misclassification_prob": 0.0}, "fifo"),
    "quality_err_high": ("quality_error", "0.30", {"grade_misclassification_prob": 0.30}, "fifo"),
    "priority_edf": ("priority", "EDF", {}, "edf"),
    "hub_strict": ("hub_rule", "strict", {"hub_rule": "strict"}, "fifo"),
    "env_unstructured": (
        "environment",
        "unstructured",
        {"temporal_ordering": False, "demand_clustering": False},
        "fifo",
    ),
    # reservation horizon (exploratory)
    "reshorizon_2": ("reservation_horizon", "2", {"reservation_horizon_weeks": 2}, "fifo"),
    "reshorizon_4": ("reservation_horizon", "4", {"reservation_horizon_weeks": 4}, "fifo"),
    "reshorizon_6": ("reservation_horizon", "6", {"reservation_horizon_weeks": 6}, "fifo"),
    # predeclared combined stress scenarios (exploratory)
    "stress_forecast_capacity": (
        "stress",
        "2x forecast error + 0.5x hub capacity",
        {**_scale_forecast(2.0), "hub_capacity_tonnes": 150.0},
        "fifo",
    ),
    "stress_shock_delay": (
        "stress",
        "demand x2 in eval weeks 20-31 + mean delay 3 weeks",
        {
            "demand_shock_weeks": (_EVAL[0] + 20, _EVAL[0] + 32),
            "demand_shock_multiplier": 2.0,
            "mean_supply_delay_weeks": 3.0,
        },
        "fifo",
    ),
    "stress_cost_scarcity": (
        "stress",
        "4x hub costs + supply/demand 0.5",
        {**_scale_hub_costs(4.0), "supply_demand_ratio": 0.5},
        "fifo",
    ),
    # pattern checks vs Yu et al. 2024 (plausibility, not validation)
    "pc1_hubsojourn_6": ("pc1_hub_sojourn", "6", {"hub_sojourn_weeks": 6}, "fifo"),
    "pc1_hubsojourn_18": ("pc1_hub_sojourn", "18", {"hub_sojourn_weeks": 18}, "fifo"),
    "pc1_hubsojourn_24": ("pc1_hub_sojourn", "24", {"hub_sojourn_weeks": 24}, "fifo"),
    # PC1 diagnostic: same sojourn sweep without a capacity limit (S1's hubs are uncapacitated)
    **{
        f"pc1u_hubsojourn_{w}": (
            "pc1_uncapacitated",
            str(w),
            {"hub_sojourn_weeks": w, "hub_capacity_tonnes": math.inf},
            "fifo",
        )
        for w in (6, 12, 18, 24)
    },
    "pc2_1hub": (
        "pc2_hub_layout",
        "1 hub (50,50) x 600 t",
        {"hub_locations": ((50.0, 50.0),), "hub_capacity_tonnes": 600.0},
        "fifo",
    ),
    "pc2_4hubs": (
        "pc2_hub_layout",
        "4 hubs (quadrants) x 150 t",
        {
            "hub_locations": ((25.0, 25.0), (75.0, 25.0), (25.0, 75.0), (75.0, 75.0)),
            "hub_capacity_tonnes": 150.0,
        },
        "fifo",
    ),
    "pc2_2hubs_outer": (
        "pc2_hub_layout",
        "2 hubs (20,50),(80,50) x 300 t",
        {"hub_locations": ((20.0, 50.0), (80.0, 50.0))},
        "fifo",
    ),
}


def scenario_config(name: str) -> tuple[ModelConfig, str]:
    _, _, overrides, priority = SCENARIOS[name]
    return dataclasses.replace(ModelConfig(), **overrides), priority


# ---------------------------------------------------------------- one environment
def _flatten(metrics: dict) -> dict:
    row = {}
    for k, v in metrics.items():
        if k == "groups":
            for g, gm in v.items():
                for gk, gv in gm.items():
                    row[f"{g}__{gk}"] = gv
        elif isinstance(v, dict):
            row[k] = json.dumps(v, sort_keys=True)
        else:
            row[k] = v
    return row


def _request_rows(model, scenario_name, seed, policy) -> list[dict]:
    delivered = {}
    for s in model.shipments:
        if s.request_id is not None and s.arrival_week < model.week:
            delivered[s.request_id] = delivered.get(s.request_id, 0.0) + s.tonnes
    locked = {x["request_id"] for x in model.lockin_records if x["binding"]}
    mean_t = model.cfg.mean_batch_tonnes
    return [
        {
            "scenario": scenario_name,
            "seed": seed,
            "policy": policy,
            "request_id": r.request_id,
            "size_group": r.size_group,
            "category": r.category,
            "quantity": r.quantity,
            "relative_quantity": r.quantity / mean_t[r.category],
            "min_grade": r.min_grade,
            "window_weeks": r.deadline_week - r.earliest_week,
            "post_lead_weeks": r.earliest_week - r.post_week,
            "delivered": delivered.get(r.request_id, 0.0),
            "lockin": r.request_id in locked,
        }
        for r in cohort_requests(model)
    ]


def run_environment(scenario_name: str, seed: int, request_level: bool = False) -> dict:
    """Run all four policies on one environment. Never raises: failures are returned."""
    cfg, priority = scenario_config(scenario_name)
    out = {"scenario": scenario_name, "seed": seed, "rows": [], "requests": [], "failure": None}
    try:
        t0 = time.perf_counter()
        sc = generate_scenario(cfg, seed)
        gen_s = time.perf_counter() - t0
        fp = sc.fingerprint()
        for policy in POLICIES:
            t0 = time.perf_counter()
            model = CircularMatchModel(sc, policy=policy, priority=priority).run()
            row = _flatten(compute_metrics(model))
            if sc.fingerprint() != fp:
                raise AssertionError("scenario changed while running a policy")
            row.update(
                scenario=scenario_name,
                seed=seed,
                policy=policy,
                priority=priority,
                config_hash=cfg.config_hash(),
                scenario_fingerprint=fp,
                generation_s=gen_s,
                runtime_s=time.perf_counter() - t0,
            )
            out["rows"].append(row)
            if request_level:
                out["requests"].extend(_request_rows(model, scenario_name, seed, policy))
    except Exception as exc:  # recorded, never silently dropped
        out["rows"], out["requests"] = [], []
        out["failure"] = {
            "scenario": scenario_name,
            "seed": seed,
            "error": repr(exc),
            "traceback": traceback.format_exc(),
        }
    return out


# ---------------------------------------------------------------- provenance and guards
def _git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def provenance() -> dict:
    import matplotlib
    import mesa
    import numpy
    import scipy

    return {
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain", "--untracked-files=no")),
        "requirements_lock_sha256": _sha256_file(REPO / "requirements.lock"),
        "protocol_sha256": _sha256_file(REPO / PROTOCOL_PATH),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {
            "mesa": mesa.__version__,
            "numpy": numpy.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
        },
    }


FINAL_SPEC_PATH = "configs/final_protocol.json"
REQUEST_LEVEL_SCENARIOS = ("reference",)


def build_final_spec(n: int) -> dict:
    """Machine-readable frozen protocol: what the final runner and analysis must match."""
    from . import analysis as A

    return {
        "protocol_tag": FROZEN_TAG,
        "status": "FROZEN",
        "n_replications": n,
        "seeds": list(range(FINAL_SEED_START, FINAL_SEED_START + n)),
        "policies": list(POLICIES),
        "scenarios": {name: scenario_config(name)[0].config_hash() for name in SCENARIOS},
        "request_level_scenarios": list(REQUEST_LEVEL_SCENARIOS),
        "confirmatory_scenario": "reference",
        "primary_metric": A.PRIMARY,
        "bootstrap": {
            "n_boot": A.N_BOOT,
            "seed": A.BOOTSTRAP_SEED,
            "confirmatory_conf": A.CONFIRMATORY_CONF,
            "exploratory_conf": A.EXPLORATORY_CONF,
        },
        "sesoi": A.SESOI,
    }


def load_final_spec(repo: Path = REPO) -> dict:
    path = Path(repo) / FINAL_SPEC_PATH
    if not path.exists():
        raise PermissionError(f"{FINAL_SPEC_PATH} does not exist")
    return json.loads(path.read_text())


def _git_in(repo: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def check_final_allowed(
    seeds, scenarios, confirm: bool, repo: Path = REPO, out_root: Path | None = None
) -> dict:
    """Final evaluation only if ALL hold, else PermissionError/ValueError:

    explicit consent; protocol document and spec both frozen; tag exists and HEAD is
    **exactly** the tagged commit (a descendant is refused); clean tracked tree; requested
    seeds, scenarios and scenario configs equal the frozen spec; and no final run of this
    commit exists yet (no silent re-runs under the same frozen identity).
    """
    repo = Path(repo)
    if not confirm:
        raise PermissionError("final stage requires --confirm-final")
    text = (repo / PROTOCOL_PATH).read_text() if (repo / PROTOCOL_PATH).exists() else ""
    if "Status: FROZEN" not in text:
        raise PermissionError("protocol is not frozen (no 'Status: FROZEN' line)")
    spec = load_final_spec(repo)
    if spec.get("status") != "FROZEN":
        raise PermissionError("final spec is not frozen")
    rc, tag_commit = _git_in(repo, "rev-parse", "-q", "--verify", f"{FROZEN_TAG}^{{commit}}")
    if rc != 0 or not tag_commit:
        raise PermissionError(f"git tag {FROZEN_TAG} does not exist")
    _, head = _git_in(repo, "rev-parse", "HEAD")
    if head != tag_commit:
        raise PermissionError(f"HEAD {head[:7]} is not the frozen commit {tag_commit[:7]}")
    _, dirty = _git_in(repo, "status", "--porcelain", "--untracked-files=no")
    if dirty:
        raise PermissionError("working tree has uncommitted changes")
    if sorted(seeds) != spec["seeds"]:
        raise ValueError("seeds differ from the frozen seed list")
    if sorted(scenarios) != sorted(spec["scenarios"]):
        raise ValueError("scenarios differ from the frozen scenario list")
    current = {name: scenario_config(name)[0].config_hash() for name in scenarios}
    if current != spec["scenarios"]:
        raise ValueError("scenario configurations differ from the frozen config hashes")
    root = Path(out_root) if out_root else repo / "results"
    for m in (root / "final").glob("*/manifest.json"):
        if json.loads(m.read_text())["provenance"]["git_commit"] == tag_commit:
            raise PermissionError(f"a final run of the frozen commit already exists: {m.parent}")
    return spec


def check_dev_seeds(seeds) -> None:
    if max(seeds) >= FINAL_SEED_START:
        raise ValueError(f"development runs must not use seeds >= {FINAL_SEED_START}")


def _write_readonly(path: Path, writer) -> None:
    writer(path)
    os.chmod(path, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)


# ---------------------------------------------------------------- experiment
def run_experiment(
    stage: str,
    label: str,
    scenarios,
    seeds,
    out_root: str | Path = REPO / "results",
    workers: int = 1,
    request_level_scenarios=REQUEST_LEVEL_SCENARIOS,
    confirm_final: bool = False,
    run_id: str | None = None,
) -> Path:
    """Run every (scenario, seed) environment with all four policies and write results."""
    seeds = sorted(set(int(s) for s in seeds))
    scenarios = list(scenarios)
    unknown = [s for s in scenarios if s not in SCENARIOS]
    if unknown:
        raise KeyError(f"unknown scenarios: {unknown}")
    spec = None
    if stage == "final":
        spec = check_final_allowed(seeds, scenarios, confirm_final, out_root=out_root)
        request_level_scenarios = tuple(spec["request_level_scenarios"])
    elif stage == "dev":
        check_dev_seeds(seeds)
    else:
        raise ValueError("stage must be 'dev' or 'final'")

    created = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    prov = provenance()
    run_id = run_id or f"{label}-{created}-{prov['git_commit'][:7] or 'nogit'}"
    out = Path(out_root) / stage / run_id
    if out.exists():
        raise FileExistsError(f"{out} exists; result directories are never overwritten")
    out.mkdir(parents=True)

    jobs = [(sc, s, sc in request_level_scenarios) for sc in scenarios for s in seeds]
    t0 = time.perf_counter()
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs, chunksize=max(1, len(jobs) // (workers * 8))))
    else:
        results = [_job(j) for j in jobs]
    wall = time.perf_counter() - t0

    rows = [r for res in results for r in res["rows"]]
    reqs = [r for res in results for r in res["requests"]]
    failures = [res["failure"] for res in results if res["failure"]]
    df = pd.DataFrame(rows).sort_values(["scenario", "seed", "policy"], kind="stable")
    _write_readonly(
        out / "replications.csv.gz", lambda p: df.to_csv(p, index=False, compression="gzip")
    )
    if reqs:
        rq = pd.DataFrame(reqs).sort_values(["scenario", "seed", "policy", "request_id"])
        _write_readonly(
            out / "requests.csv.gz", lambda p: rq.to_csv(p, index=False, compression="gzip")
        )
    fail_df = pd.DataFrame(failures, columns=["scenario", "seed", "error", "traceback"])
    _write_readonly(out / "failures.csv", lambda p: fail_df.to_csv(p, index=False))

    manifest = {
        "run_id": run_id,
        "stage": stage,
        "data_label": "SYNTHETIC",
        "created_utc": created,
        "seeds": seeds,
        "policies": list(POLICIES),
        "n_failures": len(failures),
        "final_spec": spec,
        "wall_clock_s": wall,
        "workers": workers,
        "provenance": prov,
        "scenarios": {
            name: {
                "family": SCENARIOS[name][0],
                "level": SCENARIOS[name][1],
                "overrides": SCENARIOS[name][2],
                "priority": SCENARIOS[name][3],
                "config_hash": scenario_config(name)[0].config_hash(),
                "config": scenario_config(name)[0].to_dict(),
            }
            for name in scenarios
        },
        "scenario_fingerprints": {
            f"{r['scenario']}|{r['seed']}": r["scenario_fingerprint"]
            for r in rows
            if r["policy"] == "P0"
        },
        "results_sha256": {p.name: _sha256_file(p) for p in sorted(out.iterdir()) if p.is_file()},
    }
    _write_readonly(
        out / "manifest.json",
        lambda p: p.write_text(json.dumps(manifest, indent=2, sort_keys=True, default=str)),
    )
    return out


def _job(job):
    scenario_name, seed, request_level = job
    return run_environment(scenario_name, seed, request_level)
