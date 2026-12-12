import pytest

from circularmatch.config import ModelConfig
from circularmatch.environment import generate_scenario
from circularmatch.model import CircularMatchModel

DEV_TEST_SEEDS = [101, 102, 103]  # test-only seeds, disjoint from experiment seed sets

CONFIG_VARIANTS = {
    "default": ModelConfig(),
    "unstructured": ModelConfig(temporal_ordering=False, demand_clustering=False),
    "slow_transport": ModelConfig(km_per_week=20.0),  # multi-week transit, exercises in_transit
    "tight": ModelConfig(d_max_km=20.0, onsite_sojourn_weeks=1, supply_demand_ratio=0.5),
}


def run(cfg, seed, priority="fifo"):
    return CircularMatchModel(generate_scenario(cfg, seed), priority=priority).run()


@pytest.fixture(
    params=[(v, s, p) for v in CONFIG_VARIANTS for s in DEV_TEST_SEEDS for p in ("fifo", "edf")],
    ids=lambda x: f"{x[0]}-{x[1]}-{x[2]}",
)
def any_run(request):
    variant, seed, priority = request.param
    return run(CONFIG_VARIANTS[variant], seed, priority)
