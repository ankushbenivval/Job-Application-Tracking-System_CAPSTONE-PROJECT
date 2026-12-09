"""
JATS - Job Application Tracking System
Module 5: Numerical Scoring & Trend Fitting (numerical_models.py)
Author : Abhishek Bhardwaj (US2604CDH04)

Reads the cleaned applications.csv produced by Module 3.
"""
import numpy as np
import pandas as pd

SKILLS = ["power bi", "machine learning", "data structures", "python", "sql",
          "excel", "tableau", "statistics", "django", "flask", "git", "api",
          "communication", "presentation", "pandas", "numpy", "java",
          "networking", "linux", "siem", "firewalls"]          # same vocabulary as Module 3


def load(path="applications.csv"):
    return pd.read_csv(path, parse_dates=["Date_Applied"])


# ======================================================================
# 1. LEAST SQUARES - written out with the normal equations
# ======================================================================
def least_squares_line(x, y):
    """Fit y = m*x + c by solving the normal equations (A^T A) beta = A^T y."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.column_stack([x, np.ones_like(x)])        # design matrix [x 1]
    AtA = A.T @ A
    Aty = A.T @ y
    m, c = np.linalg.solve(AtA, Aty)
    y_hat = m * x + c
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return {"m": m, "c": c, "r2": 1 - ss_res / ss_tot,
            "rmse": np.sqrt(ss_res / len(x)), "AtA": AtA, "Aty": Aty}


def least_squares_poly(x, y, degree):
    """Polynomial least squares of any degree with the same normal equations:
    columns of A are x^degree, ..., x, 1. Adjusted R^2 penalises the extra
    parameters, so a curve must earn its added complexity."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.column_stack([x ** p for p in range(degree, -1, -1)])
    beta = np.linalg.solve(A.T @ A, A.T @ y)
    y_hat = A @ beta
    n, k = len(x), degree                          # k = number of x-terms
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot
    return {"beta": beta, "r2": r2, "adj_r2": 1 - (1 - r2) * (n - 1) / (n - k - 1),
            "rmse": np.sqrt(ss_res / n), "cond": np.linalg.cond(A.T @ A)}


