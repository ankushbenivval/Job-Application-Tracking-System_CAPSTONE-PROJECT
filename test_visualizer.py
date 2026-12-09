import os
import pandas as pd
import visualizer as v

DF = v.load("applications.csv")
M = v.summary_metrics(DF)


def test_counts_add_up():
    assert sum(M["counts"].values()) == M["total"] == 86


def test_rates_match_hand_calculation():
    assert round(M["response_rate"], 3) == round(40 / 86, 3)
    assert round(M["interview_rate"], 3) == round(24 / 86, 3)
    assert round(M["offers_per_interview"], 3) == round(8 / 24, 3)


def test_imputed_salaries_excluded():
    real = DF[~DF["Salary_Imputed"]]
    assert M["mean_salary"] == real["Salary"].mean()
    assert M["n_offered_salary"] == 6          # 2 of 8 offers had filled-in salaries


def test_weekly_and_monthly_totals():
    assert v.weekly_series(DF).sum() == 86
    assert v.monthly_series(DF).sum() == 86


def test_role_summary_totals():
    r = v.role_summary(DF)
    assert r["Applications"].sum() == 86 and r["Offers"].sum() == 8


def test_charts_are_written(tmp_path):
    v.make_all_charts(DF, folder=str(tmp_path))
    for name in ["pie_status", "bar_company", "bar_role", "time_series"]:
        assert os.path.getsize(tmp_path / f"{name}.png") > 10_000


def test_status_colours_fixed():
    # colour follows the status, not its rank or position
    assert v.STATUS_COLORS["Offered"] == "#1baf7a"
    assert set(v.STATUS_COLORS) == set(v.STATUS_ORDER)


# ---- end-semester additions
def test_funnel_is_monotonic_and_matches_metrics():
    f = v.funnel_counts(DF)
    vals = list(f.values())
    assert vals == [86, 40, 24, 8] and vals == sorted(vals, reverse=True)
    assert f["Reached interview"] / f["Applications sent"] == M["interview_rate"]


def test_follow_up_list():
    fu = v.follow_up_list(DF)
    assert len(fu) == M["pending_over_30"] == 27
    assert (fu["Days_Waiting"] > 30).all()
    assert fu["Days_Waiting"].is_monotonic_decreasing


def test_metrics_for_subset():
    da = v.metrics_for(DF, role="data analyst")
    assert da["total"] == 10 and da["counts"]["Offered"] == 3
    assert v.metrics_for(DF, role="astronaut") is None


def test_new_charts_written(tmp_path):
    v.make_all_charts(DF, folder=str(tmp_path))
    for name in ["funnel", "salary_by_role"]:
        assert os.path.getsize(tmp_path / f"{name}.png") > 10_000
