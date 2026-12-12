"""Command-line entry point: ``python -m circularmatch.cli {toy,toy2,run} ...``."""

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
    args = parser.parse_args(argv)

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