def least_squares_through_origin(x, y):
    """Fit y = k*x (no intercept): k = sum(xy) / sum(x^2)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = np.sum(x * y) / np.sum(x * x)
    ss_res = np.sum((y - k * x) ** 2)
    return {"k": k, "rmse": np.sqrt(ss_res / len(x))}


def weekly_counts(df):
    """Applications per Monday-starting week (same as Module 4)."""
    return df.set_index("Date_Applied").resample("W-MON", label="left", closed="left").size()


def weekly_trend(df, drop_partial=True):
    w = weekly_counts(df)
    if drop_partial:                     # first and last weeks are incomplete
        w = w.iloc[1:-1]
    x = np.arange(len(w))
    fit = least_squares_line(x, w.values)
    fit["weeks"] = w
    return fit


def offers_trend(df):
    """Cumulative offers against cumulative applications, in order of the
    date applied. Slope k = offers per application, so 1/k = applications
    needed per offer."""
    d = df.sort_values(["Date_Applied", "Application_ID"]).reset_index(drop=True)
    cum_apps = np.arange(1, len(d) + 1)
    cum_offers = (d["Status"] == "Offered").cumsum().values
    fit = least_squares_through_origin(cum_apps, cum_offers)
    fit["apps_per_offer"] = 1 / fit["k"]
    fit["cum_apps"], fit["cum_offers"] = cum_apps, cum_offers
    return fit


# ======================================================================
# 2. VECTOR-BASED MATCH SCORE
# ======================================================================
def skill_vector(skills):
    """Binary vector over the fixed skill vocabulary."""
    s = {x.strip().lower() for x in skills}
    return np.array([1.0 if k in s else 0.0 for k in SKILLS])


def job_matrix(df):
    """One row per job, one column per skill (n_jobs x n_skills)."""
    return np.vstack([skill_vector(s.split(";")) for s in df["Skills_Required"]])


def skill_idf(J):
    """Rarity weight for every skill: idf = log(n_jobs / jobs needing it).
    Skills nobody asks for get weight 0 (they can never be matched anyway)."""
    n = J.shape[0]
    df_k = J.sum(axis=0)
    return np.where(df_k > 0, np.log(n / np.maximum(df_k, 1)), 0.0)


def weighted_coverage(candidate_skills, J, w):
    """Share of the job's skill WEIGHT that the candidate covers:
    (sum_k c_k j_k w_k) / (sum_k j_k w_k). Equals plain coverage when all w = 1."""
    c = skill_vector(candidate_skills)
    num = (J * w) @ c
    den = J @ w
    return np.divide(num, den, out=np.zeros_like(num), where=den > 0)


def match_scores(candidate_skills, J):
    """Cosine similarity and coverage between candidate and every job.
    cosine   = (c . j) / (||c|| ||j||)
    coverage = (c . j) / ||j||^2   (fraction of the job's skills the candidate has)"""
    c = skill_vector(candidate_skills)
    dots = J @ c
    norms = np.linalg.norm(J, axis=1) * np.linalg.norm(c)
    cosine = np.divide(dots, norms, out=np.zeros_like(dots), where=norms > 0)
    coverage = dots / (J ** 2).sum(axis=1)
    return cosine, coverage


# ======================================================================
# 3. JOB ATTRACTIVENESS SCORE
# ======================================================================
WEIGHTS = {"match": 0.5, "salary": 0.3, "interview_rate": 0.2}
PRESETS = {
    "balanced":     WEIGHTS,
    "skills first": {"match": 0.7, "salary": 0.2, "interview_rate": 0.1},
    "salary first": {"match": 0.3, "salary": 0.5, "interview_rate": 0.2},
}


def role_interview_rate(df):
    hit = df["Status"].isin(["Interviewing", "Offered"])
    return hit.groupby(df["Role"]).mean()


def attractiveness(df, candidate_skills, weights=WEIGHTS, min_coverage=0.0, use_idf=False):
    """Weighted sum of three 0-1 features -> one score per job (0 to 1).
    Skill coverage is used rather than cosine, because cosine lowers the
    score of a candidate who has MORE skills than the job asks for."""
    J = job_matrix(df)
    cosine, coverage = match_scores(candidate_skills, J)
    if use_idf:                                    # rare skills count for more
        coverage = weighted_coverage(candidate_skills, J, skill_idf(J))
    rate = df["Role"].map(role_interview_rate(df))
    rate_norm = (rate - rate.min()) / (rate.max() - rate.min())
    out = df[["Application_ID", "Company", "Role", "Salary", "Status"]].copy()
    out["Match"] = cosine.round(3)
    out["Coverage"] = coverage.round(3)
    out["Salary_Norm"] = df["Salary_Norm"]
    out["Role_Rate_Norm"] = rate_norm.round(3)
    out["Score"] = (weights["match"] * out["Coverage"]
                    + weights["salary"] * out["Salary_Norm"]
                    + weights["interview_rate"] * out["Role_Rate_Norm"]).round(3)
    out = out[out["Coverage"] >= min_coverage]          # optional skill cut-off
    return out.sort_values(["Score", "Application_ID"], ascending=[False, True])


# ======================================================================
# 4. PRINCIPAL COMPONENT ANALYSIS of the job-skill matrix
# ======================================================================
def pca(X, k=2):
    """PCA through the singular value decomposition of the centred matrix:
    Xc = U S V^T. Rows of V^T are the principal directions, S^2/(n-1) the
    variances along them, and Xc V gives each row's coordinates (scores)."""
    X = np.asarray(X, float)
    Xc = X - X.mean(axis=0)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    var = S ** 2 / (len(X) - 1)
    return {"components": Vt[:k], "explained": var[:k] / var.sum(),
            "scores": Xc @ Vt[:k].T, "all_explained": var / var.sum()}


def top_loadings(component, n=4):
    """The skills with the largest positive and negative weights."""
    order = np.argsort(component)
    neg = [(SKILLS[i], round(float(component[i]), 3)) for i in order[:n]]
    pos = [(SKILLS[i], round(float(component[i]), 3)) for i in order[::-1][:n]]
    return pos, neg


SAMPLE_CANDIDATE = ["python", "sql", "excel", "statistics", "pandas", "git"]


if __name__ == "__main__":
    df = load()
    t = weekly_trend(df)
    print("Weekly trend (16 full weeks)")
    print("  A^T A =", t["AtA"].tolist(), " A^T y =", t["Aty"].tolist())
    print(f"  y = {t['m']:.4f} x + {t['c']:.4f}   R^2 = {t['r2']:.3f}   RMSE = {t['rmse']:.2f}")
    print("  numpy.polyfit check :", np.round(np.polyfit(np.arange(len(t['weeks'])), t['weeks'].values, 1), 4))
    nxt = len(t["weeks"])
    print(f"  prediction for week {nxt + 1}: {t['m'] * nxt + t['c']:.2f}")
    print("  weeks:", t["weeks"].tolist())
    x = np.arange(len(t["weeks"]), dtype=float)
    A = np.column_stack([x, np.ones_like(x)])
    sol, *_ = np.linalg.lstsq(A, t["weeks"].values.astype(float), rcond=None)
    print("  numpy.linalg.lstsq (SVD) :", np.round(sol, 4))
    print(f"  cond(A^T A) = {np.linalg.cond(A.T @ A):.1f}")
    xc = x - x.mean(); Ac = np.column_stack([xc, np.ones_like(xc)])
    print(f"  cond(A^T A) with centred x = {np.linalg.cond(Ac.T @ Ac):.1f}")
    o = offers_trend(df)
    print(f"\nOffers vs applications: k = {o['k']:.4f} -> {o['apps_per_offer']:.1f} applications per offer"
          f" (RMSE {o['rmse']:.2f})")
    print(f"  simple ratio 8/86 = {8 / 86:.4f}")
    print("\nCandidate:", SAMPLE_CANDIDATE)
    a = attractiveness(df, SAMPLE_CANDIDATE)
    print(a.head(8).to_string(index=False))
    print("...")
    print(a.tail(3).to_string(index=False))
    print("\nMatch distribution:", a["Match"].value_counts().sort_index().to_dict())

    w = t["weeks"].values
    x = np.arange(len(w))
    for deg in (1, 2):
        f = least_squares_poly(x, w, deg)
        print(f"\nDegree {deg}: beta = {np.round(f['beta'], 4)}  R^2 = {f['r2']:.3f}  "
              f"adj R^2 = {f['adj_r2']:.3f}  RMSE = {f['rmse']:.2f}  cond = {f['cond']:.0f}")

    for name, wts in PRESETS.items():
        top = attractiveness(df, SAMPLE_CANDIDATE, wts).head(5)["Application_ID"].tolist()
        print(f"Preset {name:<13}: top 5 = {top}")
    cut = attractiveness(df, ["excel", "sql", "power bi", "communication"], min_coverage=0.5)
    print("Coverage >= 0.5 for an analyst candidate:", len(cut), "jobs; top 3 =",
          cut.head(3)[["Application_ID", "Company", "Role", "Coverage", "Score"]].values.tolist())

    J = job_matrix(df)
    idf = skill_idf(J)
    print("\nIDF weights:", {k: round(float(v), 3) for k, v in zip(SKILLS, idf) if v > 0})
    plain = attractiveness(df, SAMPLE_CANDIDATE).head(5)["Application_ID"].tolist()
    rare = attractiveness(df, SAMPLE_CANDIDATE, use_idf=True).head(5)
    print("Top 5 plain coverage:", plain)
    print("Top 5 IDF coverage  :", rare[["Application_ID", "Company", "Role", "Coverage", "Score"]].values.tolist())
    p = pca(J)
    print("PCA explained variance (PC1, PC2):", np.round(p["explained"], 3))
    for i in range(2):
        pos, neg = top_loadings(p["components"][i])
        print(f"PC{i + 1} +: {pos}\n    -: {neg}")
