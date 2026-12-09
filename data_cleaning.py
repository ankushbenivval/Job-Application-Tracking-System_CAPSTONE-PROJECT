"""
JATS - Job Application Tracking System
Module 3: Data Collection & Pre-processing (data_cleaning.py)
Author : Kartik Bhardwaj (US2604AIH23)

raw_applications.csv  ->  clean  ->  applications.csv  (+ skill frequency)
"""
import re
from collections import Counter

import pandas as pd

STATUS_MAP = {
    "applied": "Applied",
    "interviewing": "Interviewing", "interview": "Interviewing",
    "interview scheduled": "Interviewing",
    "offered": "Offered", "offer": "Offered", "offer received": "Offered",
    "rejected": "Rejected", "not selected": "Rejected",
}

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%m/%d/%Y"]

# Applications were collected between these dates; anything outside is suspect.
WINDOW_START = pd.Timestamp("2026-07-01")
WINDOW_END = pd.Timestamp("2026-11-03")

# Skill vocabulary (multi-word skills are matched as phrases first).
SKILLS = ["power bi", "machine learning", "data structures", "python", "sql",
          "excel", "tableau", "statistics", "django", "flask", "git", "api",
          "communication", "presentation", "pandas", "numpy", "java",
          "networking", "linux", "siem", "firewalls"]

STOPWORDS = set("""a an and are as at be by for from has have in is it of on or our
the to will with must know good plus use using work daily strong skills skill
looking join team role real projects support business teams experience preferred
required knowledge communication""".split())


# ------------------------------------------------------------------ helpers
def parse_date(text):
    """Collect every format that parses the text. Day-first is preferred
    (the form was filled in India), but if that reading falls outside the
    collection window and the month-first reading falls inside it, the
    month-first reading is used instead."""
    text = str(text).strip()
    candidates = []
    for fmt in DATE_FORMATS:
        try:
            candidates.append(pd.to_datetime(text, format=fmt))
        except ValueError:
            continue
    if not candidates:
        return pd.NaT
    inside = [d for d in candidates if WINDOW_START <= d <= WINDOW_END]
    return inside[0] if inside else candidates[0]


def profile(df):
    """Small quality report used before and after cleaning."""
    return {
        "rows": len(df),
        "missing_salary": int(df["Salary"].isna().sum()),
        "missing_status": int(df["Status"].isna().sum()),
        "duplicates": int(df.duplicated(subset="Application_ID").sum()),
        "distinct_status_labels": df["Status"].dropna().nunique(),
        "distinct_company_labels": df["Company"].nunique(),
    }


# ------------------------------------------------------------------ steps
def standardise_text(df):
    df = df.copy()
    for col in ["Company", "Role"]:
        df[col] = df[col].astype(str).str.strip().str.title()
    df["Company"] = df["Company"].replace({"Tcs": "TCS", "Hcl": "HCL"})
    df["Role"] = df["Role"].replace({"Ml Intern": "ML Intern"})
    s = df["Status"].astype("string").str.strip().str.lower()
    df["Status"] = s.map(STATUS_MAP)
    return df


def fix_dates(df):
    df = df.copy()
    df["Date_Applied"] = df["Date_Applied"].apply(parse_date)
    return df


def remove_duplicates(df):
    return df.drop_duplicates(subset="Application_ID", keep="first").reset_index(drop=True)


def fill_missing(df):
    """Missing salary -> median salary of the same role (robust to outliers).
    Missing status -> 'Applied', the default state of any new application."""
    df = df.copy()
    df["Salary_Imputed"] = df["Salary"].isna()
    role_median = df.groupby("Role")["Salary"].transform("median")
    df["Salary"] = df["Salary"].fillna(role_median).fillna(df["Salary"].median())
    df["Status"] = df["Status"].fillna("Applied")
    return df


def normalise_salary(df):
    """Min-max scaling: x' = (x - min) / (max - min), giving values in [0, 1]."""
    df = df.copy()
    lo, hi = df["Salary"].min(), df["Salary"].max()
    df["Salary_Norm"] = ((df["Salary"] - lo) / (hi - lo)).round(3)
    return df


