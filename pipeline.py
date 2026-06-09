"""
pipeline.py
-----------
Runs the full analysis pipeline (Parts 1-4) sequentially.
Saves all output tables as CSV and all plots as HTML + PNG (via matplotlib).

Run with: python pipeline.py
"""

import os
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from analysis import (
    get_frequency_table,
    get_statistical_analysis,
    get_subset_analysis,
)

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

POPULATIONS = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]
POP_LABELS = {
    "b_cell":     "B Cell",
    "cd8_t_cell": "CD8 T Cell",
    "cd4_t_cell": "CD4 T Cell",
    "nk_cell":    "NK Cell",
    "monocyte":   "Monocyte",
}
RESPONDER_COLOR    = "#2196F3"
NONRESPONDER_COLOR = "#F44336"
SET2 = ["#66C2A5","#FC8D62","#8DA0CB","#E78AC3","#A6D854"]


def save_html(fig, fname):
    fig.write_html(os.path.join(OUTPUT_DIR, fname + ".html"))


# ── Part 2 ────────────────────────────────────────────────────────────────
def run_part2():
    print("\n── Part 2: Cell Frequency Table ──────────────────────────")
    freq_df = get_frequency_table()
    freq_df.to_csv(os.path.join(OUTPUT_DIR, "part2_frequency_table.csv"), index=False)
    print(f"  Saved CSV ({len(freq_df)} rows)")
    print(freq_df.head(10).to_string(index=False))

    avg_pct = freq_df.groupby("population")["percentage"].mean().reset_index()
    avg_pct["label"] = avg_pct["population"].map(POP_LABELS)

    # Pie — matplotlib
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        avg_pct["percentage"], labels=avg_pct["label"],
        autopct="%1.1f%%", colors=SET2, startangle=140,
        wedgeprops=dict(width=0.55),
    )
    ax.set_title("Average Cell Population Distribution\n(All Samples)", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "part2_population_distribution.png"), dpi=150)
    plt.close()

    # Interactive pie — plotly HTML
    pie = go.Figure(go.Pie(
        labels=avg_pct["label"], values=avg_pct["percentage"].round(2),
        hole=0.4, marker_colors=SET2,
    ))
    pie.update_layout(title="Average Cell Population Distribution (All Samples)")
    save_html(pie, "part2_population_distribution")

    # Box plot — matplotlib
    fig, ax = plt.subplots(figsize=(10, 5))
    data = [freq_df[freq_df["population"] == p]["percentage"].values for p in POPULATIONS]
    bp = ax.boxplot(data, patch_artist=True, labels=[POP_LABELS[p] for p in POPULATIONS])
    for patch, color in zip(bp["boxes"], SET2):
        patch.set_facecolor(color)
    ax.set_ylabel("Relative Frequency (%)")
    ax.set_title("Cell Frequency Distribution Across All Samples")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "part2_frequency_boxplot.png"), dpi=150)
    plt.close()

    # Interactive box — plotly HTML
    box = go.Figure()
    for i, pop in enumerate(POPULATIONS):
        box.add_trace(go.Box(
            y=freq_df[freq_df["population"] == pop]["percentage"],
            name=POP_LABELS[pop], marker_color=SET2[i], boxmean=True,
        ))
    box.update_layout(title="Cell Frequency Distribution", yaxis_title="Relative Frequency (%)")
    save_html(box, "part2_frequency_boxplot")
    print("  Charts saved (PNG + HTML).")
    return freq_df


# ── Part 3 ────────────────────────────────────────────────────────────────
def run_part3():
    print("\n── Part 3: Statistical Analysis ──────────────────────────")
    stat_freq_df, stats_df = get_statistical_analysis()
    stat_freq_df.to_csv(os.path.join(OUTPUT_DIR, "part3_responder_frequencies.csv"), index=False)
    stats_df.to_csv(os.path.join(OUTPUT_DIR, "part3_statistics.csv"), index=False)
    print(stats_df.to_string(index=False))

    # One boxplot per population — matplotlib (PNG)
    fig, axes = plt.subplots(1, 5, figsize=(20, 6), sharey=False)
    for ax, pop in zip(axes, sorted(POPULATIONS)):
        pop_data = stat_freq_df[stat_freq_df["population"] == pop]
        resp    = pop_data[pop_data["response"] == "yes"]["percentage"].values
        nonresp = pop_data[pop_data["response"] == "no"]["percentage"].values
        bp = ax.boxplot([resp, nonresp], patch_artist=True,
                        labels=["Responder", "Non-Resp."])
        bp["boxes"][0].set_facecolor(RESPONDER_COLOR)
        bp["boxes"][1].set_facecolor(NONRESPONDER_COLOR)
        row = stats_df[stats_df["population"] == pop].iloc[0]
        sig = "✓ p<0.05" if row["p_value"] < 0.05 else f"p={row['p_value']:.3f}"
        ax.set_title(f"{POP_LABELS[pop]}\n{sig}", fontsize=10, fontweight="bold")
        ax.set_ylabel("Frequency (%)")
        ax.grid(axis="y", alpha=0.3)
    plt.suptitle("Responders vs Non-Responders — Melanoma PBMC Miraclib",
                 fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "part3_boxplots.png"), dpi=150, bbox_inches="tight")
    plt.close()

    # Interactive boxplots — plotly HTML (one per population)
    for pop in sorted(POPULATIONS):
        pop_data = stat_freq_df[stat_freq_df["population"] == pop]
        fig = go.Figure()
        for resp_val, label, color in [
            ("yes", "Responder", RESPONDER_COLOR),
            ("no",  "Non-Responder", NONRESPONDER_COLOR),
        ]:
            vals = pop_data[pop_data["response"] == resp_val]["percentage"]
            fig.add_trace(go.Box(y=vals, name=label, marker_color=color, boxmean=True))
        row = stats_df[stats_df["population"] == pop].iloc[0]
        fig.update_layout(
            title=f"{POP_LABELS[pop]} — p={row['p_value']} "
                  f"({'Significant ' if row['p_value'] < 0.05 else 'Not Significant '})",
            yaxis_title="Relative Frequency (%)",
        )
        save_html(fig, f"part3_boxplot_{pop}")

    # p-value bar chart — matplotlib
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [RESPONDER_COLOR if p < 0.05 else "#BDBDBD" for p in stats_df["p_value"]]
    bars = ax.bar([POP_LABELS[p] for p in stats_df["population"]],
                  stats_df["p_value"], color=colors, edgecolor="white")
    ax.axhline(0.05, color="red", linestyle="--", label="p=0.05 threshold")
    for bar, pval in zip(bars, stats_df["p_value"]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.002,
                f"{pval:.4f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("p-value")
    ax.set_title("Mann-Whitney U Test p-values by Cell Population")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "part3_pvalue_chart.png"), dpi=150)
    plt.close()

    # p-value bar chart — plotly HTML
    sig_fig = go.Figure(go.Bar(
        x=[POP_LABELS[p] for p in stats_df["population"]],
        y=stats_df["p_value"], marker_color=colors,
        text=[f"p={p}" for p in stats_df["p_value"]], textposition="outside",
    ))
    sig_fig.add_hline(y=0.05, line_dash="dash", line_color="red",
                      annotation_text="p=0.05 threshold")
    sig_fig.update_layout(title="Mann-Whitney U Test p-values", yaxis_title="p-value")
    save_html(sig_fig, "part3_pvalue_chart")
    print("  All charts saved.")
    return stats_df


