"""
JATS - Module 3: sample raw dataset generator
Author : Kartik Bhardwaj (US2604AIH23)

Simulates what a Google Form / manual entry sheet really looks like:
mixed date formats, inconsistent capitalisation, missing salaries,
blank statuses and duplicated submissions.
"""
import csv
import random
from datetime import date, timedelta

random.seed(23)

COMPANIES = ["Infosys", "TCS", "Wipro", "Accenture", "Deloitte", "HCL", "Zomato",
             "Flipkart", "Amazon", "Paytm", "Swiggy", "Tech Mahindra", "Capgemini",
             "Razorpay", "Freshworks"]

ROLES = {
    "Data Analyst":      (45000, 75000, ["python", "sql", "excel", "power bi", "tableau", "statistics"]),
    "Python Developer":  (50000, 85000, ["python", "django", "flask", "git", "sql", "api"]),
    "Business Analyst":  (40000, 70000, ["excel", "sql", "communication", "power bi", "presentation"]),
    "ML Intern":         (20000, 40000, ["python", "pandas", "machine learning", "numpy", "statistics"]),
    "Software Engineer": (60000, 110000, ["java", "python", "git", "data structures", "sql", "api"]),
    "Cyber Security Analyst": (50000, 90000, ["networking", "linux", "python", "siem", "firewalls"]),
}

TEMPLATES = [
    "Looking for a {role} with strong {a} and {b} skills. Knowledge of {c} is a plus.",
    "The {role} will use {a} and {b} daily to support business teams. Experience with {c} preferred.",
    "Join our team as a {role}. Must know {a}; {b} and {c} are good to have.",
    "{role} role: work on real projects using {a}, {b} and {c}. Good communication required.",
]

STATUS_VARIANTS = {
    "Applied":      ["Applied", "applied", "APPLIED", " Applied "],
    "Interviewing": ["Interviewing", "interview", "Interview Scheduled", "INTERVIEWING"],
    "Offered":      ["Offered", "offer", "Offer Received"],
    "Rejected":     ["Rejected", "rejected", "Not Selected"],
}
STATUS_WEIGHTS = [0.45, 0.25, 0.10, 0.20]


def messy_date(d):
    """Return the same date in one of the formats people actually type."""
    fmt = random.choice(["%Y-%m-%d", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%m/%d/%Y"])
    return d.strftime(fmt)


def messy_text(s):
    return random.choice([s, s, s, s.lower(), s.upper(), f" {s} "])


TRUE_DATES = {}   # kept aside only to measure cleaning accuracy


def make_rows(n=86):
    rows = []
    start = date(2026, 7, 1)
    for i in range(n):
        role = random.choice(list(ROLES))
        lo, hi, skills = ROLES[role]
        picked = random.sample(skills, 3)
        status = random.choices(list(STATUS_VARIANTS), STATUS_WEIGHTS)[0]
        applied = start + timedelta(days=random.randint(0, 120))
        salary = round(random.randint(lo, hi), -3)
        rows.append({
            "Application_ID": 1001 + i,
            "Company": messy_text(random.choice(COMPANIES)),
            "Role": messy_text(role),
            "Date_Applied": messy_date(applied),
            "Salary": "" if random.random() < 0.12 else salary,
            "Skills_Required": ";".join(picked),
            "Status": "" if random.random() < 0.04 else random.choice(STATUS_VARIANTS[status]),
            "Description": random.choice(TEMPLATES).format(role=role, a=picked[0], b=picked[1], c=picked[2]),
        })
        TRUE_DATES[1001 + i] = applied.isoformat()
    # Duplicate submissions: same application submitted twice (form resubmitted)
    for src in random.sample(rows, 8):
        dup = dict(src)
        rows.append(dup)
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = make_rows()
    with open("raw_applications.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open("true_dates.csv", "w", newline="") as f:
        f.write("Application_ID,True_Date\n")
        for k, v in sorted(TRUE_DATES.items()):
            f.write(f"{k},{v}\n")
    print(f"Wrote raw_applications.csv with {len(rows)} rows")
