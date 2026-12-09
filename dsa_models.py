"""
JATS - Job Application Tracking System
Module 2: Data Structures & Search Engine (dsa_models.py)
Author : Aakar Bhardwaj (US2603AIH57)
"""
import heapq
from collections import deque
from datetime import datetime

VALID_STATUSES = ("Applied", "Interviewing", "Offered", "Rejected")


def tidy_name(text):
    """Capitalise each word, but leave words that are already all capitals
    (TCS, HCL, ML) alone, so str.title() does not turn them into Tcs / Ml."""
    return " ".join(w if (w.isupper() and len(w) > 1) else w.capitalize()
                    for w in text.split())


# ======================================================================
# 1. OBJECT-ORIENTED DESIGN
# ======================================================================
class JobApplication:
    """One job application record."""

    def __init__(self, app_id, company, role, date_applied, salary,
                 skills_required, status="Applied", description=""):
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {status}")
        datetime.strptime(date_applied, "%Y-%m-%d")      # validates the date
        self.app_id = int(app_id)
        self.company = tidy_name(company)
        self.role = tidy_name(role)
        self.date_applied = date_applied
        self.salary = int(salary)
        self.skills_required = [s.strip().lower() for s in skills_required]
        self.status = status
        self.description = description

    def update_status(self, new_status):
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {new_status}")
        old = self.status
        self.status = new_status
        return old

    def to_dict(self):
        return {"Application_ID": self.app_id, "Company": self.company,
                "Role": self.role, "Date_Applied": self.date_applied,
                "Salary": self.salary,
                "Skills_Required": ";".join(self.skills_required),
                "Status": self.status, "Description": self.description}

    @classmethod
    def from_dict(cls, row):
        return cls(row["Application_ID"], row["Company"], row["Role"],
                   row["Date_Applied"], row["Salary"],
                   row["Skills_Required"].split(";"), row["Status"],
                   row.get("Description", ""))

    def __repr__(self):
        return f"<#{self.app_id} {self.company} | {self.role} | {self.status}>"


# ======================================================================
# 2. STACK  (LIFO) - undo history
# ======================================================================
class Stack:
    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self):
        return None if self.is_empty() else self._items[-1]

    def is_empty(self):
        return len(self._items) == 0

    def __len__(self):
        return len(self._items)


# ======================================================================
# 3. QUEUE  (FIFO) - interview schedule
# ======================================================================
class InterviewQueue:
    def __init__(self):
        self._q = deque()

    def enqueue(self, app_id, when):
        self._q.append((app_id, when))

    def dequeue(self):
        if self.is_empty():
            raise IndexError("dequeue from empty queue")
        return self._q.popleft()           # O(1), unlike list.pop(0)

    def peek(self):
        return None if self.is_empty() else self._q[0]

    def is_empty(self):
        return len(self._q) == 0

    def __len__(self):
        return len(self._q)


# ======================================================================
# 3b. PRIORITY QUEUE (min-heap) - interviews in date order
# ======================================================================
class InterviewPlanner:
    """Interviews kept in a binary min-heap keyed on their date and time, so
    the earliest interview always comes out first, whatever order they were
    added in. push and pop are O(log n); peek is O(1)."""

    FORMAT = "%Y-%m-%d %H:%M"

    def __init__(self):
        self._heap = []
        self._count = 0                     # tie-breaker: equal times keep insertion order

    def push(self, app_id, when):
        moment = datetime.strptime(when, self.FORMAT)     # validates the text
        heapq.heappush(self._heap, (moment, self._count, app_id, when))
        self._count += 1

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from empty planner")
        _, _, app_id, when = heapq.heappop(self._heap)
        return app_id, when

    def peek(self):
        if self.is_empty():
            return None
        _, _, app_id, when = self._heap[0]
        return app_id, when

    def upcoming(self, k=5):
        """The next k interviews in order, without removing them."""
        return [(a, w) for _, _, a, w in heapq.nsmallest(k, self._heap)]

    def is_empty(self):
        return len(self._heap) == 0

    def __len__(self):
        return len(self._heap)


# ======================================================================
# 4. HASH TABLE STORE
# ======================================================================
class ApplicationStore:
    """Applications kept in a dict (hash table) keyed by Application_ID."""

    def __init__(self):
        self.table = {}                    # app_id -> JobApplication
        self.undo_stack = Stack()
        self.redo_stack = Stack()
        self.planner = InterviewPlanner()  # interviews in date order (min-heap)

    def add(self, app):
        if app.app_id in self.table:
            raise KeyError(f"Duplicate Application_ID {app.app_id}")
        self.table[app.app_id] = app

    def get(self, app_id):                 # O(1) average
        return self.table.get(app_id)

    def remove(self, app_id):
        return self.table.pop(app_id, None)

    def next_id(self):
        return max(self.table, default=100) + 1

    def change_status(self, app_id, new_status):
        app = self.get(app_id)
        if app is None:
            raise KeyError(f"No application {app_id}")
        old = app.update_status(new_status)
        self.undo_stack.push((app_id, old))       # remember for undo
        self.redo_stack = Stack()                 # a new change ends the redo chain
        return old

    def undo_last_change(self):
        if self.undo_stack.is_empty():
            return None
        app_id, old_status = self.undo_stack.pop()
        app = self.table[app_id]
        self.redo_stack.push((app_id, app.status))  # so the undo can be redone
        app.status = old_status
        return app_id, old_status

    def redo_last_change(self):
        if self.redo_stack.is_empty():
            return None
        app_id, new_status = self.redo_stack.pop()
        app = self.table[app_id]
        self.undo_stack.push((app_id, app.status))
        app.status = new_status
        return app_id, new_status

    def all(self):
        return list(self.table.values())

    def __len__(self):
        return len(self.table)