# ── Part 4 ────────────────────────────────────────────────────────────────
def run_part4():
    print("\n── Part 4: Subset Analysis ────────────────────────────────")
    subset_df, by_project, by_response, by_sex = get_subset_analysis()

    subset_df.to_csv(os.path.join(OUTPUT_DIR,   "part4_baseline_samples.csv"),  index=False)
    by_project.to_csv(os.path.join(OUTPUT_DIR,  "part4_by_project.csv"),        index=False)
    by_response.to_csv(os.path.join(OUTPUT_DIR, "part4_by_response.csv"),       index=False)
    by_sex.to_csv(os.path.join(OUTPUT_DIR,      "part4_by_sex.csv"),            index=False)

    print(f"  Total baseline samples: {len(subset_df)}")
    print(f"  Unique subjects: {subset_df['subject'].nunique()}")
    print("\n  By project:\n",  by_project.to_string(index=False))
    print("\n  By response:\n", by_response.to_string(index=False))
    print("\n  By sex:\n",      by_sex.to_string(index=False))

    # Combined summary figure — matplotlib
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    # Bar — project
    axes[0].bar(by_project["project"], by_project["sample_count"],
                color="#00BCD4", edgecolor="white")
    for i, v in enumerate(by_project["sample_count"]):
        axes[0].text(i, v + 2, str(v), ha="center", fontsize=11, fontweight="bold")
    axes[0].set_title("Samples per Project", fontweight="bold")
    axes[0].set_ylabel("Sample Count")
    axes[0].grid(axis="y", alpha=0.3)

    # Pie — response
    axes[1].pie(by_response["subject_count"], labels=by_response["Response"],
                autopct="%1.1f%%", colors=[RESPONDER_COLOR, NONRESPONDER_COLOR],
                startangle=90, wedgeprops=dict(width=0.55))
    axes[1].set_title("Subjects by Response", fontweight="bold")

    # Pie — sex
    axes[2].pie(by_sex["subject_count"], labels=by_sex["Sex"],
                autopct="%1.1f%%", colors=["#5C6BC0", "#EC407A"],
                startangle=90, wedgeprops=dict(width=0.55))
    axes[2].set_title("Subjects by Sex", fontweight="bold")

    plt.suptitle("Part 4 — Melanoma PBMC Baseline Miraclib Patients",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "part4_subset_summary.png"), dpi=150)
    plt.close()

    # Interactive HTML versions
    proj_fig = go.Figure(go.Bar(
        x=by_project["project"], y=by_project["sample_count"],
        marker_color="#00BCD4", text=by_project["sample_count"], textposition="outside",
    ))
    proj_fig.update_layout(title="Samples per Project", yaxis_title="Count")
    save_html(proj_fig, "part4_by_project")

    resp_fig = go.Figure(go.Pie(
        labels=by_response["Response"], values=by_response["subject_count"],
        marker_colors=[RESPONDER_COLOR, NONRESPONDER_COLOR], hole=0.4,
    ))
    resp_fig.update_layout(title="Subjects: Responders vs Non-Responders")
    save_html(resp_fig, "part4_by_response")

    sex_fig = go.Figure(go.Pie(
        labels=by_sex["Sex"], values=by_sex["subject_count"],
        marker_colors=["#5C6BC0", "#EC407A"], hole=0.4,
    ))
    sex_fig.update_layout(title="Subjects: Male vs Female")
    save_html(sex_fig, "part4_by_sex")
    print("  Charts saved.")


if __name__ == "__main__":
    print("=" * 55)
    print("  Loblaw Bio Clinical Trial — Full Pipeline")
    print("=" * 55)
    run_part2()
    run_part3()
    run_part4()
    print(f"\n All outputs saved to ./{OUTPUT_DIR}/")
