"""
analysis.py
-----------
Core analysis functions for Parts 1-4.
Used by the dashboard (app.py) and can be run standalone.
"""

import sqlite3
import pandas as pd
from scipy import stats

DB_PATH = "cell_counts.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


# ── Part 2: Frequency table ────────────────────────────────────────────────
def get_frequency_table():
    """
    Returns a DataFrame with columns:
    sample, total_count, population, count, percentage
    """
    conn = get_connection()
    query = """
        SELECT
            cc.sample,
            cc.population,
            cc.count,
            SUM(cc.count) OVER (PARTITION BY cc.sample) AS total_count
        FROM cell_counts cc
        JOIN samples s ON s.sample = cc.sample
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    df["percentage"] = (df["count"] / df["total_count"] * 100).round(2)
    df = df[["sample", "total_count", "population", "count", "percentage"]]
    return df.sort_values(["sample", "population"]).reset_index(drop=True)


# ── Part 3: Statistical analysis ──────────────────────────────────────────
def get_statistical_analysis():
    """
    Compares relative frequencies of melanoma PBMC miraclib patients:
    responders vs non-responders.
    Returns:
      - freq_df: full frequency DataFrame for boxplots
      - stats_df: Mann-Whitney U test results per population
    """
    conn = get_connection()
    query = """
        SELECT
            cc.sample,
            cc.population,
            cc.count,
            SUM(cc.count) OVER (PARTITION BY cc.sample) AS total_count,
            sub.response
        FROM cell_counts cc
        JOIN samples s   ON s.sample  = cc.sample
        JOIN subjects sub ON sub.subject = s.subject
        WHERE sub.condition  = 'melanoma'
          AND sub.treatment  = 'miraclib'
          AND s.sample_type  = 'PBMC'
          AND sub.response  IN ('yes', 'no')
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    df["percentage"] = (df["count"] / df["total_count"] * 100).round(4)

    # Mann-Whitney U test per population (non-parametric, no normality assumption)
    populations = df["population"].unique()
    results = []
    for pop in sorted(populations):
        pop_df = df[df["population"] == pop]
        resp    = pop_df[pop_df["response"] == "yes"]["percentage"]
        nonresp = pop_df[pop_df["response"] == "no"]["percentage"]

        stat, p_value = stats.mannwhitneyu(resp, nonresp, alternative="two-sided")
        results.append({
            "population":       pop,
            "responder_median": round(resp.median(), 2),
            "nonresponder_median": round(nonresp.median(), 2),
            "n_responders":     len(resp),
            "n_nonresponders":  len(nonresp),
            "statistic":        round(stat, 2),
            "p_value":          round(p_value, 6),
            "significant":      "Yes" if p_value < 0.05 else "No",
        })

    stats_df = pd.DataFrame(results).sort_values("p_value")
    return df, stats_df


# ── Part 4: Subset analysis ───────────────────────────────────────────────
def get_subset_analysis():
    """
    Melanoma PBMC baseline (time=0) miraclib samples.
    Returns:
      - samples_df:  all matching samples with subject metadata
      - by_project:  sample count per project
      - by_response: subject count responders/non-responders
      - by_sex:      subject count males/females
    """
    conn = get_connection()

    # All matching samples
    query = """
        SELECT
            s.sample,
            s.subject,
            ps.project,
            sub.condition,
            sub.sex,
            sub.treatment,
            sub.response,
            s.sample_type,
            s.time_from_treatment_start
        FROM samples s
        JOIN subjects sub     ON sub.subject = s.subject
        JOIN project_subjects ps ON ps.subject = s.subject
        WHERE sub.condition               = 'melanoma'
          AND s.sample_type               = 'PBMC'
          AND s.time_from_treatment_start = 0
          AND sub.treatment               = 'miraclib'
    """
    samples_df = pd.read_sql_query(query, conn)
    conn.close()

    #  samples per project
    by_project = (samples_df.groupby("project")["sample"]
                  .count().reset_index()
                  .rename(columns={"sample": "sample_count"}))

    # unique subjects by response
    by_response = (samples_df.drop_duplicates("subject")
                   .groupby("response")["subject"]
                   .count().reset_index()
                   .rename(columns={"subject": "subject_count", "response": "Response"}))
    by_response["Response"] = by_response["Response"].map(
        {"yes": "Responder", "no": "Non-Responder"})

    # unique subjects by sex
    by_sex = (samples_df.drop_duplicates("subject")
              .groupby("sex")["subject"]
              .count().reset_index()
              .rename(columns={"subject": "subject_count", "sex": "Sex"}))
    by_sex["Sex"] = by_sex["Sex"].map({"M": "Male", "F": "Female"})

    return samples_df, by_project, by_response, by_sex
