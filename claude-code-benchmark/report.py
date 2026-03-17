"""
report.py — Generate publication-ready charts from benchmark results.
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
    """Apply seaborn whitegrid theme."""
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.size": 11,
        }
    )


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_summary(path: str = "results/benchmark_summary.csv") -> pd.DataFrame:
    """Load benchmark_summary.csv."""
    df = pd.read_csv(path)
    return df


def load_results(path: str = "results/benchmark_results.csv") -> pd.DataFrame:
    """Load benchmark_results.csv."""
    df = pd.read_csv(path)
    return df


# ---------------------------------------------------------------------------
# Chart generators
# ---------------------------------------------------------------------------

def generate_breaking_point_chart(
    summary: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Dual y-axis line chart: accuracy (left) and response time (right) vs email count."""
    setup_style(brand_color)

    fig, ax1 = plt.subplots(figsize=(9, 5))

    x = summary["tier"].astype(float)

    # Left axis — accuracy
    color_acc = brand_color
    ax1.set_xlabel("Number of Emails (log scale)")
    ax1.set_ylabel("Accuracy (%)", color=color_acc)
    acc_pct = summary["accuracy"] * 100 if summary["accuracy"].max() <= 1.0 else summary["accuracy"]
    ax1.plot(x, acc_pct, color=color_acc, marker="o", linewidth=2, label="Accuracy")
    ax1.tick_params(axis="y", labelcolor=color_acc)
    ax1.set_xscale("log")
    ax1.set_ylim(0, 105)
    ax1.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.0f%%"))

    # Right axis — response time
    ax2 = ax1.twinx()
    color_time = "#EF4444"  # red
    ax2.set_ylabel("Median Response Time (s)", color=color_time)
    ax2.plot(x, summary["median_time_seconds"], color=color_time, marker="s",
             linewidth=2, linestyle="--", label="Median Time")
    ax2.tick_params(axis="y", labelcolor=color_time)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    ax1.set_title("Breaking Point: Accuracy vs Response Time by Scale", fontweight="bold")
    fig.tight_layout()
    _save(fig, output_path, dpi)


