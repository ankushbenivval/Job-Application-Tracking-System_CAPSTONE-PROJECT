"""
JATS - Job Application Tracking System
Module 1: Core Application Logic & Control Flow (main.py)
Author : Ankush Beniwal (US2603AIH59)

Integrated build. main.py owns the menu, the input validation, the Boolean
filters and the greedy deadline scheduler, and connects the other four modules:

    dsa_models.py       Module 2   store, undo stack, interview queue, sort, search
    data_cleaning.py    Module 3   produced applications.csv (run once, separately)
    visualizer.py       Module 4   metrics and charts
    numerical_models.py Module 5   trend line, offers per application, job score
"""
import csv
import os
import shutil
from datetime import date, datetime

import pandas as pd

import dsa_models as dsa
import numerical_models as nm
import visualizer as viz

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "applications.csv")
DEADLINE_FILE = os.path.join(HERE, "deadlines.csv")
FIG_DIR = os.path.join(HERE, "fig")

VALID_STATUSES = list(dsa.VALID_STATUSES)
COLUMNS = ["Application_ID", "Company", "Role", "Date_Applied", "Salary",
           "Skills_Required", "Status", "Description", "Salary_Imputed", "Salary_Norm"]


# ======================================================================
# Tracker: the one object that holds the whole application state
# ======================================================================
class Tracker:
    """Owns the ApplicationStore (Module 2) plus the data main.py itself needs:
    optional deadlines, the set of imputed salaries, the keyword search index
    and an unsaved-changes flag."""

    def __init__(self, data_file=DATA_FILE, deadline_file=DEADLINE_FILE,
                 interview_file=None):
        self.data_file = data_file
        self.deadline_file = deadline_file
        self.interview_file = interview_file or os.path.join(
            os.path.dirname(os.path.abspath(data_file)), "interviews.csv")
        self.store = dsa.ApplicationStore()
        self.index = dsa.SearchIndex()
        self.deadlines = {}          # app_id -> "YYYY-MM-DD"
        self.imputed = set()         # ids whose salary was filled in by Module 3
        self.dirty = False
        self.load()

    # ------------------------------------------------------------ persistence
    def load(self):
        self.store = dsa.ApplicationStore()
        self.imputed.clear()
        with open(self.data_file, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.store.add(dsa.JobApplication.from_dict(row))
                if row.get("Salary_Imputed", "").strip().lower() == "true":
                    self.imputed.add(int(row["Application_ID"]))
        self.deadlines = {}
        if os.path.exists(self.deadline_file):
            with open(self.deadline_file, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    self.deadlines[int(row["Application_ID"])] = row["Deadline"]
        if os.path.exists(self.interview_file):
            with open(self.interview_file, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    self.store.planner.push(int(row["Application_ID"]), row["When"])
        self.index = dsa.SearchIndex(self.store.all())
        self.dirty = False

    def save(self):
        """Write both files back. The first save keeps a .bak of the original."""
        backup = self.data_file + ".bak"
        if os.path.exists(self.data_file) and not os.path.exists(backup):
            shutil.copyfile(self.data_file, backup)
        df = self.to_dataframe(as_text_dates=True)
        df[COLUMNS].to_csv(self.data_file, index=False)
        with open(self.deadline_file, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Application_ID", "Deadline"])
            for app_id in sorted(self.deadlines):
                if self.store.get(app_id):
                    w.writerow([app_id, self.deadlines[app_id]])
        with open(self.interview_file, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Application_ID", "When"])
            for app_id, when in self.store.planner.upcoming(len(self.store.planner)):
                w.writerow([app_id, when])
        self.dirty = False

    # ------------------------------------------------------------ DataFrame view
    def to_dataframe(self, as_text_dates=False):
        """Rebuild the table that Modules 4 and 5 expect from the live store,
        so charts and models always reflect the latest edits."""
        rows = []
        for a in self.store.all():
            r = a.to_dict()
            r["Salary_Imputed"] = a.app_id in self.imputed
            rows.append(r)
        df = pd.DataFrame(rows, columns=COLUMNS[:-1])
        lo, hi = df["Salary"].min(), df["Salary"].max()
        df["Salary_Norm"] = ((df["Salary"] - lo) / (hi - lo)).round(3) if hi > lo else 0.0
        if not as_text_dates:
            df["Date_Applied"] = pd.to_datetime(df["Date_Applied"])
        return df

    # ------------------------------------------------------------ operations
    def add(self, company, role, salary, skills, deadline=None, today=None):
        today = today or date.today()
        app = dsa.JobApplication(self.store.next_id(), company, role,
                                 today.isoformat(), salary, skills)
        self.store.add(app)
        self.index.add(app)                  # new jobs are searchable at once
        if deadline:
            self.deadlines[app.app_id] = deadline
        self.dirty = True
        return app

    def change_status(self, app_id, new_status):
        old = self.store.change_status(app_id, new_status)
        self.dirty = True
        return old

    def undo(self):
        result = self.store.undo_last_change()
        if result:
            self.dirty = True
        return result

    def redo(self):
        result = self.store.redo_last_change()
        if result:
            self.dirty = True
        return result

    def schedule_interview(self, app_id, when):
        self.store.planner.push(app_id, when)    # raises ValueError on a bad time
        self.dirty = True

    def next_interview(self):
        if self.store.planner.is_empty():
            return None
        self.dirty = True
        return self.store.planner.pop()


# ======================================================================
# Input helpers (validation)
# ======================================================================
def read_int(prompt, low=None, high=None):
    """Keep asking until the user types a valid whole number in range."""
    while True:
        raw = input(prompt).strip()
        if not raw.lstrip("-").isdigit():
            print("  Please enter a number.")
            continue
        value = int(raw)
        if (low is not None and value < low) or (high is not None and value > high):
            print(f"  Please enter a value between {low} and {high}.")
            continue
        return value


def read_date(prompt):
    """Accept YYYY-MM-DD or leave blank for no date."""
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return None
        try:
            datetime.strptime(raw, "%Y-%m-%d")
            return raw
        except ValueError:
            print("  Use the format YYYY-MM-DD, e.g. 2026-11-20.")


def read_datetime(prompt):
    """Accept 'YYYY-MM-DD HH:MM' (the interview planner's format)."""
    while True:
        raw = input(prompt).strip()
        try:
            datetime.strptime(raw, dsa.InterviewPlanner.FORMAT)
            return raw
        except ValueError:
            print("  Use the format YYYY-MM-DD HH:MM, e.g. 2026-11-05 10:00.")


def read_text(prompt):
    """A non-empty line of text."""
    while True:
        raw = input(prompt).strip()
        if raw:
            return raw
        print("  This field cannot be empty.")


# ======================================================================
# Boolean filters (AND / OR / NOT) over JobApplication objects
# ======================================================================
def matches(app, status=None, role=None, min_salary=None, exclude=(),
            date_from=None, date_to=None):
    """Every supplied condition is joined with AND. A condition left as None
    (or an empty exclude list) is treated as True, so it does not filter.
    exclude: NOT (s1 OR s2 OR ...) = (NOT s1) AND (NOT s2) ... (De Morgan).
    Dates are YYYY-MM-DD text, so text comparison equals date comparison."""
    cond_status = (status is None) or (app.status == status)
    cond_role = (role is None) or (app.role.lower() == role.lower())
    cond_salary = (min_salary is None) or (app.salary >= min_salary)
    cond_not = all(app.status != s for s in exclude)
    cond_from = (date_from is None) or (app.date_applied >= date_from)
    cond_to = (date_to is None) or (app.date_applied <= date_to)
    return (cond_status and cond_role and cond_salary and cond_not
            and cond_from and cond_to)


def filter_jobs(apps, status=None, role=None, min_salary=None, exclude=(),
                date_from=None, date_to=None):
    return [a for a in apps
            if matches(a, status, role, min_salary, exclude, date_from, date_to)]


def filter_any_status(apps, statuses):
    """OR filter: keep an application if its status is ANY of the given ones."""
    return [a for a in apps if any(a.status == s for s in statuses)]


# ======================================================================
# Greedy deadline scheduler (earliest deadline first)
# ======================================================================
def days_left(deadline, today):
    return (datetime.strptime(deadline, "%Y-%m-%d").date() - today).days


def _upcoming(tracker, today):
    """(deadline, application) pairs that still matter: the application is
    active (Applied or Interviewing) and the deadline has not passed."""
    out = []
    for app_id, deadline in tracker.deadlines.items():
        app = tracker.store.get(app_id)
        if app and app.status in ("Applied", "Interviewing") \
                and days_left(deadline, today) >= 0:
            out.append((deadline, app))
    return out


def prioritise_deadlines_greedy(tracker, today=None):
    """Greedy choice, written out step by step: always take the task whose
    deadline is closest. Each round scans what is left, so this is O(n^2)."""
    pending = _upcoming(tracker, today or date.today())
    order = []
    while pending:                                    # pick the minimum each round
        nearest = min(pending, key=lambda p: (p[0], p[1].app_id))
        order.append(nearest)
        pending.remove(nearest)
    return order


def prioritise_deadlines(tracker, today=None):
    """Same order as the greedy loop (earliest deadline first), produced with
    Module 2's merge sort in O(n log n). This is the version the menu uses."""
    pending = _upcoming(tracker, today or date.today())
    return dsa.merge_sort(pending, key=lambda p: (p[0], p[1].app_id))


# ======================================================================
# Display helpers
# ======================================================================
def show_table(rows, limit=15):
    if not rows:
        print("  No applications match.")
        return
    print(f"  {'ID':<5} {'Company':<14} {'Role':<22} {'Date':<11} {'Salary':>7}  Status")
    for a in rows[:limit]:
        print(f"  {a.app_id:<5} {a.company:<14} {a.role:<22} {a.date_applied:<11} "
              f"{a.salary:>7}  {a.status}")
    if len(rows) > limit:
        print(f"  ... {len(rows) - limit} more not shown")
    print(f"  ({len(rows)} result{'s' if len(rows) != 1 else ''})")


# ======================================================================
# Menu actions
# ======================================================================
def add_job(t):
    company = read_text("Company : ")
    role = read_text("Role    : ")
    salary = read_int("Salary  : ", 0, 10_000_000)
    raw = input("Skills required (comma separated, blank if none): ")
    skills = [s.strip() for s in raw.split(",") if s.strip()]
    deadline = read_date("Next deadline (YYYY-MM-DD, blank if none): ")
    app = t.add(company, role, salary, skills, deadline)
    print(f"  Added application #{app.app_id}: {app.role} at {app.company}.")


def update_status(t):
    app = t.store.get(read_int("Application ID: "))          # O(1) hash lookup
    if app is None:
        print("  No application with that ID.")
        return
    print(f"  Current: {app}")
    for i, s in enumerate(VALID_STATUSES, start=1):
        print(f"  {i}. {s}")
    choice = read_int("New status: ", 1, len(VALID_STATUSES))
    old = t.change_status(app.app_id, VALID_STATUSES[choice - 1])
    print(f"  #{app.app_id} changed: {old} -> {app.status}")


def undo_status(t):
    result = t.undo()
    if result is None:
        print("  Nothing to undo.")
    else:
        app_id, old = result
        print(f"  Undone: #{app_id} is back to {old}.")


def redo_status(t):
    result = t.redo()
    if result is None:
        print("  Nothing to redo.")
    else:
        app_id, new = result
        print(f"  Redone: #{app_id} is {new} again.")


def filter_menu(t):
    print("  a) AND filter (status, role, minimum salary)")
    print("  b) OR filter  (any of several statuses)")
    print("  c) NOT filter (exclude one or more statuses)")
    print("  d) Date range (applied between two dates)")
    mode = input("  Choose a/b/c/d: ").strip().lower()
    apps = t.store.all()
    if mode == "a":
        status = input("  Status (blank = any): ").strip().title() or None
        role = input("  Role (blank = any): ").strip() or None
        raw = input("  Minimum salary (blank = any): ").strip()
        min_sal = int(raw) if raw.isdigit() else None
        result = filter_jobs(apps, status, role, min_sal)
    elif mode == "b":
        raw = input("  Statuses separated by commas: ")
        result = filter_any_status(apps, [s.strip().title() for s in raw.split(",")])
    elif mode == "c":
        raw = input("  Statuses to exclude, separated by commas: ")
        result = filter_jobs(apps, exclude=[s.strip().title() for s in raw.split(",") if s.strip()])
    elif mode == "d":
        date_from = read_date("  From (YYYY-MM-DD, blank = no limit): ")
        date_to = read_date("  To   (YYYY-MM-DD, blank = no limit): ")
        result = dsa.sort_by_date(filter_jobs(apps, date_from=date_from, date_to=date_to))
    else:
        print("  Unknown option.")
        return
    show_table(result)


def sort_menu(t):
    print("  1. Date applied, oldest first     2. Date applied, newest first")
    print("  3. Salary, highest first          4. Salary, lowest first")
    c = read_int("  Choose 1-4: ", 1, 4)
    apps = t.store.all()
    result = {1: lambda: dsa.sort_by_date(apps),
              2: lambda: dsa.sort_by_date(apps, newest_first=True),
              3: lambda: dsa.sort_by_salary(apps),
              4: lambda: dsa.sort_by_salary(apps, highest_first=False)}[c]()
    show_table(result)


def search_menu(t):
    query = read_text("  Keywords (every word must appear): ")
    show_table(t.index.search(query))         # inverted index (Module 2)


def interview_menu(t):
    planner = t.store.planner                 # min-heap: earliest interview first
    print("  1. Schedule an interview   2. Show upcoming   3. Mark next as done")
    c = read_int("  Choose 1-3: ", 1, 3)
    if c == 1:
        app = t.store.get(read_int("  Application ID: "))
        if app is None:
            print("  No application with that ID.")
            return
        when = read_datetime("  Date and time (YYYY-MM-DD HH:MM): ")
        t.schedule_interview(app.app_id, when)
        print(f"  Scheduled interview for #{app.app_id} ({app.company}) at {when}.")
    elif c == 2:
        if planner.is_empty():
            print("  No interviews scheduled.")
            return
        for rank, (app_id, when) in enumerate(planner.upcoming(5), start=1):
            app = t.store.get(app_id)
            print(f"  {rank}. {when}  #{app_id} {app.company if app else '?'}")
        print(f"  ({len(planner)} scheduled in total)")
    else:
        done = t.next_interview()
        if done is None:
            print("  No interviews scheduled.")
        else:
            app = t.store.get(done[0])
            print(f"  Done: #{done[0]} {app.company if app else '?'} at {done[1]}")


def show_priorities(t, today=None):
    today = today or date.today()
    order = prioritise_deadlines(t, today)
    if not order:
        print("  No upcoming deadlines.")
        return
    for rank, (deadline, a) in enumerate(order, start=1):
        d = days_left(deadline, today)
        flag = "  <-- prepare first" if rank == 1 else ""
        print(f"  {rank}. {a.company:<12} {a.role:<17} {deadline} "
              f"({d} day{'s' if d != 1 else ''}){flag}")


def analytics_menu(t):
    df = t.to_dataframe()
    m = viz.summary_metrics(df, today=date.today().isoformat())
    print(f"  Total applications : {m['total']}")
    for s in VALID_STATUSES:
        print(f"    {s:<13}: {m['counts'][s]}")
    print(f"  Response rate      : {m['response_rate']:.1%}")
    print(f"  Interview rate     : {m['interview_rate']:.1%}")
    print(f"  Offer rate         : {m['offer_rate']:.1%}")
    print(f"  Mean salary        : {m['mean_salary']:,.0f}")
    f = viz.funnel_counts(df)
    print("  Funnel             : " + " -> ".join(f"{k} {v}" for k, v in f.items()))
    print("  Role summary:")
    print("    " + viz.role_summary(df).to_string().replace("\n", "\n    "))
    fu = viz.follow_up_list(df, today=date.today().isoformat())
    print(f"  Waiting more than 30 days with no reply: {len(fu)} (oldest 5 below)")
    if len(fu):
        print("    " + fu.head(5).to_string(index=False).replace("\n", "\n    "))
    role = input("  Metrics for one role only? (role name, blank to skip): ").strip()
    if role:
        sub = viz.metrics_for(df, role=role, today=date.today().isoformat())
        if sub is None:
            print("  No applications for that role.")
        else:
            print(f"  {role.title()}: {sub['total']} applications, interview rate "
                  f"{sub['interview_rate']:.1%}, offer rate {sub['offer_rate']:.1%}")
    if input("  Save the charts to the fig/ folder? (y/n): ").strip().lower() == "y":
        viz.make_all_charts(df, FIG_DIR)
        print(f"  Charts written to {FIG_DIR}")


def models_menu(t):
    df = t.to_dataframe()
    print("  1. Weekly application trend (least squares)")
    print("  2. Applications needed per offer")
    print("  3. Rank applications for my skills")
    c = read_int("  Choose 1-3: ", 1, 3)
    if c == 1:
        fit = nm.weekly_trend(df)
        n = len(fit["weeks"])
        print(f"  y = {fit['m']:.4f} x + {fit['c']:.4f}   (R^2 = {fit['r2']:.3f}, "
              f"fitted on {n} full weeks)")
        print(f"  Predicted applications in week {n + 1}: {fit['m'] * n + fit['c']:.1f}")
    elif c == 2:
        fit = nm.offers_trend(df)
        print(f"  About {fit['apps_per_offer']:.1f} applications per offer "
              f"(k = {fit['k']:.4f}).")
    else:
        raw = read_text("  Your skills (comma separated): ")
        skills = [s.strip().lower() for s in raw.split(",") if s.strip()]
        known = [s for s in skills if s in nm.SKILLS]
        if not known:
            print("  None of those skills are in the tracked vocabulary:")
            print("  " + ", ".join(nm.SKILLS))
            return
        print(f"  Using skills: {', '.join(known)}")
        names = list(nm.PRESETS)
        for i, name in enumerate(names, start=1):
            print(f"    {i}. {name}  {nm.PRESETS[name]}")
        preset = names[read_int("  Priority (1-3): ", 1, 3) - 1]
        min_cov = read_int("  Minimum skill coverage in % (0 = no limit): ", 0, 100) / 100
        top = nm.attractiveness(df, known, nm.PRESETS[preset], min_coverage=min_cov).head(5)
        if top.empty:
            print("  No job meets that coverage. Try a lower limit.")
            return
        print("    " + top.to_string(index=False).replace("\n", "\n    "))


def save_data(t):
    t.save()
    print(f"  Saved {len(t.store)} applications to {os.path.basename(t.data_file)}.")


# ======================================================================
# Main loop
# ======================================================================
MENU = """
============== JATS MAIN MENU ==============
  1. Add job              8. Search by keyword
  2. Update status        9. Interview planner
  3. Undo last status    10. Upcoming deadlines
  4. Redo last status    11. Analytics & charts
  5. Filter jobs         12. Models & job ranking
  6. Sort jobs           13. Save
  7. Show recent         14. Exit
============================================"""


def show_recent(t):
    show_table(dsa.sort_by_date(t.store.all(), newest_first=True), limit=8)


def main(tracker=None):
    t = tracker or Tracker()
    actions = {1: add_job, 2: update_status, 3: undo_status, 4: redo_status,
               5: filter_menu, 6: sort_menu, 7: show_recent, 8: search_menu,
               9: interview_menu, 10: show_priorities, 11: analytics_menu,
               12: models_menu, 13: save_data}
    print(f"Loaded {len(t.store)} applications from {os.path.basename(t.data_file)}.")
    try:
        while True:
            print(MENU)
            choice = read_int("Enter choice (1-14): ", 1, 14)
            if choice == 14:
                break
            actions[choice](t)
    except (EOFError, KeyboardInterrupt):
        print()
    if t.dirty:
        try:
            if input("You have unsaved changes. Save now? (y/n): ").strip().lower() == "y":
                save_data(t)
        except (EOFError, KeyboardInterrupt):
            print("\n  Changes not saved.")
    print("Goodbye!")


if __name__ == "__main__":
    main()
