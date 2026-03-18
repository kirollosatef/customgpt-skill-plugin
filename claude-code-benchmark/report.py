"""
report.py — Generate publication-ready charts from benchmark results.

Charts reframed for the article narrative:
1. Time comparison: Claude Code vs RAG (the killer chart)
2. Cost comparison: Claude Code vs RAG
3. Hallucination rate across tiers
4. Worst-case response times (P90 + Max)
5. Response time distribution (box plot)
6. Scorecard summary table
"""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import seaborn as sns
import yaml


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------

def setup_style(brand_color: str = "#6366F1") -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "figure.dpi": 150,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 11,
    })


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_summary(path: str = "results/benchmark_summary.csv") -> pd.DataFrame:
    return pd.read_csv(path)

def load_results(path: str = "results/benchmark_results.csv") -> pd.DataFrame:
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# Chart 1: Time Comparison — Claude Code vs RAG
# ---------------------------------------------------------------------------

def generate_time_comparison_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Bar chart: Claude Code median time vs RAG time per tier."""
    setup_style(brand_color)
    fig, ax = plt.subplots(figsize=(11, 6))

    tiers = summary["tier"]
    x = np.arange(len(tiers))
    width = 0.35

    claude_times = summary["median_time"]
    rag_times = summary["rag_time"]

    bars1 = ax.bar(x - width/2, claude_times, width, label="Claude Code", color="#EF4444", alpha=0.85)
    bars2 = ax.bar(x + width/2, rag_times, width, label="RAG (CustomGPT)", color="#10B981", alpha=0.85)

    ax.set_xlabel("Number of Files in Working Directory", fontsize=13)
    ax.set_ylabel("Response Time per Question (seconds)", fontsize=13)
    ax.set_title("Claude Code vs RAG: Response Time", fontsize=16, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{t:,}" for t in tiers], rotation=45, ha="right")
    ax.legend(fontsize=12)

    # Add value labels on bars
    for bar in bars1:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{height:.0f}s', ha='center', va='bottom', fontsize=9, fontweight='bold')
    for bar in bars2:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{height:.1f}s', ha='center', va='bottom', fontsize=9, fontweight='bold', color='#059669')

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Chart 2: Cost Comparison — Claude Code vs RAG
# ---------------------------------------------------------------------------

def generate_cost_comparison_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Bar chart: Cost per 10 questions — Claude Code vs RAG."""
    setup_style(brand_color)
    fig, ax = plt.subplots(figsize=(11, 6))

    tiers = summary["tier"]
    x = np.arange(len(tiers))
    width = 0.35

    claude_cost = summary["cost_per_10q"]
    rag_cost = summary["rag_cost"]

    bars1 = ax.bar(x - width/2, claude_cost, width, label="Claude Code", color="#EF4444", alpha=0.85)
    bars2 = ax.bar(x + width/2, rag_cost, width, label="RAG (CustomGPT)", color="#10B981", alpha=0.85)

    ax.set_xlabel("Number of Files in Working Directory", fontsize=13)
    ax.set_ylabel("Cost per 10 Questions (USD)", fontsize=13)
    ax.set_title("Claude Code vs RAG: Cost per 10 Questions", fontsize=16, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{t:,}" for t in tiers], rotation=45, ha="right")
    ax.legend(fontsize=12)

    for bar in bars1:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'${height:.2f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
    for bar in bars2:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'${height:.2f}', ha='center', va='bottom', fontsize=9, fontweight='bold', color='#059669')

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Chart 3: Hallucination Rate
# ---------------------------------------------------------------------------

def generate_hallucination_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Bar chart: Hallucination rate on absent facts across tiers."""
    setup_style(brand_color)
    fig, ax = plt.subplots(figsize=(11, 6))

    # Filter to tiers that have hallucination data
    hall_data = summary[summary["hallucination_rate"].notna() & (summary["hallucination_rate"] != "")].copy()
    hall_data["hallucination_rate"] = pd.to_numeric(hall_data["hallucination_rate"]) * 100

    labels = [f"{int(t):,}" for t in hall_data["tier"]]
    rates = hall_data["hallucination_rate"]

    colors = ["#F59E0B" if r < 60 else "#EF4444" for r in rates]
    bars = ax.bar(labels, rates, color=colors, alpha=0.85, edgecolor="white", linewidth=0.5)

    for bar, rate in zip(bars, rates):
        ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 1,
                f'{rate:.0f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_xlabel("Number of Files in Working Directory", fontsize=13)
    ax.set_ylabel("Hallucination Rate (%)", fontsize=13)
    ax.set_title("Claude Code Hallucination Rate on Absent Information", fontsize=16, fontweight="bold")
    ax.set_ylim(0, 115)
    ax.axhline(y=50, color='#9CA3AF', linestyle='--', linewidth=1, alpha=0.7)
    ax.text(len(labels)-0.5, 52, "50% — coin flip", ha='right', fontsize=10, color='#6B7280')
    plt.xticks(rotation=45, ha="right")

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Chart 4: Worst-Case Response Times (P90 + Max)
# ---------------------------------------------------------------------------

def generate_worst_case_time_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Line chart: median, P90, and max response times."""
    setup_style(brand_color)
    fig, ax = plt.subplots(figsize=(11, 6))

    tiers = summary["tier"]

    ax.plot(tiers, summary["median_time"], marker="o", linewidth=2, color=brand_color,
            label="Median", markersize=7)
    ax.plot(tiers, summary["p90_time"], marker="s", linewidth=2, color="#F59E0B",
            label="P90 (worst 10%)", markersize=7)
    ax.plot(tiers, summary["max_time"], marker="^", linewidth=2, color="#EF4444",
            label="Max (worst case)", markersize=7)

    # RAG baseline
    ax.axhline(y=3, color='#10B981', linestyle='--', linewidth=2, alpha=0.8)
    ax.text(tiers.iloc[-1], 6, "RAG: ~3s", ha='right', fontsize=11, color='#059669', fontweight='bold')

    ax.set_xscale("log")
    ax.set_xlabel("Number of Files in Working Directory", fontsize=13)
    ax.set_ylabel("Response Time (seconds)", fontsize=13)
    ax.set_title("Claude Code Response Times: Median vs Worst Case", fontsize=16, fontweight="bold")
    ax.legend(fontsize=12)

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Chart 5: Response Time Distribution (box plot)
# ---------------------------------------------------------------------------

