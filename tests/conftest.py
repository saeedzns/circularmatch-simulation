import pytest

from circularmatch.config import ModelConfig
from circularmatch.environment import generate_scenario
from circularmatch.model import CircularMatchModel

DEV_TEST_SEEDS = [101, 102, 103]  # test-only seeds, disjoint from experiment seed sets
POLICY_NAMES = ["P0", "P1", "P2", "P3"]

CONFIG_VARIANTS = {
    "default": ModelConfig(),
    "unstructured": ModelConfig(temporal_ordering=False, demand_clustering=False),
    "slow_transport": ModelConfig(km_per_week=20.0),  # multi-week transit, exercises in_transit
    "tight": ModelConfig(d_max_km=20.0, onsite_sojourn_weeks=1, supply_demand_ratio=0.5),
    "small_strict_hubs": ModelConfig(
        hub_capacity_tonnes=20.0, hub_rule="strict", grade_misclassification_prob=0.5
    ),
}


def run(cfg, seed, policy="P0", priority="fifo"):
    return CircularMatchModel(generate_scenario(cfg, seed), policy=policy, priority=priority).run()


_GRID = [
    (v, s, p, pr)
    for v in CONFIG_VARIANTS
    for s in DEV_TEST_SEEDS
    for p in POLICY_NAMES
    for pr in (("fifo", "edf") if p in ("P0", "P3") else ("fifo",))
]


@pytest.fixture(scope="module", params=_GRID, ids=lambda x: "-".join(map(str, x)))
def any_run(request):
    variant, seed, policy, priority = request.param
    return run(CONFIG_VARIANTS[variant], seed, policy, priority)
