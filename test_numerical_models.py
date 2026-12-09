import numpy as np
import numerical_models as nm

DF = nm.load("applications.csv")


def test_line_recovers_exact_data():
    fit = nm.least_squares_line([0, 1, 2, 3], [1, 3, 5, 7])          # y = 2x + 1
    assert np.isclose(fit["m"], 2) and np.isclose(fit["c"], 1) and np.isclose(fit["r2"], 1)


def test_normal_equations_match_numpy():
    t = nm.weekly_trend(DF)
    m, c = np.polyfit(np.arange(len(t["weeks"])), t["weeks"].values, 1)
    assert np.isclose(t["m"], m) and np.isclose(t["c"], c)


def test_weekly_trend_uses_16_full_weeks():
    t = nm.weekly_trend(DF)
    assert len(t["weeks"]) == 16 and t["weeks"].sum() == 79


def test_through_origin_formula():
    fit = nm.least_squares_through_origin([1, 2, 3], [2, 4, 6])
    assert np.isclose(fit["k"], 2) and np.isclose(fit["rmse"], 0)


def test_offers_trend_close_to_ratio():
    o = nm.offers_trend(DF)
    assert o["cum_offers"][-1] == 8 and abs(o["k"] - 8 / 86) < 0.01


def test_vector_and_scores():
    v = nm.skill_vector(["Python", "power bi"])
    assert v.sum() == 2 and len(v) == len(nm.SKILLS)
    J = np.vstack([nm.skill_vector(["python", "sql", "git"])])
    cos, cov = nm.match_scores(["python", "sql", "git"], J)
    assert np.isclose(cos[0], 1) and np.isclose(cov[0], 1)
    cos, cov = nm.match_scores(["python", "sql", "git", "excel", "pandas", "numpy"], J)
    assert np.isclose(cos[0], 3 / np.sqrt(18)) and np.isclose(cov[0], 1)


def test_score_in_unit_range_and_sorted():
    a = nm.attractiveness(DF, nm.SAMPLE_CANDIDATE)
    assert a["Score"].between(0, 1).all()
    assert (a["Score"].diff().dropna() <= 0).all()
    assert a.iloc[0]["Application_ID"] == 1061


# ---- end-semester additions
def test_poly_degree_1_equals_line_and_degree_2_exact():
    t = nm.weekly_trend(DF)
    x = np.arange(len(t["weeks"]))
    f1 = nm.least_squares_poly(x, t["weeks"].values, 1)
    assert np.allclose(f1["beta"], [t["m"], t["c"]])
    xs = np.array([0, 1, 2, 3, 4.0])
    f2 = nm.least_squares_poly(xs, 2 * xs ** 2 - 3 * xs + 1, 2)   # exact parabola
    assert np.allclose(f2["beta"], [2, -3, 1]) and np.isclose(f2["r2"], 1)
    assert np.allclose(f2["beta"], np.polyfit(xs, 2 * xs ** 2 - 3 * xs + 1, 2))


def test_presets_sum_to_one_and_threshold_filters():
    for w in nm.PRESETS.values():
        assert np.isclose(sum(w.values()), 1)
    analyst = ["excel", "sql", "power bi", "communication"]
    cut = nm.attractiveness(DF, analyst, min_coverage=0.5)
    assert (cut["Coverage"] >= 0.5).all() and 1061 not in cut["Application_ID"].values


def test_idf_and_weighted_coverage():
    J = nm.job_matrix(DF)
    idf = nm.skill_idf(J)
    k = nm.SKILLS.index("python")
    assert np.isclose(idf[k], np.log(86 / J[:, k].sum()))
    ones = np.ones(len(nm.SKILLS))
    _, cov = nm.match_scores(nm.SAMPLE_CANDIDATE, J)
    assert np.allclose(nm.weighted_coverage(nm.SAMPLE_CANDIDATE, J, ones), cov)


def test_pca_matches_eigen_decomposition():
    J = nm.job_matrix(DF)
    p = nm.pca(J, k=2)
    C = np.cov(J, rowvar=False)                       # covariance matrix
    vals = np.sort(np.linalg.eigvalsh(C))[::-1]
    assert np.allclose(p["explained"], vals[:2] / vals.sum())
    assert np.isclose(np.linalg.norm(p["components"][0]), 1)
    assert np.isclose(p["components"][0] @ p["components"][1], 0)   # orthogonal
