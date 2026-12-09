<div align="center">

<img src="assets/jats-hero-3d.svg" width="100%" alt="JATS - Job Application Tracking System (Group 6)"/>

# JATS - Job Application Tracking System (Group 6)

`================================================`

</div>

<br>

## ⚡ Install · Run · Test

<table width="100%" bgcolor="#05070f" cellpadding="10" cellspacing="6">
<tr>
<td width="34%" bgcolor="#0d1b31" align="center" valign="top">

**`Install:`**

`pip install -r requirements.txt`

</td>
<td width="33%" bgcolor="#0d1b31" align="center" valign="top">

**`Run:`**

`python main.py`

*(loads applications.csv, 14-option menu)*

</td>
<td width="33%" bgcolor="#0d1b31" align="center" valign="top">

**`Test:`**

`python -m pytest -q`

*(66 tests)*

</td>
</tr>
</table>

<br>

<details>
<summary><b>📟 Same thing, plain terminal view</b></summary>

```
Install:   pip install -r requirements.txt
Run:       python main.py            (loads applications.csv, 14-option menu)
Test:      python -m pytest -q       (66 tests)
```

</details>

---

## 🧊 Files

<div align="center">
<img src="assets/jats-files-3d.svg" width="100%" alt="Files - isometric view"/>
</div>

<table width="100%" bgcolor="#05070f" cellpadding="10" cellspacing="6">
<tr>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `main.py`  ·  <sub>**Member 1**</sub>

menu, validation, Boolean filters, deadline scheduler,

Tracker (loads and saves all data files)

</td>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `dsa_models.py`  ·  <sub>**Member 2**</sub>

JobApplication, hash-table store, undo/redo stacks,

interview planner (min-heap), merge sort, search index

</td>
</tr>
<tr>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `generate_dataset.py`  ·  <sub>**Member 3**</sub>

creates raw_applications.csv

</td>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `data_cleaning.py`  ·  <sub>**Member 3**</sub>

`python data_cleaning.py` -> applications.csv (already done);

also near-duplicate, outlier, TF-IDF and validation checks

</td>
</tr>
<tr>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `visualizer.py`  ·  <sub>**Member 4**</sub>

metrics, funnel, follow-up list and 6 charts (fig/ folder)

</td>
<td width="50%" bgcolor="#0d1b31" valign="top">

#### `numerical_models.py`  ·  <sub>**Member 5**</sub>

least squares (line and curve), skill match, job score,

weight presets, PCA

</td>
</tr>
</table>

> Each module can also be run on its own (`python visualizer.py` etc.) to print its results.

<details>
<summary><b>📄 Original flat list of Files</b></summary>

```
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
```

</details>

---

## 💾 Files written by the program

<div align="center">
<img src="assets/jats-data-3d.svg" width="100%" alt="Files written by the program"/>
</div>

<table width="100%" bgcolor="#05070f" cellpadding="10" cellspacing="6">
<tr>
<td width="30%" bgcolor="#0d1b31" align="center">

`applications.csv`

</td>
<td width="70%" bgcolor="#0d1b31">

overwritten by Save (menu 13); the first save keeps `applications.csv.bak`

</td>
</tr>
<tr>
<td width="30%" bgcolor="#0d1b31" align="center">

`deadlines.csv`

</td>
<td width="70%" bgcolor="#0d1b31">

deadlines entered with Add job

</td>
</tr>
<tr>
<td width="30%" bgcolor="#0d1b31" align="center">

`interviews.csv`

</td>
<td width="70%" bgcolor="#0d1b31">

interviews in the planner (menu 9)

</td>
</tr>
</table>

---

## ⚠️ Note

<table width="100%" bgcolor="#05070f" cellpadding="14" cellspacing="6">
<tr>
<td bgcolor="#1a1206" align="center">

🕑 **"Upcoming deadlines"** and **"days waiting"** use today's date, so results change over time.

</td>
</tr>
</table>

<details>
<summary><b>📄 Full README as plain text (unchanged)</b></summary>

```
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
```

</details>

<div align="center">
<img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=70&section=footer"/>
</div>
