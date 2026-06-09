"""
app.py
------
Interactive Dash dashboard for Bob Loblaw's clinical trial analysis.
Run with: python app.py
Then open: http://127.0.0.1:8050
"""

import dash
from dash import dcc, html, dash_table, Input, Output
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from analysis import (
    get_frequency_table,
    get_statistical_analysis,
    get_subset_analysis,
)

# ── Colour palette ────────────────────────────────────────────────────────
RESPONDER_COLOR    = "#2196F3"   # blue
NONRESPONDER_COLOR = "#F44336"   # red
BG_COLOR           = "#F8FAFC"
CARD_COLOR         = "#FFFFFF"
HEADER_COLOR       = "#1E3A5F"
ACCENT             = "#00BCD4"

POPULATIONS = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]
POP_LABELS  = {
    "b_cell":     "B Cell",
    "cd8_t_cell": "CD8 T Cell",
    "cd4_t_cell": "CD4 T Cell",
    "nk_cell":    "NK Cell",
    "monocyte":   "Monocyte",
}

# ── Pre-load data ─────────────────────────────────────────────────────────
freq_df                              = get_frequency_table()
stat_freq_df, stats_df               = get_statistical_analysis()
subset_df, by_project, by_response, by_sex = get_subset_analysis()

# ── App setup ─────────────────────────────────────────────────────────────
app = dash.Dash(__name__, title="Loblaw Bio - Clinical Trial Dashboard")
app.config.suppress_callback_exceptions = True

# ── Helper: card wrapper ──────────────────────────────────────────────────
def card(children, style=None):
    base = {
        "background": CARD_COLOR,
        "borderRadius": "12px",
        "padding": "24px",
        "marginBottom": "24px",
        "boxShadow": "0 2px 8px rgba(0,0,0,0.08)",
    }
    if style:
        base.update(style)
    return html.Div(children, style=base)


def section_title(text):
    return html.H2(text, style={
        "color": HEADER_COLOR, "fontWeight": "700",
        "fontSize": "20px", "marginBottom": "16px", "marginTop": "0",
    })


# ── Layout ────────────────────────────────────────────────────────────────
app.layout = html.Div(style={"background": BG_COLOR, "minHeight": "100vh",
                              "fontFamily": "'Segoe UI', Arial, sans-serif"}, children=[

    # Header
    html.Div(style={
        "background": HEADER_COLOR, "padding": "24px 40px",
        "display": "flex", "alignItems": "center", "gap": "16px",
    }, children=[
        html.Div("🔬", style={"fontSize": "36px"}),
        html.Div([
            html.H1("Loblaw Bio - Clinical Trial Dashboard",
                    style={"color": "white", "margin": "0", "fontSize": "26px", "fontWeight": "700"}),
            html.P("Miraclib Immune Cell Population Analysis",
                   style={"color": ACCENT, "margin": "4px 0 0", "fontSize": "14px"}),
        ]),
    ]),

    # Tabs
    html.Div(style={"padding": "32px 40px"}, children=[
        dcc.Tabs(id="tabs", value="tab-overview", style={"marginBottom": "24px"},
                 children=[
                     dcc.Tab(label="📊 Part 2 — Cell Frequency Overview", value="tab-overview"),
                     dcc.Tab(label="📈 Part 3 — Statistical Analysis",    value="tab-stats"),
                     dcc.Tab(label="🔍 Part 4 — Subset Analysis",         value="tab-subset"),
                 ]),
        html.Div(id="tab-content"),
    ]),
])


