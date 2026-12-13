"""Dashboard smoke and value tests (headless, streamlit.testing)."""

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from circularmatch import presentation as P  # noqa: E402

APP = str(P.ROOT / "dashboard" / "app.py")
SECTIONS = ["overview", "results", "costs", "sensitivity", "fairness", "interactive"]


def _run(section: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.query_params["section"] = section
    at.run()
    return at


@pytest.mark.parametrize("section", SECTIONS)
def test_section_renders_without_errors(section):
    at = _run(section)
    assert not at.exception, [e.message for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert any("SYNTHETIC" in i.value for i in at.info)


def test_overview_metrics_equal_frozen():
    at = _run("overview")
    e = P.effects_table()
    ref = e[e.scenario == "reference"].set_index("contrast")
    shown = [m.value for m in at.metric]
    assert shown == [f"{ref.loc[c].estimate:+.2f} pp" for c in P.CONTRASTS]
    assert any("check passed" in s.value for s in at.success)


def test_results_tables_equal_frozen():
    at = _run("results")
    e = P.effects_table()
    ref = e[e.scenario == "reference"].set_index("contrast")
    eff = next(d.value for d in at.dataframe if "estimate (pp)" in d.value.columns)
    for c in P.CONTRASTS:
        assert eff.loc[c, "estimate (pp)"] == ref.loc[c, "estimate"]
        assert eff.loc[c, "98.33% CI low"] == ref.loc[c, "ci_low"]
        assert eff.loc[c, "98.33% CI high"] == ref.loc[c, "ci_high"]
    hyp = at.table[-1].value
    assert "not supported" in hyp.iloc[0]["Verdict"]
    assert hyp.iloc[1]["Verdict"].startswith("supported")
    assert "not supported" in hyp.iloc[2]["Verdict"]


def test_sensitivity_lists_selected_scenarios():
    at = _run("sensitivity")
    at.multiselect[0].set_value([f for f in P.FACTOR_ORDER if f not in ("reference",)]).run()
    tbl = at.dataframe[0].value
    assert len(tbl) == 117  # all 39 scenarios x 3 contrasts


def test_cost_section_warns_cohort_not_full_cost():
    at = _run("costs")
    assert any("not** the full operating cost" in w.value for w in at.warning)


def test_interactive_refuses_protected_seeds_and_runs_new_ones():
    at = _run("interactive")
    at.number_input[0].set_value(10150)
    at.button[0].click()
    at.run()
    assert any("protected" in e.value for e in at.error)
    at.number_input[0].set_value(900001)
    at.slider[0].set_value(2)
    at.button[0].click()
    at.run()
    assert not at.error and not at.exception
    assert at.dataframe[0].value.shape[0] == 4
