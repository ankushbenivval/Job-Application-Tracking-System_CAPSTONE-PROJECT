import csv
import os
import shutil
from datetime import date

import pytest

import main as m

TODAY = date(2026, 11, 3)
SMALL = [
    (101, "Infosys", "Data Analyst", "2026-10-02", 65000, "python;sql;excel", "Applied", "x"),
    (102, "TCS", "Python Developer", "2026-09-20", 58000, "python;django;git", "Interviewing", "x"),
    (103, "Wipro", "Data Analyst", "2026-10-15", 52000, "excel;power bi", "Applied", "x"),
    (104, "Accenture", "ML Intern", "2026-09-05", 40000, "python;pandas", "Rejected", "x"),
    (105, "Deloitte", "Data Analyst", "2026-10-10", 72000, "sql;python;tableau", "Interviewing", "x"),
    (106, "HCL", "Business Analyst", "2026-09-28", 61000, "excel", "Offered", "x"),
]
DEADLINES = {101: "2026-11-08", 102: "2026-11-05", 103: "2026-11-12", 105: "2026-11-04"}


@pytest.fixture
def small(tmp_path):
    data, dl = tmp_path / "apps.csv", tmp_path / "deadlines.csv"
    with open(data, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Application_ID", "Company", "Role", "Date_Applied", "Salary",
                    "Skills_Required", "Status", "Description"])
        w.writerows(SMALL)
    with open(dl, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Application_ID", "Deadline"])
        w.writerows(DEADLINES.items())
    return m.Tracker(str(data), str(dl))


@pytest.fixture
def real(tmp_path):
    data = tmp_path / "applications.csv"
    shutil.copyfile(m.DATA_FILE, data)
    return m.Tracker(str(data), str(tmp_path / "deadlines.csv"))


# ---- Boolean filters
def test_and_filter(small):
    r = m.filter_jobs(small.store.all(), status="Applied", role="Data Analyst", min_salary=60000)
    assert [a.app_id for a in r] == [101]


def test_or_filter(small):
    r = m.filter_any_status(small.store.all(), ["Offered", "Rejected"])
    assert sorted(a.app_id for a in r) == [104, 106]


def test_not_filter(small):
    r = m.filter_jobs(small.store.all(), exclude=["Rejected"])
    assert 104 not in [a.app_id for a in r] and len(r) == 5


def test_empty_filter_returns_all(small):
    assert len(m.filter_jobs(small.store.all())) == 6


# ---- greedy scheduler
def test_greedy_order(small):
    assert [a.app_id for _, a in m.prioritise_deadlines(small, TODAY)] == [105, 102, 101, 103]


def test_greedy_skips_past_and_closed(small):
    assert [a.app_id for _, a in m.prioritise_deadlines(small, date(2026, 11, 6))] == [101, 103]
    small.change_status(101, "Rejected")                 # closed -> skipped
    assert [a.app_id for _, a in m.prioritise_deadlines(small, date(2026, 11, 6))] == [103]


# ---- integration with Module 2
def test_unknown_id(small):
    assert small.store.get(999) is None


def test_status_change_and_undo(small):
    assert small.change_status(101, "Offered") == "Applied"
    assert small.undo() == (101, "Applied")
    assert small.store.get(101).status == "Applied"
    assert small.undo() is None


def test_add_uses_next_id_and_deadline(small):
    app = small.add("Zoho", "Data Analyst", 50000, ["sql"], "2026-11-20", today=TODAY)
    assert app.app_id == 107 and small.deadlines[107] == "2026-11-20"
    assert small.dirty


# ---- integration with the real cleaned dataset
def test_real_data_loads_without_changes(real):
    assert len(real.store) == 86
    roles = {a.role for a in real.store.all()}
    assert "ML Intern" in roles and "Ml Intern" not in roles
    assert "TCS" in {a.company for a in real.store.all()}


def test_save_round_trip_is_lossless(real):
    before = real.to_dataframe(as_text_dates=True)[m.COLUMNS]
    real.save()
    again = m.Tracker(real.data_file, real.deadline_file)
    after = again.to_dataframe(as_text_dates=True)[m.COLUMNS]
    assert before.sort_values("Application_ID").reset_index(drop=True).equals(
        after.sort_values("Application_ID").reset_index(drop=True))


def test_edit_reaches_analytics(real):
    import visualizer as viz
    first = viz.summary_metrics(real.to_dataframe())["counts"]
    pending = next(a for a in real.store.all() if a.status == "Applied")
    real.change_status(pending.app_id, "Offered")
    second = viz.summary_metrics(real.to_dataframe())["counts"]
    assert second["Offered"] == first["Offered"] + 1
    assert second["Applied"] == first["Applied"] - 1


def test_original_csv_has_backup_after_first_save(real):
    real.save()
    assert os.path.exists(real.data_file + ".bak")


def test_greedy_matches_sorted_order(small):
    """Greedy loop, merge-sort version and plain sorting must all agree."""
    for i, d in enumerate(["2026-12-20", "2026-11-30", "2026-12-05", "2026-11-18", "2026-12-01"]):
        small.deadlines[101 + i] = d
    small.deadlines.pop(106, None)
    greedy = [(d, a.app_id) for d, a in m.prioritise_deadlines_greedy(small, TODAY)]
    fast = [(d, a.app_id) for d, a in m.prioritise_deadlines(small, TODAY)]
    assert fast == greedy
    expected = sorted((small.deadlines[a.app_id], a.app_id) for a in small.store.all()
                      if a.app_id in small.deadlines and a.status in ("Applied", "Interviewing"))
    assert greedy == expected and len(greedy) == 4


# ---- end-semester additions
def test_not_filter_several_statuses_de_morgan(small):
    apps = small.store.all()
    r = m.filter_jobs(apps, exclude=["Rejected", "Offered"])
    assert sorted(a.app_id for a in r) == [101, 102, 103, 105]
    # NOT (A OR B) gives the same set as (NOT A) AND (NOT B)
    by_or = [a for a in apps if not (a.status == "Rejected" or a.status == "Offered")]
    assert [a.app_id for a in r] == [a.app_id for a in by_or]


def test_date_range_filter(small):
    r = m.filter_jobs(small.store.all(), date_from="2026-09-20", date_to="2026-10-02")
    assert sorted(a.app_id for a in r) == [101, 102, 106]
    assert len(m.filter_jobs(small.store.all(), date_from="2026-10-11")) == 1   # only 103


def test_redo_through_tracker(small):
    small.change_status(102, "Offered")
    small.undo()
    assert small.redo() == (102, "Offered")
    assert small.redo() is None


def test_interviews_survive_save_and_reload(small):
    small.schedule_interview(102, "2026-11-05 10:00")
    small.schedule_interview(105, "2026-11-04 14:30")
    small.save()
    again = m.Tracker(small.data_file, small.deadline_file)
    assert again.store.planner.upcoming(5) == [(105, "2026-11-04 14:30"), (102, "2026-11-05 10:00")]
    assert again.next_interview() == (105, "2026-11-04 14:30")
    with pytest.raises(ValueError):
        again.schedule_interview(101, "next Monday")


def test_new_job_is_searchable_immediately(small):
    small.add("Zoho", "Data Analyst", 50000, ["kubernetes"], today=TODAY)
    assert [a.company for a in small.index.search("kubernetes")] == ["Zoho"]