def generate_accuracy_by_type_chart(
    summary: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Two-line chart: hard needle accuracy vs easy pattern accuracy."""
    setup_style(brand_color)

    fig, ax = plt.subplots(figsize=(9, 5))
    x = summary["tier"].astype(float)

    hard = summary["hard_needle_accuracy"]
    easy = summary["easy_pattern_accuracy"]
    hard_pct = hard * 100 if hard.max() <= 1.0 else hard
    easy_pct = easy * 100 if easy.max() <= 1.0 else easy

    ax.plot(x, hard_pct, color="#EF4444", marker="o", linewidth=2, label="Hard Needles")
    ax.plot(x, easy_pct, color=brand_color, marker="s", linewidth=2, label="Easy Patterns")

    ax.set_xscale("log")
    ax.set_xlabel("Number of Emails (log scale)")
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.0f%%"))
    ax.set_title("Accuracy by Question Type vs Scale", fontweight="bold")
    ax.legend()

    fig.tight_layout()
    _save(fig, output_path, dpi)


def generate_token_cost_chart(
    summary: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Bar chart: total tokens per tier."""
    setup_style(brand_color)

    fig, ax = plt.subplots(figsize=(9, 5))
    labels = [str(t) for t in summary["tier"]]
    ax.bar(labels, summary["total_tokens"], color=brand_color, edgecolor="white", linewidth=0.5)

    ax.set_xlabel("Tier (email count)")
    ax.set_ylabel("Total Tokens")
    ax.set_title("Token Cost by Scale", fontweight="bold")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    plt.xticks(rotation=45, ha="right")

    fig.tight_layout()
    _save(fig, output_path, dpi)


def generate_tool_calls_chart(
    summary: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Bar chart: total tool calls per tier (amber bars)."""
    setup_style(brand_color)

    amber = "#F59E0B"
    fig, ax = plt.subplots(figsize=(9, 5))
    labels = [str(t) for t in summary["tier"]]
    ax.bar(labels, summary["total_turns"], color=amber, edgecolor="white", linewidth=0.5)

    ax.set_xlabel("Tier (email count)")
    ax.set_ylabel("Total Tool Calls")
    ax.set_title("Tool Calls by Scale", fontweight="bold")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    plt.xticks(rotation=45, ha="right")

    fig.tight_layout()
    _save(fig, output_path, dpi)


def generate_response_time_dist_chart(
    results: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Box plot of response time distribution per tier (needle_present=True rows only)."""
    setup_style(brand_color)

    # Filter to needle_present rows
    if "needle_present" in results.columns:
        df = results[results["needle_present"] == True].copy()
    else:
        df = results.copy()

    if df.empty:
        df = results.copy()

    # Build per-tier groups as list of arrays for boxplot
    tiers = sorted(df["tier"].unique())
    data_groups = [df.loc[df["tier"] == t, "time_seconds"].dropna().values for t in tiers]
    labels = [str(t) for t in tiers]

    fig, ax = plt.subplots(figsize=(10, 5))

    bp = ax.boxplot(
        data_groups,
        tick_labels=labels,
        patch_artist=True,
        medianprops=dict(color="#1F2937", linewidth=2),
    )
    for patch in bp["boxes"]:
        patch.set_facecolor(brand_color)
        patch.set_alpha(0.6)

    ax.set_xlabel("Tier (email count)")
    ax.set_ylabel("Response Time (s)")
    ax.set_title("Response Time Distribution (needle-present runs)", fontweight="bold")
    plt.xticks(rotation=45, ha="right")

    fig.tight_layout()
    _save(fig, output_path, dpi)


def generate_scorecard_chart(
    summary: pd.DataFrame,
    output_path: str,
    dpi: int = 300,
    brand_color: str = "#6366F1",
) -> None:
    """Styled table as PNG: Emails, Accuracy, Median Time, Total Tokens, Tool Calls, Timeouts."""
    setup_style(brand_color)

    # Build display table
    acc_col = summary["accuracy"]
    acc_pct = acc_col * 100 if acc_col.max() <= 1.0 else acc_col

    rows = []
    for _, row in summary.iterrows():
        cost = row.get("total_cost_usd", 0)
        rows.append(
            [
                f"{int(row['tier']):,}",
                f"{acc_pct[row.name]:.1f}%",
                f"{row['median_time_seconds']:.1f}s",
                f"{int(row['total_tokens']):,}",
                f"{int(row['total_turns']):,}",
                f"${cost:.2f}" if cost else "$0.00",
                f"{int(row['timeout_count'])}",
            ]
        )

    col_labels = ["Emails", "Accuracy", "Median Time", "Total Tokens", "Turns", "Cost", "Timeouts"]

    n_rows = len(rows)
    n_cols = len(col_labels)

    fig_height = max(2.5, 0.5 * n_rows + 1.2)
    fig, ax = plt.subplots(figsize=(10, fig_height))
    ax.axis("off")

    tbl = ax.table(
        cellText=rows,
        colLabels=col_labels,
        cellLoc="center",
        loc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.scale(1, 1.6)

    # Style header row
    header_color = "#1F2937"
    for col_idx in range(n_cols):
        cell = tbl[0, col_idx]
        cell.set_facecolor(header_color)
        cell.set_text_props(color="white", fontweight="bold")

    # Alternate row shading
    for row_idx in range(1, n_rows + 1):
        bg = "#F3F4F6" if row_idx % 2 == 0 else "white"
        for col_idx in range(n_cols):
            tbl[row_idx, col_idx].set_facecolor(bg)

    ax.set_title("Benchmark Scorecard", fontweight="bold", pad=12)

    fig.tight_layout()
    _save(fig, output_path, dpi)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _save(fig: plt.Figure, output_path: str, dpi: int) -> None:
    """Save figure and close it."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(path), dpi=dpi, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# CLI / main
# ---------------------------------------------------------------------------

def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Generate benchmark report charts.")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument(
        "--summary",
        default=None,
        help="Path to benchmark_summary.csv (overrides config)",
    )
    parser.add_argument(
        "--results",
        default=None,
        help="Path to benchmark_results.csv (overrides config)",
    )
    args = parser.parse_args(argv)

    # Load config
    with open(args.config, "r") as fh:
        cfg = yaml.safe_load(fh)

    report_cfg = cfg.get("report", {})
    output_dir = Path(report_cfg.get("output_dir", "results/"))
    dpi = int(report_cfg.get("chart_dpi", 300))
    formats = list(report_cfg.get("chart_formats", ["png", "svg"]))
    brand_color = report_cfg.get("brand_color", "#6366F1")

    charts_dir = output_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    # Resolve CSV paths
    summary_path = args.summary or str(output_dir / "benchmark_summary.csv")
    results_path = args.results or str(output_dir / "benchmark_results.csv")

    summary = load_summary(summary_path)
    results = load_results(results_path)

    setup_style(brand_color)

    chart_generators = [
        ("01_breaking_point", generate_breaking_point_chart, [summary]),
        ("02_accuracy_by_type", generate_accuracy_by_type_chart, [summary]),
        ("03_token_cost", generate_token_cost_chart, [summary]),
        ("04_tool_calls", generate_tool_calls_chart, [summary]),
        ("05_response_time_dist", generate_response_time_dist_chart, [results]),
        ("06_scorecard", generate_scorecard_chart, [summary]),
    ]

    for name, generator, data_args in chart_generators:
        for fmt in formats:
            output_path = charts_dir / f"{name}.{fmt}"
            print(f"  Generating {output_path} …")
            generator(*data_args, str(output_path), dpi=dpi, brand_color=brand_color)

    print(f"\nDone. Charts written to {charts_dir}/")


if __name__ == "__main__":
    main()
