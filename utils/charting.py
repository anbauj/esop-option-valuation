"""
Charting & Visualization Utility for ESOP & Option Valuation.
Generates the charts used in the README, the guide and the website.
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
    3. Monte Carlo outcomes (bar chart)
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
        "Black-Scholes\n(full term)",
        "Black-Scholes\n(SAB 107/110 term)",
        "Hull-White lattice\n(fair value)",
        f"Monte Carlo\n(±${mc_results['standard_error']:.2f})",
        "Lattice, including\nexpected leavers"
    ]
    values = [
        bsm_results["contractual_bsm"],
        bsm_results["expected_life_bsm"],
        lattice_results["fair_value"],
        mc_results["fair_value"],
        lattice_results["expected_cost_per_grant"]
    ]
    colors = ["#4A90E2", "#50E3C2", "#1F4E78", "#F5A623", "#BFC5CC"]

    bars = ax.bar(methods, values, color=colors, width=0.55, edgecolor="#2C3E50", linewidth=1.2)
    ax.set_ylabel("Value per option ($)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_title("Value of one employee option by method\n(grey: average cost per option granted)", 
                 fontsize=12, fontweight='bold', pad=12, color="#1F4E78")
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.grid(axis='x', visible=False)
    ax.tick_params(axis='x', labelsize=8.5)
    ax.set_ylim(0, max(values) * 1.12)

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
    markers = ['o', 's', '^', 'D', 'v', 'P']
    line_colors = ["#E74C3C", "#E67E22", "#27AE60", "#2980B9", "#8E44AD", "#34495E"]

    for idx, m_val in enumerate(multiples):
        curve = matrix[:, idx]
        ax.plot(vols, curve, marker=markers[idx % len(markers)], color=line_colors[idx % len(line_colors)],
                linewidth=2, label=f"Exercise Hurdle M = {m_val:.1f}x Strike")

    ax.set_xlabel("Expected Annual Volatility (%)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_ylabel("ESOP Fair Value ($)", fontsize=11, fontweight='bold', color="#1F4E78")
    ax.set_title("Hull-White fair value: volatility and early-exercise level", 
                 fontsize=12, fontweight='bold', pad=12, color="#1F4E78")
    ax.legend(frameon=True, facecolor="#F9F9F9", framealpha=0.9)
    ax.grid(True, linestyle='--', alpha=0.6)

    plt.tight_layout()
    chart2_path = os.path.join(output_dir, "volatility_exercise_sensitivity.png")
    plt.savefig(chart2_path)
    plt.close()
    plot_paths["sensitivity_curve"] = chart2_path

    # -------------------------------------------------------------
    # 3. Monte Carlo Outcomes
    # -------------------------------------------------------------
    outcomes = [
        ("Expired worthless", mc_results["expired_worthless_pct"]),
        ("Exercised when the stock reached M x K", mc_results["exercised_early_pct"]),
        ("Exercised at maturity", mc_results["exercised_at_maturity_pct"]),
        ("Left before vesting, option lost", mc_results["forfeited_pct"]),
        ("Left after vesting, worthless", mc_results["left_worthless_pct"]),
        ("Left after vesting, exercised", mc_results["left_exercised_pct"]),
    ]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=300)
    names, shares = zip(*outcomes)
    ax.barh(names, shares, color="#1F4E78", height=0.6)
    ax.invert_yaxis()
    for y, value in enumerate(shares):
        ax.text(value + 0.6, y, f"{value:.1f}%", va='center', fontsize=10, fontweight='bold')
    ax.set_xlim(0, max(shares) * 1.15)
    ax.set_xlabel("Share of simulated options (%)")
    ax.grid(axis='y', visible=False)
    ax.grid(axis='x', linestyle='--', alpha=0.5)
    ax.set_title(f"What happened to {mc_results['num_simulations']:,} simulated options\n(risk-neutral shares, not a forecast)",
                 fontsize=11, fontweight='bold', pad=12, color="#1F4E78")

    plt.tight_layout()
    chart3_path = os.path.join(output_dir, "monte_carlo_outcome_distribution.png")
    plt.savefig(chart3_path)
    plt.close()
    plot_paths["mc_distribution"] = chart3_path

    return plot_paths
