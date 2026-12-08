"""analysis.py - Unit 4: Pandas cleaning, NumPy statistics, Matplotlib/Seaborn charts.

Run on its own:  python analysis.py
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from storage import MEMBERS_FILE, TRANSACTIONS_FILE

CHART_DIR = "charts"
INSIGHTS_FILE = "insights.txt"


# ---------------------------------------------------------------------------
# 1. Load + clean
# ---------------------------------------------------------------------------
def load_and_clean():
    df = pd.read_csv(TRANSACTIONS_FILE)
    members = pd.read_json(MEMBERS_FILE)
    report = {"rows_loaded": len(df)}

    # duplicates
    report["duplicates_removed"] = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    # missing member_type -> look it up from members.json
    report["missing_member_type"] = int(df["member_type"].isna().sum())
    lookup = members.set_index("member_id")["member_type"]
    df["member_type"] = df["member_type"].fillna(df["member_id"].map(lookup))

    # dates
    for col in ["issue_date", "due_date", "return_date"]:
        df[col] = pd.to_datetime(df[col])        # blank return_date becomes NaT

    # missing fine on a returned book -> recompute: Rs.2/day (student) or Rs.1/day after 5 days (faculty)
    days_late = (df["return_date"] - df["due_date"]).dt.days.clip(lower=0)
    rule = np.where(df["member_type"] == "Faculty",
                    np.maximum(days_late - 5, 0) * 1, days_late * 2)
    report["missing_fine"] = int(df["fine"].isna().sum())
    df["fine"] = df["fine"].fillna(pd.Series(rule, index=df.index))

    df["days_late"] = days_late
    df["is_late"] = df["days_late"] > 0
    df["issue_month"] = df["issue_date"].dt.to_period("M").astype(str)
    df["return_month"] = df["return_date"].dt.to_period("M").astype(str)
    report["rows_after_cleaning"] = len(df)
    return df, report


# ---------------------------------------------------------------------------
# 2. Filter + group
# ---------------------------------------------------------------------------
def summarise(df):
    returned = df[df["return_date"].notna()]                 # filter: only returned books
    late = returned[returned["is_late"]]                     # filter: only late returns
    return {
        "returned": returned,
        "late": late,
        "genre_counts": df.groupby("genre").size().sort_values(ascending=False),
        "late_by_month": late.groupby("return_month").size(),
        "fines_by_month": returned.groupby("return_month")["fine"].sum(),
        "late_rate_by_type": returned.groupby("member_type")["is_late"].mean() * 100,
        "top_books": df.groupby("book_id").size().sort_values(ascending=False).head(5),
    }


# ---------------------------------------------------------------------------
# 3. NumPy statistics
# ---------------------------------------------------------------------------
def numpy_stats(late):
    d = late["days_late"].to_numpy()
    f = late["fine"].to_numpy(dtype=float)
    return {
        "mean_days_late": float(np.mean(d)),
        "median_days_late": float(np.median(d)),
        "std_days_late": float(np.std(d)),
        "max_days_late": int(np.max(d)),
        "p90_days_late": float(np.percentile(d, 90)),
        "mean_fine": float(np.mean(f)),
        "total_fine": float(np.sum(f)),
    }


# ---------------------------------------------------------------------------
# 4. Charts (3 required, we make 4)
# ---------------------------------------------------------------------------
def make_charts(df, s, show=False):
    os.makedirs(CHART_DIR, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # Chart 1: most-borrowed genres (bar)
    plt.figure(figsize=(8, 4.5))
    sns.barplot(x=s["genre_counts"].values, y=s["genre_counts"].index, color="#3b6ea8")
    plt.title("Most-Borrowed Genres")
    plt.xlabel("Number of times borrowed")
    plt.ylabel("Genre")
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/1_genres.png", dpi=150)
    if show:
        plt.show()
    plt.close()

    # Chart 2: overdue trend (line)
    plt.figure(figsize=(8, 4.5))
    late_m = s["late_by_month"]
    plt.plot(late_m.index, late_m.values, marker="o", color="#c0392b")
    plt.title("Overdue Returns per Month")
    plt.xlabel("Month of return")
    plt.ylabel("Late returns")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/2_overdue_trend.png", dpi=150)
    if show:
        plt.show()
    plt.close()

    # Chart 3: fine collection by month (bar)
    plt.figure(figsize=(8, 4.5))
    fines_m = s["fines_by_month"]
    plt.bar(fines_m.index, fines_m.values, color="#27866b")
    plt.title("Fine Collected per Month")
    plt.xlabel("Month of return")
    plt.ylabel("Fine (Rs.)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/3_fines_by_month.png", dpi=150)
    if show:
        plt.show()
    plt.close()

    # Chart 4: genre preference of students vs faculty (Seaborn grouped bar)
    plt.figure(figsize=(8, 4.5))
    order = s["genre_counts"].index
    sns.countplot(data=df, y="genre", hue="member_type", order=order)
    plt.title("What Do Students and Faculty Borrow?")
    plt.xlabel("Number of loans")
    plt.ylabel("Genre")
    plt.legend(title="Member type")
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/4_student_vs_faculty.png", dpi=150)
    if show:
        plt.show()
    plt.close()


# ---------------------------------------------------------------------------
# 5. Insights file
# ---------------------------------------------------------------------------
def write_insights(df, s, stats, titles, cleaning):
    busiest_month = s["fines_by_month"].idxmax()
    top_genre, top_genre_n = s["genre_counts"].index[0], int(s["genre_counts"].iloc[0])
    low_genre = s["genre_counts"].index[-1]
    rates = s["late_rate_by_type"]
    lines = [
        "LIBRARY USAGE INSIGHTS",
        "=" * 40,
        f"Records analysed: {cleaning['rows_after_cleaning']} loans "
        f"({cleaning['duplicates_removed']} duplicates removed, "
        f"{cleaning['missing_member_type']} missing member types and "
        f"{cleaning['missing_fine']} missing fines repaired).",
        "",
        f"1. Most-borrowed genre: {top_genre} ({top_genre_n} loans). "
        f"Least-borrowed: {low_genre}.",
        "2. Top 5 most-borrowed books: " + ", ".join(
            f"{titles.get(b, b)} ({n})" for b, n in s["top_books"].items()) + ".",
        f"3. {len(s['late'])} of {len(s['returned'])} returned books were late "
        f"({len(s['late']) / len(s['returned']) * 100:.1f}%).",
        "4. Late-return rate by member type: " + ", ".join(
            f"{k} {v:.1f}%" for k, v in rates.items()) + ".",
        f"5. Late books were kept {stats['mean_days_late']:.1f} days too long on average "
        f"(median {stats['median_days_late']:.0f}, std {stats['std_days_late']:.1f}, "
        f"worst case {stats['max_days_late']} days; 90% were within {stats['p90_days_late']:.0f} days).",
        f"6. Total fines: Rs.{stats['total_fine']:.0f}; average fine per late return "
        f"Rs.{stats['mean_fine']:.1f}. Highest fine month: {busiest_month} "
        f"(Rs.{s['fines_by_month'].max():.0f}).",
        "",
        "Suggestions: stock more copies of the top genre, send reminders 2 days before the "
        "due date, and focus reminders on the member group with the higher late rate.",
    ]
    with open(INSIGHTS_FILE, "w") as f:
        f.write("\n".join(lines))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Run everything
# ---------------------------------------------------------------------------
def run_analysis(titles, show=False):
    df, cleaning = load_and_clean()
    s = summarise(df)
    stats = numpy_stats(s["late"])
    make_charts(df, s, show=show)
    text = write_insights(df, s, stats, titles, cleaning)
    return text


if __name__ == "__main__":
    import json
    from storage import BOOKS_FILE
    with open(BOOKS_FILE) as fh:
        title_map = {b["book_id"]: b["title"] for b in json.load(fh)}
    print(run_analysis(title_map))