def tokenize(text):
    words = re.findall(r"[a-z]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def word_frequency(df, top=12):
    """Plain bag-of-words count over the free-text job descriptions."""
    counts = Counter()
    for desc in df["Description"].dropna():
        counts.update(tokenize(desc))
    return counts.most_common(top)


def skill_frequency(df, top=12):
    """Count how many job descriptions mention each skill. Multi-word
    skills are matched as whole phrases, and each skill is counted at
    most once per description."""
    counts = Counter()
    for desc in df["Description"].dropna():
        text = " " + re.sub(r"[^a-z ]", " ", desc.lower()) + " "
        for skill in SKILLS:
            if f" {skill} " in text:
                counts[skill] += 1
    return counts.most_common(top)


# ------------------------------------------------------------------ end-semester checks
def near_duplicates(df):
    """Rows with DIFFERENT IDs but the same company, role and date: possibly the
    same application typed in twice under a new ID. Reported, not deleted,
    because a person can genuinely apply to two openings on the same day."""
    key = ["Company", "Role", "Date_Applied"]
    dup = df[df.duplicated(subset=key, keep=False)]
    return dup.sort_values(key + ["Application_ID"])[["Application_ID"] + key + ["Salary", "Status"]]


def salary_outliers(df):
    """IQR rule inside each role, on real (not imputed) salaries only:
    outside [Q1 - 1.5*IQR, Q3 + 1.5*IQR] is flagged for a manual check."""
    real = df[~df["Salary_Imputed"]] if "Salary_Imputed" in df else df
    rows = []
    for role, g in real.groupby("Role"):
        q1, q3 = g["Salary"].quantile(0.25), g["Salary"].quantile(0.75)
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        for _, r in g[(g["Salary"] < lo) | (g["Salary"] > hi)].iterrows():
            rows.append({"Application_ID": r["Application_ID"], "Role": role,
                         "Salary": r["Salary"], "Low": lo, "High": hi})
    return pd.DataFrame(rows, columns=["Application_ID", "Role", "Salary", "Low", "High"])


def role_salary_bounds(df):
    """Q1, Q3 and the IQR limits for every role (used in the report table)."""
    real = df[~df["Salary_Imputed"]] if "Salary_Imputed" in df else df
    g = real.groupby("Role")["Salary"]
    out = pd.DataFrame({"n": g.size(), "Q1": g.quantile(0.25), "Q3": g.quantile(0.75)})
    out["IQR"] = out["Q3"] - out["Q1"]
    out["Low"] = out["Q1"] - 1.5 * out["IQR"]
    out["High"] = out["Q3"] + 1.5 * out["IQR"]
    return out


def tfidf_top_terms(df, top=10):
    """TF-IDF over the job descriptions.
    tf(t, d)  = count of t in d / number of words in d
    idf(t)    = log(N / number of descriptions containing t)
    A word in every description gets idf = 0, so it can never rank high.
    Returns the terms with the highest AVERAGE tf-idf across descriptions."""
    import math
    docs = [tokenize(d) for d in df["Description"].dropna()]
    n = len(docs)
    doc_freq = Counter()
    for words in docs:
        doc_freq.update(set(words))
    totals = Counter()
    for words in docs:
        if not words:
            continue
        counts = Counter(words)
        for term, c in counts.items():
            totals[term] += (c / len(words)) * math.log(n / doc_freq[term])
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    return [(t, round(v / n, 4), doc_freq[t]) for t, v in ranked]


def validate(df):
    """Final quality gate: every rule the other modules rely on.
    Returns a list of problems (empty list = the file is safe to share)."""
    problems = []
    if not df["Application_ID"].is_unique:
        problems.append("duplicate Application_ID")
    for col in ["Company", "Role", "Date_Applied", "Salary", "Status"]:
        if df[col].isna().any():
            problems.append(f"missing values in {col}")
    if not set(df["Status"]).issubset({"Applied", "Interviewing", "Offered", "Rejected"}):
        problems.append("unknown status label")
    dates = pd.to_datetime(df["Date_Applied"], format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        problems.append("date not in YYYY-MM-DD")
    elif dates.min() < WINDOW_START or dates.max() > WINDOW_END:
        problems.append("date outside the collection window")
    if (df["Salary"] <= 0).any():
        problems.append("non-positive salary")
    if not df["Salary_Norm"].between(0, 1).all():
        problems.append("Salary_Norm outside [0, 1]")
    return problems


def clean(raw_path="raw_applications.csv", out_path="applications.csv"):
    raw = pd.read_csv(raw_path)
    before = profile(raw)
    df = standardise_text(raw)
    df = fix_dates(df)
    df = remove_duplicates(df)
    df = fill_missing(df)
    df = normalise_salary(df)
    df["Salary"] = df["Salary"].astype(int)
    df = df.sort_values("Date_Applied").reset_index(drop=True)
    problems = validate(df)
    if problems:
        raise ValueError("cleaned data failed validation: " + "; ".join(problems))
    after = profile(df)
    out = df.copy()
    out["Date_Applied"] = out["Date_Applied"].dt.strftime("%Y-%m-%d")
    out.to_csv(out_path, index=False)
    return raw, df, before, after


if __name__ == "__main__":
    raw, df, before, after = clean()
    print(f"{'Check':<26}{'Before':>8}{'After':>8}")
    for k in before:
        print(f"{k:<26}{before[k]:>8}{after[k]:>8}")
    print("\nUnparsed dates  :", int(df["Date_Applied"].isna().sum()))
    print("Salaries imputed:", int(df["Salary_Imputed"].sum()))
    print("Date range      :", df["Date_Applied"].min().date(), "to", df["Date_Applied"].max().date())
    print("Salary range    :", df["Salary"].min(), "to", df["Salary"].max())
    print("\nStatus counts:\n" + df["Status"].value_counts().to_string())
    print("\nTop words (plain bag-of-words):")
    for w, c in word_frequency(df, 8):
        print(f"  {w:<12}{c}")
    print("\nSkills mentioned (number of job descriptions):")
    for w, c in skill_frequency(df):
        print(f"  {w:<16}{c}")
    print("\nTop TF-IDF terms (term, mean tf-idf, descriptions containing it):")
    for t, v, n in tfidf_top_terms(df):
        print(f"  {t:<16}{v:<8}{n}")
    nd = near_duplicates(df)
    print(f"\nNear-duplicates (same company, role and date, different ID): {len(nd)} rows")
    if len(nd):
        print(nd.to_string(index=False))
    out = salary_outliers(df)
    print(f"\nSalary outliers (IQR rule within each role): {len(out)}")
    if len(out):
        print(out.to_string(index=False))
    print("\nValidation problems:", validate(df) or "none")
