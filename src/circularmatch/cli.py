"""Command-line entry point: ``python -m circularmatch.cli {toy,run} ...``."""

from __future__ import annotations

import argparse
import json
import time

from .config import ModelConfig
from .environment import generate_scenario
from .metrics import compute_metrics
from .model import CircularMatchModel
from .toy import build_toy_scenario


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="CircularMatch (SYNTHETIC data only)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("toy", help="run the hand-calculated toy example")
    run = sub.add_parser("run", help="run one synthetic scenario with P0")
    run.add_argument("--seed", type=int, required=True)
    run.add_argument("--config", default=None)
    run.add_argument("--priority", choices=["fifo", "edf"], default="fifo")
    args = parser.parse_args(argv)

    if args.cmd == "toy":
        model = CircularMatchModel(build_toy_scenario()).run(6)
        result = compute_metrics(model)
    else:
        cfg = ModelConfig.from_toml(args.config) if args.config else ModelConfig()
        scenario = generate_scenario(cfg, args.seed)
        start = time.perf_counter()
        model = CircularMatchModel(scenario, priority=args.priority).run()
        result = compute_metrics(model)
        result["runtime_s"] = time.perf_counter() - start
        result["scenario_fingerprint"] = scenario.fingerprint()
    result["data_label"] = "SYNTHETIC"
    print(json.dumps(result, indent=2, default=float))


if __name__ == "__main__":
    main()