# ── Tab content callback ──────────────────────────────────────────────────
@app.callback(Output("tab-content", "children"), Input("tabs", "value"))
def render_tab(tab):

    # ── PART 2 ──────────────────────────────────────────────────────────
    if tab == "tab-overview":
        # Summary stats
        avg_pct = (freq_df.groupby("population")["percentage"]
                   .mean().reset_index()
                   .rename(columns={"percentage": "avg_pct"}))
        avg_pct["avg_pct"] = avg_pct["avg_pct"].round(2)
        avg_pct["population_label"] = avg_pct["population"].map(POP_LABELS)

        pie = go.Figure(go.Pie(
            labels=avg_pct["population_label"],
            values=avg_pct["avg_pct"],
            hole=0.45,
            marker_colors=px.colors.qualitative.Set2,
        ))
        pie.update_layout(
            title="Average Cell Population Distribution (All Samples)",
            paper_bgcolor=CARD_COLOR, plot_bgcolor=CARD_COLOR,
            margin=dict(t=50, b=20, l=20, r=20),
        )

        # Bar chart per population
        bar = go.Figure()
        for pop in POPULATIONS:
            pdata = freq_df[freq_df["population"] == pop]["percentage"]
            bar.add_trace(go.Box(
                y=pdata, name=POP_LABELS[pop],
                marker_color=px.colors.qualitative.Set2[POPULATIONS.index(pop)],
                boxmean=True,
            ))
        bar.update_layout(
            title="Distribution of Cell Frequencies Across All Samples",
            yaxis_title="Relative Frequency (%)",
            paper_bgcolor=CARD_COLOR, plot_bgcolor=BG_COLOR,
            margin=dict(t=50, b=40, l=50, r=20),
        )

        return html.Div([
            card([
                section_title("Cell Population Frequency Overview"),
                html.P("Relative frequency (%) of each immune cell population per sample. "
                       "Total count = sum of all 5 populations per sample.",
                       style={"color": "#666", "marginBottom": "16px"}),
                html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "24px"}, children=[
                    dcc.Graph(figure=pie, style={"height": "380px"}),
                    dcc.Graph(figure=bar, style={"height": "380px"}),
                ]),
            ]),
            card([
                section_title("Frequency Summary Table"),
                html.P([
                    html.B("Filters: "),
                    "Filter by population or sample using the table's built-in filter row below."
                ], style={"color": "#666", "marginBottom": "12px"}),
                dash_table.DataTable(
                    data=freq_df.head(500).to_dict("records"),
                    columns=[{"name": c, "id": c} for c in freq_df.columns],
                    page_size=15,
                    filter_action="native",
                    sort_action="native",
                    style_header={"backgroundColor": HEADER_COLOR, "color": "white",
                                  "fontWeight": "bold", "fontSize": "13px"},
                    style_cell={"fontSize": "13px", "padding": "8px 12px",
                                "border": "1px solid #eee"},
                    style_data_conditional=[
                        {"if": {"row_index": "odd"}, "backgroundColor": "#F8FAFC"}
                    ],
                ),
                html.P("Table shows first 500 rows for performance. All data is used in charts.",
                       style={"color": "#999", "fontSize": "12px", "marginTop": "8px"}),
            ]),
        ])

    # ── PART 3 ──────────────────────────────────────────────────────────
    elif tab == "tab-stats":
        # Boxplots
        boxplots = []
        for pop in sorted(POPULATIONS):
            pop_data = stat_freq_df[stat_freq_df["population"] == pop]
            fig = go.Figure()
            for resp_val, label, color in [
                ("yes", "Responder",     RESPONDER_COLOR),
                ("no",  "Non-Responder", NONRESPONDER_COLOR),
            ]:
                vals = pop_data[pop_data["response"] == resp_val]["percentage"]
                fig.add_trace(go.Box(
                    y=vals, name=label, marker_color=color,
                    boxmean=True, line_width=2,
                ))
            # Significance annotation
            row = stats_df[stats_df["population"] == pop].iloc[0]
            sig_text = f"p = {row['p_value']}" + (" Y" if row["p_value"] < 0.05 else " N")
            fig.update_layout(
                title=f"{POP_LABELS[pop]}<br><sup>{sig_text}</sup>",
                yaxis_title="Relative Frequency (%)",
                paper_bgcolor=CARD_COLOR, plot_bgcolor=BG_COLOR,
                margin=dict(t=70, b=40, l=50, r=20),
                legend=dict(orientation="h", y=-0.2),
                height=320,
            )
            boxplots.append(dcc.Graph(figure=fig))

        # Stats table
        stats_display = stats_df.copy()
        stats_display["population"] = stats_display["population"].map(POP_LABELS)

        # Significance bar chart
        sig_fig = go.Figure(go.Bar(
            x=[POP_LABELS[p] for p in stats_df["population"]],
            y=stats_df["p_value"],
            marker_color=[RESPONDER_COLOR if p < 0.05 else "#BDBDBD"
                         for p in stats_df["p_value"]],
            text=[f"p={p}" for p in stats_df["p_value"]],
            textposition="outside",
        ))
        sig_fig.add_hline(y=0.05, line_dash="dash", line_color="red",
                          annotation_text="p=0.05 threshold")
        sig_fig.update_layout(
            title="Mann-Whitney U Test p-values by Cell Population",
            yaxis_title="p-value", xaxis_title="Population",
            paper_bgcolor=CARD_COLOR, plot_bgcolor=BG_COLOR,
            margin=dict(t=50, b=60, l=60, r=20),
        )

        significant = stats_df[stats_df["p_value"] < 0.05]["population"].map(POP_LABELS).tolist()
        sig_msg = (f"Significant populations (p < 0.05): {', '.join(significant)}"
                   if significant else "No populations reached significance.")

        return html.Div([
            card([
                section_title("Part 3 — Responders vs Non-Responders (Melanoma · PBMC · Miraclib)"),
                html.Div(style={
                    "background": "#E3F2FD", "borderRadius": "8px",
                    "padding": "12px 16px", "marginBottom": "20px",
                    "fontSize": "14px", "color": HEADER_COLOR,
                }, children=[
                    html.B("Methodology: "),
                    "Mann-Whitney U test (two-sided, non-parametric) used to compare relative frequencies "
                    "between responders and non-responders. Significance threshold: p < 0.05.",
                ]),
                html.Div(sig_msg, style={
                    "background": "#E8F5E9" if significant else "#FFF3E0",
                    "borderRadius": "8px", "padding": "12px 16px",
                    "marginBottom": "20px", "fontWeight": "600", "fontSize": "15px",
                }),
                dcc.Graph(figure=sig_fig),
            ]),
            card([
                section_title("Boxplots: Relative Frequency by Response"),
                html.Div(style={
                    "display": "grid",
                    "gridTemplateColumns": "repeat(3, 1fr)",
                    "gap": "16px",
                }, children=boxplots),
            ]),
            card([
                section_title("Statistical Results Table"),
                dash_table.DataTable(
                    data=stats_display.to_dict("records"),
                    columns=[{"name": c, "id": c} for c in stats_display.columns],
                    sort_action="native",
                    style_header={"backgroundColor": HEADER_COLOR, "color": "white",
                                  "fontWeight": "bold", "fontSize": "13px"},
                    style_cell={"fontSize": "13px", "padding": "8px 12px",
                                "border": "1px solid #eee", "textAlign": "center"},
                    style_data_conditional=[
                        {"if": {"filter_query": '{significant} = " Yes"'},
                         "backgroundColor": "#E8F5E9", "fontWeight": "bold"},
                        {"if": {"row_index": "odd"}, "backgroundColor": "#F8FAFC"},
                    ],
                ),
            ]),
        ])

    # ── PART 4 ──────────────────────────────────────────────────────────
    elif tab == "tab-subset":

        # Metric cards
        n_samples  = len(subset_df)
        n_subjects = subset_df["subject"].nunique()
        n_projects = subset_df["project"].nunique()

        def metric_card(label, value, color):
            return html.Div(style={
                "background": color, "borderRadius": "10px",
                "padding": "20px 24px", "textAlign": "center", "color": "white",
            }, children=[
                html.Div(str(value), style={"fontSize": "36px", "fontWeight": "800"}),
                html.Div(label, style={"fontSize": "13px", "marginTop": "4px", "opacity": "0.9"}),
            ])

        # Charts
        proj_fig = go.Figure(go.Bar(
            x=by_project["project"], y=by_project["sample_count"],
            marker_color=ACCENT, text=by_project["sample_count"],
            textposition="outside",
        ))
        proj_fig.update_layout(
            title="Samples per Project", yaxis_title="Sample Count",
            paper_bgcolor=CARD_COLOR, plot_bgcolor=BG_COLOR,
            margin=dict(t=50, b=40, l=50, r=20), height=300,
        )

        resp_fig = go.Figure(go.Pie(
            labels=by_response["Response"],
            values=by_response["subject_count"],
            marker_colors=[RESPONDER_COLOR, NONRESPONDER_COLOR],
            hole=0.4,
        ))
        resp_fig.update_layout(
            title="Subjects: Responders vs Non-Responders",
            paper_bgcolor=CARD_COLOR, margin=dict(t=50, b=20, l=20, r=20), height=300,
        )

        sex_fig = go.Figure(go.Pie(
            labels=by_sex["Sex"],
            values=by_sex["subject_count"],
            marker_colors=["#5C6BC0", "#EC407A"],
            hole=0.4,
        ))
        sex_fig.update_layout(
            title="Subjects: Male vs Female",
            paper_bgcolor=CARD_COLOR, margin=dict(t=50, b=20, l=20, r=20), height=300,
        )

        return html.Div([
            card([
                section_title("Part 4 — Melanoma PBMC Baseline (t=0) · Miraclib Patients"),
                html.P("Filtered to: condition = melanoma, sample_type = PBMC, "
                       "time_from_treatment_start = 0, treatment = miraclib",
                       style={"color": "#666", "marginBottom": "20px",
                              "fontFamily": "monospace", "fontSize": "13px",
                              "background": "#F0F4F8", "padding": "8px 12px",
                              "borderRadius": "6px"}),
                html.Div(style={
                    "display": "grid", "gridTemplateColumns": "repeat(3, 1fr)", "gap": "16px",
                    "marginBottom": "24px",
                }, children=[
                    metric_card("Total Samples",  n_samples,  HEADER_COLOR),
                    metric_card("Unique Subjects", n_subjects, "#2E7D32"),
                    metric_card("Projects",        n_projects, "#6A1B9A"),
                ]),
                html.Div(style={
                    "display": "grid", "gridTemplateColumns": "1fr 1fr 1fr", "gap": "20px",
                }, children=[
                    dcc.Graph(figure=proj_fig),
                    dcc.Graph(figure=resp_fig),
                    dcc.Graph(figure=sex_fig),
                ]),
            ]),
            card([
                section_title("Breakdown Tables"),
                html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr 1fr", "gap": "24px"}, children=[
                    html.Div([
                        html.H4("Samples per Project", style={"color": HEADER_COLOR, "marginTop": 0}),
                        dash_table.DataTable(
                            data=by_project.to_dict("records"),
                            columns=[{"name": c, "id": c} for c in by_project.columns],
                            style_header={"backgroundColor": HEADER_COLOR, "color": "white", "fontWeight": "bold"},
                            style_cell={"fontSize": "13px", "padding": "8px 12px",
                                        "border": "1px solid #eee", "textAlign": "center"},
                        ),
                    ]),
                    html.Div([
                        html.H4("Subjects by Response", style={"color": HEADER_COLOR, "marginTop": 0}),
                        dash_table.DataTable(
                            data=by_response.to_dict("records"),
                            columns=[{"name": c, "id": c} for c in by_response.columns],
                            style_header={"backgroundColor": HEADER_COLOR, "color": "white", "fontWeight": "bold"},
                            style_cell={"fontSize": "13px", "padding": "8px 12px",
                                        "border": "1px solid #eee", "textAlign": "center"},
                        ),
                    ]),
                    html.Div([
                        html.H4("Subjects by Sex", style={"color": HEADER_COLOR, "marginTop": 0}),
                        dash_table.DataTable(
                            data=by_sex.to_dict("records"),
                            columns=[{"name": c, "id": c} for c in by_sex.columns],
                            style_header={"backgroundColor": HEADER_COLOR, "color": "white", "fontWeight": "bold"},
                            style_cell={"fontSize": "13px", "padding": "8px 12px",
                                        "border": "1px solid #eee", "textAlign": "center"},
                        ),
                    ]),
                ]),
            ]),
            card([
                section_title("Filtered Sample Records"),
                dash_table.DataTable(
                    data=subset_df.to_dict("records"),
                    columns=[{"name": c, "id": c} for c in subset_df.columns],
                    page_size=15,
                    filter_action="native",
                    sort_action="native",
                    style_header={"backgroundColor": HEADER_COLOR, "color": "white",
                                  "fontWeight": "bold", "fontSize": "13px"},
                    style_cell={"fontSize": "12px", "padding": "8px 10px",
                                "border": "1px solid #eee"},
                    style_data_conditional=[
                        {"if": {"row_index": "odd"}, "backgroundColor": "#F8FAFC"}
                    ],
                ),
            ]),
        ])


if __name__ == "__main__":
    app.run(debug=True, port=8050)