def generate_response_time_dist_chart(results, output_path, dpi=300, brand_color="#6366F1"):
    """Box plot of response time distribution per tier."""
    setup_style(brand_color)

    df = results.copy()
    tiers = sorted(df["tier"].unique())
    data_groups = [df.loc[df["tier"] == t, "time_seconds"].dropna().values for t in tiers]
    labels = [str(t) for t in tiers]

    fig, ax = plt.subplots(figsize=(10, 5))
    bp = ax.boxplot(data_groups, tick_labels=labels, patch_artist=True,
                    medianprops=dict(color="#1F2937", linewidth=2))
    for patch in bp["boxes"]:
        patch.set_facecolor(brand_color)
        patch.set_alpha(0.6)

    ax.axhline(y=3, color='#10B981', linestyle='--', linewidth=2, alpha=0.8)
    ax.text(len(labels), 6, "RAG: ~3s", ha='right', fontsize=10, color='#059669', fontweight='bold')

    ax.set_xlabel("Number of Files")
    ax.set_ylabel("Response Time (s)")
    ax.set_title("Response Time Distribution by Tier", fontweight="bold")
    plt.xticks(rotation=45, ha="right")

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Chart 6: Scorecard
# ---------------------------------------------------------------------------

def generate_scorecard_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Summary table as image."""
    setup_style(brand_color)

    acc_col = summary["accuracy"]
    acc_pct = acc_col * 100 if acc_col.max() <= 1.0 else acc_col

    hall_col = summary["hallucination_rate"]

    table_rows = []
    for _, row in summary.iterrows():
        hall = row.get("hallucination_rate", "")
        hall_str = f"{float(hall)*100:.0f}%" if hall != "" and pd.notna(hall) else "N/A"
        table_rows.append([
            f"{int(row['tier']):,}",
            f"{acc_pct[row.name]:.0f}%",
            hall_str,
            f"{row['median_time']:.0f}s",
            f"{row['p90_time']:.0f}s",
            f"{row['max_time']:.0f}s",
            f"${row['cost_per_10q']:.2f}",
            f"{int(row['total_tokens']):,}",
        ])

    col_labels = ["Files", "Accuracy", "Halluc. Rate", "Median Time",
                   "P90 Time", "Max Time", "Cost/10 Qs", "Total Tokens"]

    n_rows = len(table_rows)
    n_cols = len(col_labels)

    fig_height = max(3.0, 0.5 * n_rows + 1.5)
    fig, ax = plt.subplots(figsize=(14, fig_height))
    ax.axis("off")

    tbl = ax.table(cellText=table_rows, colLabels=col_labels,
                   cellLoc="center", loc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.scale(1, 1.6)

    header_color = "#1F2937"
    for col_idx in range(n_cols):
        cell = tbl[0, col_idx]
        cell.set_facecolor(header_color)
        cell.set_text_props(color="white", fontweight="bold")

    for row_idx in range(1, n_rows + 1):
        bg = "#F3F4F6" if row_idx % 2 == 0 else "white"
        for col_idx in range(n_cols):
            tbl[row_idx, col_idx].set_facecolor(bg)

    ax.set_title("Claude Code Benchmark Scorecard", fontweight="bold", fontsize=14, pad=12)
    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _save(fig, output_path, dpi):
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(path), dpi=dpi, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate benchmark report charts.")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--summary", default=None)
    parser.add_argument("--results", default=None)
    args = parser.parse_args(argv)

    with open(args.config) as fh:
        cfg = yaml.safe_load(fh)

    report_cfg = cfg.get("report", {})
    output_dir = Path(report_cfg.get("output_dir", "results/"))
    dpi = int(report_cfg.get("chart_dpi", 300))
    formats = list(report_cfg.get("chart_formats", ["png", "svg"]))
    brand_color = report_cfg.get("brand_color", "#6366F1")

    charts_dir = output_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    summary_path = args.summary or str(output_dir / "benchmark_summary.csv")
    results_path = args.results or str(output_dir / "benchmark_results.csv")

    summary = load_summary(summary_path)
    results = load_results(results_path)

    setup_style(brand_color)

    chart_generators = [
        ("01_time_comparison", generate_time_comparison_chart, [summary]),
        ("02_cost_comparison", generate_cost_comparison_chart, [summary]),
        ("03_hallucination_rate", generate_hallucination_chart, [summary]),
        ("04_worst_case_times", generate_worst_case_time_chart, [summary]),
        ("05_response_time_dist", generate_response_time_dist_chart, [results]),
        ("06_scorecard", generate_scorecard_chart, [summary]),
    ]

    for name, generator, data_args in chart_generators:
        for fmt in formats:
            output_path = charts_dir / f"{name}.{fmt}"
            print(f"  Generating {output_path} ...")
            generator(*data_args, str(output_path), dpi=dpi, brand_color=brand_color)

    print(f"\nDone. Charts written to {charts_dir}/")


if __name__ == "__main__":
    main()
