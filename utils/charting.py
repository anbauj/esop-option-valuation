"""
Charting & Visualization Utility for ESOP & Option Valuation.
Generates institutional-quality visual charts for valuation pitch decks and reports.
"""

import os
from typing import Dict, Any, List
import matplotlib.pyplot as plt
import numpy as np


def generate_valuation_plots(
    inputs: Dict[str, Any],
    bsm_results: Dict[str, Any],
    lattice_results: Dict[str, Any],
    mc_results: Dict[str, Any],
    sensitivity_data: Dict[str, Any],
    output_dir: str = "reports"
) -> Dict[str, str]:
    """
    Generates high-resolution publication-quality valuation diagrams:
    1. Model Comparison Waterfall / Bar Chart
    2. 2D Sensitivity Heatmap (Volatility vs Suboptimal Early Exercise Multiple)
    3. Monte Carlo Path & Distribution Chart
    """
    os.makedirs(output_dir, exist_ok=True)
    plot_paths = {}

    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    plt.rcParams.update({'font.sans-serif': 'DejaVu Sans', 'font.size': 10})

    # -------------------------------------------------------------
    # 1. Valuation Method Comparison Chart
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=300)
    methods = [
        "Contractual BSM\n(Baseline)",
        "Expected Term BSM\n(SAB 107/110)",
        "Hull-White Lattice\n(ASC 718 Benchmark)",
        "Monte Carlo Sim\n(50k Paths)"
    ]
    values = [
        bsm_results["contractual_bsm"],
        bsm_results["expected_life_bsm"],
        lattice_results["fair_value"],
        mc_results["fair_value"]
    ]
    colors = ["#4A90E2", "#50E3C2", "#1F4E78", "#F5A623"]

    bars = ax.bar(methods, values, color=colors, width=0.55, edgecolor="#2C3E50", linewidth=1.2)
    ax.set_ylabel("Option Fair Value ($)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_title("ESOP Fair Value Benchmark by Methodology\n(Impact of Vesting & Suboptimal Early Exercise)", 
                 fontsize=12, fontweight='bold', pad=12, color="#1F4E78")
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    # Add data labels
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2., h + (max(values) * 0.02),
                f"${h:.2f}", ha='center', va='bottom', fontsize=10, fontweight='bold')

    plt.tight_layout()
    chart1_path = os.path.join(output_dir, "model_comparison_benchmark.png")
    plt.savefig(chart1_path)
    plt.close()
    plot_paths["model_comparison"] = chart1_path

    # -------------------------------------------------------------
    # 2. Sensitivity Heatmap / Multi-Curve Plot
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=300)
    vols = [v * 100 for v in sensitivity_data["volatilities"]]
    multiples = sensitivity_data["multiples"]
    matrix = np.array(sensitivity_data["matrix"])

    # Line plot across volatilities for each multiple M
    markers = ['o', 's', '^', 'D', 'v']
    line_colors = ["#E74C3C", "#E67E22", "#27AE60", "#2980B9", "#8E44AD"]

    for idx, m_val in enumerate(multiples):
        curve = matrix[:, idx]
        ax.plot(vols, curve, marker=markers[idx % len(markers)], color=line_colors[idx % len(line_colors)],
                linewidth=2, label=f"Exercise Hurdle M = {m_val:.1f}x Strike")

    ax.set_xlabel("Expected Annual Volatility (%)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_ylabel("ESOP Fair Value ($)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_title("Hull-White Lattice Sensitivity: Volatility vs. Early Exercise Threshold", 
                 fontsize=12, fontweight='bold', pad=12, color="#1F4E78")
    ax.legend(frameon=True, facecolor="#F9F9F9", framealpha=0.9)
    ax.grid(True, linestyle='--', alpha=0.6)

    plt.tight_layout()
    chart2_path = os.path.join(output_dir, "volatility_exercise_sensitivity.png")
    plt.savefig(chart2_path)
    plt.close()
    plot_paths["sensitivity_curve"] = chart2_path

    # -------------------------------------------------------------
    # 3. Monte Carlo Outcome Breakdown Pie / Donut Chart
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=300)
    labels = [
        f"Exercised Early\n(Post-Vesting)\n{mc_results['exercised_early_pct']}%",
        f"Exercised at\nMaturity\n{mc_results['exercised_at_maturity_pct']}%",
        f"Forfeited\n(Pre-Vesting)\n{mc_results['forfeited_pct']}%",
        f"Expired\nWorthless\n{mc_results['expired_worthless_pct']}%"
    ]
    sizes = [
        mc_results["exercised_early_pct"],
        mc_results["exercised_at_maturity_pct"],
        mc_results["forfeited_pct"],
        mc_results["expired_worthless_pct"]
    ]
    pie_colors = ["#2ECC71", "#3498DB", "#E74C3C", "#95A5A6"]

    wedges, texts = ax.pie(
        sizes, labels=labels, colors=pie_colors, startangle=140,
        textprops=dict(color="#2C3E50", fontweight='bold', fontsize=9),
        wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2)
    )
    ax.set_title("Monte Carlo Path Outcomes (50,000 Simulated Paths)\nEmpirical Exercise Distribution", 
                 fontsize=11, fontweight='bold', pad=12, color="#1F4E78")

    plt.tight_layout()
    chart3_path = os.path.join(output_dir, "monte_carlo_outcome_distribution.png")
    plt.savefig(chart3_path)
    plt.close()
    plot_paths["mc_distribution"] = chart3_path

    return plot_paths
