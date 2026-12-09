import pandas as pd
import data_cleaning as dc

RAW, CLEAN, BEFORE, AFTER = dc.clean("raw_applications.csv", "applications.csv")


def test_no_duplicates_left():
    assert CLEAN["Application_ID"].is_unique and len(CLEAN) == 86


def test_no_missing_values():
    assert CLEAN[["Salary", "Status", "Date_Applied"]].isna().sum().sum() == 0


def test_only_four_statuses():
    assert set(CLEAN["Status"]) == {"Applied", "Interviewing", "Offered", "Rejected"}


def test_all_date_formats_parse():
    for text in ["2026-08-05", "05/08/2026", "05-08-2026", "05 Aug 2026"]:
        assert dc.parse_date(text) == pd.Timestamp("2026-08-05")


def test_ambiguous_date_uses_window():
    # 10/02/2026 read day-first is 10 Feb (outside window) -> month-first 2 Oct
    assert dc.parse_date("10/02/2026") == pd.Timestamp("2026-10-02")
    assert dc.parse_date("not a date") is pd.NaT


def test_dates_match_ground_truth():
    truth = pd.read_csv("true_dates.csv")
    out = pd.read_csv("applications.csv").merge(truth, on="Application_ID")
    assert (out["Date_Applied"] == out["True_Date"]).all()


def test_salary_normalised_to_unit_range():
    assert CLEAN["Salary_Norm"].min() == 0 and CLEAN["Salary_Norm"].max() == 1


def test_imputed_salary_is_role_median():
    known = CLEAN[~CLEAN["Salary_Imputed"]]
    for _, row in CLEAN[CLEAN["Salary_Imputed"]].iterrows():
        med = RAW.assign(Role=RAW["Role"].str.strip().str.title().replace({"Ml Intern": "ML Intern"})) \
                 .drop_duplicates("Application_ID").query("Role == @row.Role")["Salary"].median()
        assert row["Salary"] == int(med)
    assert len(known) == 77


def test_phrase_skills_counted_once():
    df = pd.DataFrame({"Description": ["Power BI and power bi, plus Python."]})
    counts = dict(dc.skill_frequency(df))
    assert counts == {"power bi": 1, "python": 1}


# ---- end-semester additions
def test_near_duplicates_found_when_planted():
    assert len(dc.near_duplicates(CLEAN)) == 0
    planted = pd.concat([CLEAN, CLEAN.iloc[[0]].assign(Application_ID=9999)])
    nd = dc.near_duplicates(planted)
    assert len(nd) == 2 and 9999 in set(nd["Application_ID"])


def test_salary_outlier_found_when_planted():
    assert len(dc.salary_outliers(CLEAN)) == 0
    row = CLEAN[CLEAN["Role"] == "ML Intern"].iloc[[0]].assign(
        Application_ID=9998, Salary=150000, Salary_Imputed=False)
    out = dc.salary_outliers(pd.concat([CLEAN, row]))
    assert list(out["Application_ID"]) == [9998]


def test_tfidf_gives_zero_to_words_in_every_document():
    df = pd.DataFrame({"Description": ["python sql", "python excel", "python tableau"]})
    terms = dict((t, v) for t, v, _ in dc.tfidf_top_terms(df, top=10))
    assert terms["python"] == 0                    # in all 3 -> idf = log(1) = 0
    assert terms["sql"] > 0


def test_validate_passes_clean_and_catches_errors():
    assert dc.validate(CLEAN) == []
    bad = CLEAN.copy()
    bad.loc[0, "Status"] = "Ghosted"
    bad.loc[1, "Salary_Norm"] = 1.5
    problems = dc.validate(bad)
    assert "unknown status label" in problems and "Salary_Norm outside [0, 1]" in problems
