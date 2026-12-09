<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=26&duration=2500&pause=600&color=58A6FF&center=true&vCenter=true&width=750&lines=JATS+%E2%80%94+Job+Application+Tracking+System+%5BGroup+6%5D;DSA-Powered+Intelligence+%C2%B7+6+Modules+%C2%B7+66+Tests" alt="Typing SVG" />

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Pandas-orange?style=for-the-badge&logo=pandas&logoColor=white" />
  <img src="https://img.shields.io/badge/NumPy-blue?style=for-the-badge&logo=numpy&logoColor=white" />
  <img src="https://img.shields.io/badge/Matplotlib-red?style=for-the-badge&logo=matplotlib&logoColor=white" />
  <img src="https://img.shields.io/badge/Tests-66%20Passing-brightgreen?style=for-the-badge&logo=pytest&logoColor=white" />
  <img src="https://img.shields.io/badge/Group-6-purple?style=for-the-badge" />
</p>

</div>

---

<div align="center">

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│   JATS — Job Application Tracking System  (Group 6)          │
│   6 modules  ·  66 tests  ·  14-option menu  ·  6 charts     │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

</div>

## ⚡ Quick Start

```bash
pip install -r requirements.txt
python main.py            # Loads applications.csv (14-option interactive CLI)
python -m pytest -q       # Run test suite (66 tests)
```

---

## 🏛️ Module Architecture & Team Breakdown

```mermaid
graph TD
    subgraph Core [Main Execution]
        main["<b>main.py</b><br><i>Member 1</i><br>CLI Menu, Validation, Boolean Filters,<br>Deadline Scheduler & Tracker State"]
    end

    subgraph Engine [DSA & Core Engine]
        dsa["<b>dsa_models.py</b><br><i>Member 2</i><br>JobApplication, Hash Table Store,<br>Undo/Redo Stacks, Min-Heap Interview Planner,<br>Merge Sort & Inverted Search Index"]
    end

    subgraph Data [Data Pipeline]
        gen["<b>generate_dataset.py</b><br><i>Member 3</i><br>Raw Data Synthesizer"]
        clean["<b>data_cleaning.py</b><br><i>Member 3</i><br>Cleaning Pipeline & Validation<br><i>(TF-IDF, IQR Outliers, Imputation)</i>"]
    end

    subgraph Viz [Analytics & Viz]
        viz["<b>visualizer.py</b><br><i>Member 4</i><br>Metrics, Funnel Analysis,<br>Follow-up Lists & 6 Charts (fig/)"]
    end

    subgraph Models [Quantitative Models]
        num["<b>numerical_models.py</b><br><i>Member 5</i><br>Least Squares (Line/Curve Fit),<br>Skill Matching, Job Scoring, Weights & PCA"]
    end

    main -->|State / Store| dsa
    main -->|Validation / Filters| clean
    main -->|Metrics / Plots| viz
    main -->|Scoring / Trend| num
    gen --> clean
    clean -->|"outputs"| app_csv["applications.csv"]
    app_csv --> main

    style main fill:#1f6feb,stroke:#58a6ff,stroke-width:2px,color:#fff
    style dsa fill:#238636,stroke:#7ee787,stroke-width:2px,color:#fff
    style clean fill:#8957e5,stroke:#d2a8ff,stroke-width:2px,color:#fff
    style gen fill:#8957e5,stroke:#d2a8ff,stroke-width:1px,color:#fff
    style viz fill:#da3633,stroke:#ff7b72,stroke-width:2px,color:#fff
    style num fill:#9e6a03,stroke:#e3b341,stroke-width:2px,color:#fff
    style app_csv fill:#161b22,stroke:#8b949e,stroke-width:2px,stroke-dasharray: 5 5,color:#f0f6fc
```

### Module Breakdown

| Module | Contributor | Core Responsibilities & Algorithms |
| :--- | :--- | :--- |
| **`main.py`** | Member 1 | CLI menu controller, strict input validation, Boolean filter engine, deadline priority scheduler, and `Tracker` state manager (persistence & file I/O). |
| **`dsa_models.py`** | Member 2 | `JobApplication` dataclass/object structure, $O(1)$ hash-table store, stack-based undo/redo history, min-heap interview planner (`heapq`), $O(n \log n)$ merge sort, and inverted search index. |
| **`generate_dataset.py`** | Member 3 | Synthetic data generation script creating `raw_applications.csv`. |
| **`data_cleaning.py`** | Member 3 | Data cleaning pipeline (`python data_cleaning.py` $\rightarrow$ `applications.csv`); handles near-duplicate detection, IQR outlier clipping, TF-IDF feature extraction, and schema validation. |
| **`visualizer.py`** | Member 4 | Funnel metrics calculation, automated follow-up lists, and generation of 6 professional analytics charts saved to `fig/`. |
| **`numerical_models.py`** | Member 5 | Least-squares regression (linear & curve fitting), cosine similarity skill matcher, composite job scoring, customizable weight presets, and Principal Component Analysis (PCA). |

> **💡 Note:** Each module can also be executed standalone (e.g., `python visualizer.py`) to run its internal test routines and print isolated results.

---

## 💾 File Persistence & I/O

The system manages local state across sessions through dedicated comma-separated value stores:

```
📁 JATS Storage Ecosystem
├── 📄 applications.csv     # Master dataset (overwritten by Save / Menu 13; auto-creates applications.csv.bak on first save)
├── 📄 deadlines.csv        # Active deadlines populated via Add Job workflow
└── 📄 interviews.csv       # Interview schedules managed in the Interview Planner (Menu 9)
```

---

## ⚙️ Interactive CLI & Runtime Notes

- **Execution:** Launch the application with `python main.py` to enter the interactive 14-option terminal interface loaded with `applications.csv`.
- **Standalone Modules:** Run any sub-module independently (e.g., `python visualizer.py`, `python numerical_models.py`) to execute its isolated test block and print computed metrics.
- **Dynamic Metrics:** Features such as *"Upcoming deadlines"* and *"Days waiting"* calculate dynamically against system time (`today's date`), ensuring metrics update in real-time.

---

<div align="center">

```
====================================================================
  JATS Group 6 Project  ·  Built with Python & Advanced Data Structures
====================================================================
```

</div>
