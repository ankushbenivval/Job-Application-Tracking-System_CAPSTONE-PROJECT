"""
JATS - Job Application Tracking System
Module 4: Descriptive Summarization & Data Visualization (visualizer.py)
Author : Prince Bhadra (US2603AIH35)

Reads the cleaned applications.csv produced by Module 3.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

STATUS_ORDER = ["Applied", "Interviewing", "Offered", "Rejected"]
# Fixed colour per status (colour follows the category, never its rank)
STATUS_COLORS = {"Applied": "#2a78d6", "Interviewing": "#eb6834",
                 "Offered": "#1baf7a", "Rejected": "#eda100"}
BAR = "#2a78d6"
INK, MUTED, GRID = "#222222", "#666666", "#dddddd"

plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 11})


def load(path="applications.csv"):
    df = pd.read_csv(path, parse_dates=["Date_Applied"])
    return df


# ======================================================================
# 1. DESCRIPTIVE SUMMARIZATION
# ======================================================================
def summary_metrics(df, today="2026-11-03"):
    today = pd.Timestamp(today)
    total = len(df)
    counts = df["Status"].value_counts().reindex(STATUS_ORDER, fill_value=0)
    responded = total - counts["Applied"]
    reached_interview = counts["Interviewing"] + counts["Offered"]
    real_salary = df[~df["Salary_Imputed"]]           # ignore filled-in salaries
    offered = real_salary[real_salary["Status"] == "Offered"]["Salary"]
    pending = df[df["Status"] == "Applied"]
    waiting_days = (today - pending["Date_Applied"]).dt.days
    return {
        "total": total,
        "counts": counts.to_dict(),
        "response_rate": responded / total,
        "interview_rate": reached_interview / total,
        "offer_rate": counts["Offered"] / total,
        "offers_per_interview": counts["Offered"] / reached_interview,
        "mean_salary": real_salary["Salary"].mean(),
        "median_salary": real_salary["Salary"].median(),
        "salary_std": real_salary["Salary"].std(),
        "mean_offered_salary": offered.mean(),
        "n_offered_salary": len(offered),
        "pending_mean_wait": waiting_days.mean(),
        "pending_median_wait": waiting_days.median(),
        "pending_over_30": int((waiting_days > 30).sum()),
    }


def metrics_for(df, role=None, company=None, today="2026-11-03"):
    """The same summary for any subset (e.g. only Data Analyst roles), so the
    menu's filters and the analytics always use one definition."""
    sub = df
    if role:
        sub = sub[sub["Role"].str.lower() == role.lower()]
    if company:
        sub = sub[sub["Company"].str.lower() == company.lower()]
    return summary_metrics(sub, today) if len(sub) else None


def funnel_counts(df):
    """Stages of the job search. Each stage contains the next one:
    sent >= any reply >= reached interview >= offer."""
    s = df["Status"]
    return {"Applications sent": len(df),
            "Received a reply": int((s != "Applied").sum()),
            "Reached interview": int(s.isin(["Interviewing", "Offered"]).sum()),
            "Received an offer": int((s == "Offered").sum())}


def follow_up_list(df, today="2026-11-03", days=30):
    """Applications still at 'Applied' after more than `days` days, oldest first."""
    today = pd.Timestamp(today)
    p = df[df["Status"] == "Applied"].copy()
    p["Days_Waiting"] = (today - pd.to_datetime(p["Date_Applied"])).dt.days
    p = p[p["Days_Waiting"] > days]
    return p.sort_values(["Days_Waiting", "Application_ID"], ascending=[False, True])[
        ["Application_ID", "Company", "Role", "Date_Applied", "Days_Waiting"]]


def role_summary(df):
    real = df[~df["Salary_Imputed"]]
    g = df.groupby("Role")
    out = pd.DataFrame({
        "Applications": g.size(),
        "Reached_Interview": g["Status"].apply(lambda s: s.isin(["Interviewing", "Offered"]).sum()),
        "Offers": g["Status"].apply(lambda s: (s == "Offered").sum()),
        "Median_Salary": real.groupby("Role")["Salary"].median(),
    })
    out["Interview_Rate"] = out["Reached_Interview"] / out["Applications"]
    return out.sort_values("Applications", ascending=False)


