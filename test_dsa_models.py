import pytest
import dsa_models as d


def test_class_cleans_fields():
    a = d.JobApplication(1, " zomato ", "data analyst", "2026-11-01", "70000", ["Python ", "SQL"])
    assert a.company == "Zomato" and a.role == "Data Analyst"
    assert a.salary == 70000 and a.skills_required == ["python", "sql"]


def test_invalid_status_and_date_rejected():
    with pytest.raises(ValueError):
        d.JobApplication(1, "X", "Y", "2026-11-01", 1, [], "Ghosted")
    with pytest.raises(ValueError):
        d.JobApplication(1, "X", "Y", "01/11/2026", 1, [])


def test_dict_round_trip():
    a = d.sample_store().get(101)
    b = d.JobApplication.from_dict(a.to_dict())
    assert b.to_dict() == a.to_dict()


def test_hash_lookup_and_duplicate():
    s = d.sample_store()
    assert s.get(104).company == "Accenture"
    assert s.get(999) is None
    with pytest.raises(KeyError):
        s.add(d.JobApplication(101, "A", "B", "2026-01-01", 1, []))


def test_undo_stack_lifo():
    s = d.sample_store()
    s.change_status(101, "Interviewing")
    s.change_status(101, "Offered")
    assert s.undo_last_change() == (101, "Interviewing")
    assert s.undo_last_change() == (101, "Applied")
    assert s.undo_last_change() is None


def test_queue_fifo():
    q = d.InterviewQueue()
    q.enqueue(1, "a"); q.enqueue(2, "b"); q.enqueue(3, "c")
    assert [q.dequeue()[0] for _ in range(3)] == [1, 2, 3]
    with pytest.raises(IndexError):
        q.dequeue()


def test_merge_sort_matches_builtin():
    import random
    nums = [random.randint(0, 1000) for _ in range(200)]
    assert d.merge_sort(nums, key=lambda x: x) == sorted(nums)


def test_sort_by_salary_and_date():
    apps = d.sample_store().all()
    assert [a.app_id for a in d.sort_by_salary(apps)] == [105, 101, 106, 102, 103, 104]
    assert [a.app_id for a in d.sort_by_date(apps)] == [104, 102, 106, 101, 105, 103]


def test_keyword_search_and_ranking():
    apps = d.sample_store().all()
    assert [a.app_id for a in d.keyword_search(apps, "SQL python")] == [105, 101]
    assert d.keyword_search(apps, "kubernetes") == []


def test_redo_after_undo():
    s = d.sample_store()
    s.change_status(101, "Interviewing")
    s.change_status(101, "Offered")
    s.undo_last_change(); s.undo_last_change()
    assert s.redo_last_change() == (101, "Interviewing")
    assert s.redo_last_change() == (101, "Offered")
    assert s.redo_last_change() is None
    s.undo_last_change()
    s.change_status(102, "Rejected")            # a new change clears redo
    assert s.redo_last_change() is None


def test_planner_returns_earliest_first():
    p = d.InterviewPlanner()
    p.push(102, "2026-11-05 10:00")
    p.push(105, "2026-11-04 14:30")
    p.push(101, "2026-11-08 11:00")
    p.push(106, "2026-11-04 09:00")
    assert p.upcoming(2) == [(106, "2026-11-04 09:00"), (105, "2026-11-04 14:30")]
    assert [p.pop()[0] for _ in range(4)] == [106, 105, 102, 101]
    assert p.peek() is None
    with pytest.raises(ValueError):
        p.push(1, "tomorrow")


def test_index_matches_linear_search():
    import csv, os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "applications.csv")
    with open(path, newline="", encoding="utf-8") as f:
        apps = [d.JobApplication.from_dict(r) for r in csv.DictReader(f)]
    idx = d.SearchIndex(apps)
    for q in ["sql python", "python", "power bi", "machine learning", "linux", "kubernetes", ""]:
        assert [a.app_id for a in idx.search(q)] == [a.app_id for a in d.keyword_search(apps, q)]
