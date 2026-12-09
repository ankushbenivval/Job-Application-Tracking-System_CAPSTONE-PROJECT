JATS - Job Application Tracking System (Group 6)
================================================

Install:   pip install -r requirements.txt
Run:       python main.py            (loads applications.csv, 14-option menu)
Test:      python -m pytest -q       (66 tests)

Files
  main.py              Member 1  menu, validation, Boolean filters, deadline scheduler,
                                 Tracker (loads and saves all data files)
  dsa_models.py        Member 2  JobApplication, hash-table store, undo/redo stacks,
                                 interview planner (min-heap), merge sort, search index
  generate_dataset.py  Member 3  creates raw_applications.csv
  data_cleaning.py     Member 3  python data_cleaning.py -> applications.csv (already done);
                                 also near-duplicate, outlier, TF-IDF and validation checks
  visualizer.py        Member 4  metrics, funnel, follow-up list and 6 charts (fig/ folder)
  numerical_models.py  Member 5  least squares (line and curve), skill match, job score,
                                 weight presets, PCA

Each module can also be run on its own (python visualizer.py etc.) to print its results.

Files written by the program
  applications.csv      overwritten by Save (menu 13); the first save keeps applications.csv.bak
  deadlines.csv         deadlines entered with Add job
  interviews.csv        interviews in the planner (menu 9)

Note: "Upcoming deadlines" and "days waiting" use today's date, so results change over time.