# ======================================================================
# 5. SORTING - merge sort (divide and conquer)
# ======================================================================
def merge_sort(items, key, reverse=False):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        take_left = (a >= b) if reverse else (a <= b)    # <= keeps it stable
        if take_left:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def sort_by_date(apps, newest_first=False):
    return merge_sort(apps, key=lambda a: a.date_applied, reverse=newest_first)


def sort_by_salary(apps, highest_first=True):
    return merge_sort(apps, key=lambda a: a.salary, reverse=highest_first)


# ======================================================================
# 6. TEXT SEARCH
# ======================================================================
def _words(text):
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return set(cleaned.split())


def keyword_search(apps, query):
    """Return apps whose description, role or skills contain EVERY query
    word, ranked by how many times the words appear."""
    terms = _words(query)
    if not terms:
        return []
    results = []
    for a in apps:
        text = f"{a.role} {a.description} {' '.join(a.skills_required)}"
        words = _words(text)
        if terms <= words:                         # all terms present
            low = text.lower()
            score = sum(low.count(t) for t in terms)
            results.append((score, a))
    results = merge_sort(results, key=lambda r: r[0], reverse=True)
    return [a for _, a in results]


class SearchIndex:
    """Inverted index: word -> set of application IDs whose text contains it.
    A query only looks at the IDs found in every term's set, instead of
    scanning all applications. Results are identical to keyword_search()."""

    def __init__(self, apps=()):
        self.index = {}          # word -> set of app_ids
        self.text = {}           # app_id -> lower-case searchable text
        self.apps = {}           # app_id -> JobApplication
        self.position = {}       # app_id -> insertion order (keeps ties stable)
        for a in apps:
            self.add(a)

    def add(self, app):
        text = f"{app.role} {app.description} {' '.join(app.skills_required)}"
        self.apps[app.app_id] = app
        self.text[app.app_id] = text.lower()
        self.position.setdefault(app.app_id, len(self.position))
        for w in _words(text):
            self.index.setdefault(w, set()).add(app.app_id)

    def search(self, query):
        terms = _words(query)
        if not terms:
            return []
        sets = sorted((self.index.get(t, set()) for t in terms), key=len)
        hits = set(sets[0]).intersection(*sets[1:])        # smallest set first
        ordered = sorted(hits, key=self.position.get)
        results = [(sum(self.text[i].count(t) for t in terms), self.apps[i])
                   for i in ordered]
        results = merge_sort(results, key=lambda r: r[0], reverse=True)
        return [a for _, a in results]


# ======================================================================
# sample data used for development until the cleaned CSV is ready
# ======================================================================
def sample_store():
    s = ApplicationStore()
    rows = [
        (101, "Infosys", "Data Analyst", "2026-10-02", 65000, ["python", "sql", "excel"], "Applied",
         "Analyse sales data using SQL and Excel; build Python reports."),
        (102, "TCS", "Python Developer", "2026-09-20", 58000, ["python", "django", "git"], "Interviewing",
         "Develop backend services in Python with Django."),
        (103, "Wipro", "Data Analyst", "2026-10-15", 52000, ["excel", "power bi"], "Applied",
         "Prepare dashboards in Power BI and Excel."),
        (104, "Accenture", "ML Intern", "2026-09-05", 40000, ["python", "pandas", "ml"], "Rejected",
         "Assist with machine learning experiments in Python and Pandas."),
        (105, "Deloitte", "Data Analyst", "2026-10-10", 72000, ["sql", "python", "tableau"], "Interviewing",
         "SQL heavy role: write SQL queries, Python automation, Tableau visuals."),
        (106, "HCL", "Business Analyst", "2026-09-28", 61000, ["excel", "communication"], "Offered",
         "Gather requirements and present Excel based reports to clients."),
    ]
    for r in rows:
        s.add(JobApplication(*r))
    return s


if __name__ == "__main__":
    store = sample_store()
    print("Lookup #105        :", store.get(105))
    print("By salary (high)   :", [a.app_id for a in sort_by_salary(store.all())])
    print("By date (oldest)   :", [a.app_id for a in sort_by_date(store.all())])
    print("Search 'sql python':", keyword_search(store.all(), "sql python"))

    store.change_status(101, "Interviewing")
    store.change_status(101, "Offered")
    print("After two changes  :", store.get(101))
    print("Undo               ->", store.undo_last_change(), store.get(101))
    print("Undo               ->", store.undo_last_change(), store.get(101))
    print("Undo (empty)       ->", store.undo_last_change())

    print("Redo               ->", store.redo_last_change(), store.get(101))

    # FIFO queue: interviews come out in the order they were added
    q = InterviewQueue()
    for app_id, when in [(102, "2026-11-05 10:00"), (105, "2026-11-04 14:30"),
                         (101, "2026-11-08 11:00")]:
        q.enqueue(app_id, when)
        store.planner.push(app_id, when)
    print("FIFO queue order   :", [q.dequeue() for _ in range(len(q))])
    # min-heap planner: interviews come out earliest first
    print("Heap planner order :", [store.planner.pop() for _ in range(len(store.planner))])

    idx = SearchIndex(store.all())
    print("Index 'sql python' :", idx.search("sql python"))