# ======================================================================
# 2. CHARTS
# ======================================================================
def _clean_axes(ax, grid_axis="x"):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.spines["left" if grid_axis == "x" else "bottom"].set_visible(grid_axis != "x")
    ax.tick_params(colors=INK, length=0)
    getattr(ax, f"{grid_axis}axis").grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def pie_status(df, path):
    counts = df["Status"].value_counts().reindex(STATUS_ORDER)
    fig, ax = plt.subplots(figsize=(5.6, 3.9), dpi=200)
    wedges, _ = ax.pie(counts, colors=[STATUS_COLORS[s] for s in STATUS_ORDER],
                       startangle=90, counterclock=False,
                       wedgeprops={"edgecolor": "white", "linewidth": 2})
    for w, (status, n) in zip(wedges, counts.items()):       # direct labels
        ang = (w.theta2 + w.theta1) / 2
        import math
        x, y = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ax.annotate(f"{status}\n{n} ({n / counts.sum():.0%})", xy=(0.98 * x, 0.98 * y),
                    xytext=(1.32 * x, 1.22 * y), ha="center", va="center",
                    fontsize=10.5, color=INK,
                    arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def bar_counts(series, path, xlabel, height=3.6):
    series = series.sort_values()
    fig, ax = plt.subplots(figsize=(6.4, height), dpi=200)
    ax.barh(series.index, series.values, color=BAR, height=0.62)
    for y, v in enumerate(series.values):
        ax.text(v + series.max() * 0.012, y, str(v), va="center", fontsize=9.5, color=INK)
    _clean_axes(ax, "x")
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_xlim(0, series.max() * 1.12)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def funnel_chart(df, path):
    stages = funnel_counts(df)
    names, vals = list(stages), list(stages.values())
    fig, ax = plt.subplots(figsize=(6.4, 2.9), dpi=200)
    y = range(len(names))[::-1]
    ax.barh(list(y), vals, color=BAR, height=0.62)
    for yi, v, prev in zip(y, vals, [None] + vals[:-1]):
        label = f"{v}" if prev is None else f"{v}  ({v / prev:.0%} of previous)"
        ax.text(v + vals[0] * 0.012, yi, label, va="center", fontsize=9.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(names)
    _clean_axes(ax, "x")
    ax.set_xlabel("Number of applications", color=MUTED)
    ax.set_xlim(0, vals[0] * 1.45)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def salary_box_by_role(df, path):
    """Box plot of real (not imputed) salaries for each role, ordered by median."""
    real = df[~df["Salary_Imputed"]]
    order = real.groupby("Role")["Salary"].median().sort_values().index.tolist()
    data = [real.loc[real["Role"] == r, "Salary"].values / 1000 for r in order]
    fig, ax = plt.subplots(figsize=(6.4, 3.4), dpi=200)
    # Matplotlib 3.10+ uses orientation=; older versions use vert=
    major, minor = (int(v) for v in matplotlib.__version__.split(".")[:2])
    horiz = {"orientation": "horizontal"} if (major, minor) >= (3, 10) else {"vert": False}
    bp = ax.boxplot(data, **horiz, patch_artist=True, widths=0.55,
                    medianprops={"color": INK, "lw": 1.6},
                    flierprops={"marker": "o", "ms": 4, "mfc": MUTED, "mec": MUTED})
    for box in bp["boxes"]:
        box.set(facecolor="#cfe0f5", edgecolor=BAR, lw=1.2)
    ax.set_yticks(range(1, len(order) + 1))
    ax.set_yticklabels([f"{r} (n={len(d)})" for r, d in zip(order, data)])
    _clean_axes(ax, "x")
    ax.set_xlabel("Monthly salary (thousand rupees)", color=MUTED)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def weekly_series(df):
    """Applications per week (weeks start on Monday)."""
    s = df.set_index("Date_Applied").resample("W-MON", label="left", closed="left").size()
    return s


def monthly_series(df):
    return df.set_index("Date_Applied").resample("MS").size()


def time_series(df, path, trend=False):
    weekly = weekly_series(df)
    rolling = weekly.rolling(4, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=200)
    ax.plot(weekly.index, weekly.values, color=BAR, lw=2, marker="o", ms=4, label="Applications per week")
    ax.plot(rolling.index, rolling.values, color=MUTED, lw=1.6, ls="--", label="4-week moving average")
    if trend:                                      # Module 5's least-squares line
        import numerical_models as nm
        fit = nm.weekly_trend(df)
        full = fit["weeks"]
        x = np.arange(len(full))
        ax.plot(full.index, fit["m"] * x + fit["c"], color="#eb6834", lw=2,
                label=f"Least-squares trend (full weeks), slope {fit['m']:.2f}/week")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK, length=0)
    ax.set_ylabel("Applications", color=MUTED)
    ax.set_ylim(0, weekly.max() + 2)
    import matplotlib.dates as mdates
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(frameon=False, fontsize=9.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def make_all_charts(df, folder="fig"):
    import os
    os.makedirs(folder, exist_ok=True)
    pie_status(df, f"{folder}/pie_status.png")
    bar_counts(df["Company"].value_counts(), f"{folder}/bar_company.png",
               "Number of applications", height=4.4)
    bar_counts(df["Role"].value_counts(), f"{folder}/bar_role.png",
               "Number of applications", height=2.8)
    time_series(df, f"{folder}/time_series.png", trend=True)
    funnel_chart(df, f"{folder}/funnel.png")
    salary_box_by_role(df, f"{folder}/salary_by_role.png")


if __name__ == "__main__":
    df = load()
    m = summary_metrics(df)
    print(f"Total applications       : {m['total']}")
    for k, v in m["counts"].items():
        print(f"  {k:<13}: {v}")
    print(f"Response rate            : {m['response_rate']:.1%}")
    print(f"Interview conversion rate: {m['interview_rate']:.1%}")
    print(f"Offer rate               : {m['offer_rate']:.1%}")
    print(f"Offers per interview     : {m['offers_per_interview']:.1%}")
    print(f"Mean / median salary     : {m['mean_salary']:,.0f} / {m['median_salary']:,.0f}  (sd {m['salary_std']:,.0f})")
    print(f"Average offered salary   : {m['mean_offered_salary']:,.0f}  (n={m['n_offered_salary']})")
    print(f"Pending apps, mean wait  : {m['pending_mean_wait']:.1f} days (median {m['pending_median_wait']:.0f}); "
          f"{m['pending_over_30']} waiting > 30 days")
    print()
    print(role_summary(df).to_string())
    print("\nMonthly:\n" + monthly_series(df).to_string())
    print("\nWeekly:\n" + weekly_series(df).to_string())
    print("\nFunnel:", funnel_counts(df))
    fu = follow_up_list(df)
    print(f"\nFollow up ({len(fu)} applications waiting > 30 days); oldest 5:")
    print(fu.head(5).to_string(index=False))
    da = metrics_for(df, role="Data Analyst")
    print(f"\nData Analyst only: {da['total']} apps, interview rate {da['interview_rate']:.1%}, "
          f"offer rate {da['offer_rate']:.1%}")
    make_all_charts(df)
