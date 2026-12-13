"""Command-line entry point: ``python -m circularmatch.cli {toy,toy2,run,...} ...``."""

from __future__ import annotations

import argparse
import json
import time

from .config import ModelConfig
from .environment import generate_scenario
from .metrics import compute_metrics
from .model import CircularMatchModel
from .policies import POLICIES
from .toy import build_toy2_scenario, build_toy_scenario


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="CircularMatch (SYNTHETIC data only)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("toy", help="run the hand-calculated toy example (P0)")
    toy2 = sub.add_parser("toy2", help="run the hand-calculated P0-P3 toy example")
    toy2.add_argument("--policy", choices=sorted(POLICIES), default="P0")
    run = sub.add_parser("run", help="run one synthetic scenario")
    run.add_argument("--policy", choices=sorted(POLICIES), default="P0")
    run.add_argument("--seed", type=int, required=True)
    run.add_argument("--config", default=None)
    run.add_argument("--priority", choices=["fifo", "edf"], default="fifo")
    exp = sub.add_parser("experiment", help="run paired replications (dev or final stage)")
    exp.add_argument("--stage", choices=["dev", "final"], required=True)
    exp.add_argument("--label", required=True)
    exp.add_argument("--scenarios", default="all", help="comma-separated names or 'all'")
    exp.add_argument("--seeds", default=None, help="e.g. 1-50 or 1,2,3 (final: from spec)")
    exp.add_argument("--workers", type=int, default=1)
    exp.add_argument("--confirm-final", action="store_true")
    ana = sub.add_parser("analyse", help="tables, plots and summary for a result directory")
    ana.add_argument("run_dir")
    sub.add_parser("verify-frozen", help="check frozen result checksums and presented values")
    sub.add_parser("present", help="build the versioned presentation layer (never overwrites)")
    args = parser.parse_args(argv)

    if args.cmd in ("verify-frozen", "present"):
        from . import presentation as P

        if args.cmd == "present":
            print(P.build())
            return
        problems = P.verify_checksums() + P.verify_manifest_hashes() + P.verify_against_frozen()
        print("\n".join(problems) if problems else "frozen results unchanged; presented values OK")
        raise SystemExit(1 if problems else 0)

    if args.cmd == "experiment":
        from .experiments import SCENARIOS, run_experiment

        names = list(SCENARIOS) if args.scenarios == "all" else args.scenarios.split(",")
        if args.seeds is None:
            if args.stage != "final":
                parser.error("--seeds is required for development runs")
            from .experiments import load_final_spec

            seeds = load_final_spec()["seeds"]
        elif "-" in args.seeds:
            lo, hi = map(int, args.seeds.split("-"))
            seeds = range(lo, hi + 1)
        else:
            seeds = [int(x) for x in args.seeds.split(",")]
        out = run_experiment(
            args.stage,
            args.label,
            names,
            seeds,
            workers=args.workers,
            confirm_final=args.confirm_final,
        )
        print(out)
        return
    if args.cmd == "analyse":
        from .analysis import analyse_run

        print(analyse_run(args.run_dir))
        return

    if args.cmd == "toy":
        model = CircularMatchModel(build_toy_scenario()).run(6)
        result = compute_metrics(model)
    elif args.cmd == "toy2":
        model = CircularMatchModel(build_toy2_scenario(), policy=args.policy).run()
        result = compute_metrics(model)
        result["shipments"] = [
            [s.ship_week, s.leg, s.batch_id, s.request_id, s.hub_id, s.tonnes]
            for s in model.shipments
        ]
    else:
        cfg = ModelConfig.from_toml(args.config) if args.config else ModelConfig()
        scenario = generate_scenario(cfg, args.seed)
        start = time.perf_counter()
        model = CircularMatchModel(scenario, policy=args.policy, priority=args.priority).run()
        result = compute_metrics(model)
        result["runtime_s"] = time.perf_counter() - start
        result["scenario_fingerprint"] = scenario.fingerprint()
    result["data_label"] = "SYNTHETIC"
    print(json.dumps(result, indent=2, default=float))


if __name__ == "__main__":
    main()
