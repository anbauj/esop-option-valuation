"""
ESOP & Financial Instruments Valuation Engine - Command Line Interface.
Runs multi-model valuation, sensitivity analysis, Excel workbook generation,
and visual chart rendering.
"""

import argparse
import os
import sys

from models.black_scholes import black_scholes_call, calculate_greeks
from models.binomial_lattice import aligned_steps, esop_hull_white_lattice
from models.monte_carlo import esop_monte_carlo
from utils.excel_export import export_valuation_to_excel
from utils.charting import generate_valuation_plots


def run_full_valuation(
    S: float = 100.0,
    K: float = 100.0,
    T: float = 7.0,
    vesting_years: float = 3.0,
    r: float = 0.065,
    sigma: float = 0.35,
    q: float = 0.01,
    early_exercise_multiple: float = 2.0,
    pre_vesting_forfeiture_rate: float = 0.03,
    post_vesting_turnover_rate: float = 0.02,
    lattice_steps: int = 300,
    mc_simulations: int = 50000,
    output_dir: str = "reports"
):
    print("=" * 78)
    print("               EMPLOYEE STOCK OPTION (ESOP) VALUATION               ")
    print("   Independent personal project, for learning. Not accounting advice.   ")
    print("=" * 78)

    inputs = {
        "S": S,
        "K": K,
        "T": T,
        "vesting_years": vesting_years,
        "r": r,
        "sigma": sigma,
        "q": q,
        "early_exercise_multiple": early_exercise_multiple,
        "pre_vesting_forfeiture_rate": pre_vesting_forfeiture_rate,
        "post_vesting_turnover_rate": post_vesting_turnover_rate
    }

    print("\n[+] Model Input Parameters:")
    print(f"  * Underlying Stock Spot Price (S):      ${S:.2f}")
    print(f"  * Strike / Exercise Price (K):          ${K:.2f}")
    print(f"  * Contractual Option Term (T):          {T:.1f} Years")
    print(f"  * Vesting Cliff / Period:               {vesting_years:.1f} Years")
    print(f"  * Expected Asset Volatility (sigma):    {sigma * 100:.1f}%")
    print(f"  * Risk-Free Interest Rate (r):          {r * 100:.2f}%")
    print(f"  * Continuous Dividend Yield (q):        {q * 100:.2f}%")
    print(f"  * Early Exercise Multiple (M):          {early_exercise_multiple:.1f}x Strike (${early_exercise_multiple * K:.2f})")
    print(f"  * Pre-Vesting Forfeiture Rate (p.a.):   {pre_vesting_forfeiture_rate * 100:.1f}%")
    print(f"  * Post-Vesting Turnover Rate (p.a.):    {post_vesting_turnover_rate * 100:.1f}%")

    # 1. Closed-Form Black-Scholes-Merton
    print("\n[+] Computing Black-Scholes-Merton Models...")
    bsm_contractual = black_scholes_call(S, K, T, r, sigma, q)
    # Expected Life under SEC SAB 107/110 simplified method: (Vesting + Term) / 2
    expected_life = (vesting_years + T) / 2.0
    bsm_expected_life = black_scholes_call(S, K, expected_life, r, sigma, q)
    greeks = calculate_greeks(S, K, expected_life, r, sigma, q)

    bsm_results = {
        "contractual_bsm": round(bsm_contractual, 4),
        "expected_life_bsm": round(bsm_expected_life, 4),
        "expected_life": round(expected_life, 2)
    }

    # 2. Hull-White Enhanced Binomial Lattice
    lattice_steps = aligned_steps(S, K, T, vesting_years, sigma, early_exercise_multiple, lattice_steps)
    print(f"[+] Solving Hull-White Binomial Lattice ({lattice_steps} time steps)...")
    lattice_results = esop_hull_white_lattice(
        S=S, K=K, T=T, vesting_years=vesting_years,
        r=r, sigma=sigma, q=q,
        early_exercise_multiple=early_exercise_multiple,
        pre_vesting_forfeiture_rate=pre_vesting_forfeiture_rate,
        post_vesting_turnover_rate=post_vesting_turnover_rate,
        steps=lattice_steps
    )

    # 3. Monte Carlo Simulation Engine
    print(f"[+] Running Monte Carlo Path Engine ({mc_simulations:,} simulated paths)...")
    mc_results = esop_monte_carlo(
        S=S, K=K, T=T, vesting_years=vesting_years,
        r=r, sigma=sigma, q=q,
        early_exercise_multiple=early_exercise_multiple,
        pre_vesting_forfeiture_rate=pre_vesting_forfeiture_rate,
        post_vesting_turnover_rate=post_vesting_turnover_rate,
        num_simulations=mc_simulations
    )

    # 4. Sensitivity Matrix (Volatility vs Early Exercise Multiple)
    print("[+] Evaluating 2D Sensitivity Grid (Volatility vs Multiple M)...")
    vols = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
    multiples = [1.5, 1.8, 2.0, 2.2, 2.5, 3.0]
    matrix = []

    for v in vols:
        row = []
        for m in multiples:
            res = esop_hull_white_lattice(
                S=S, K=K, T=T, vesting_years=vesting_years,
                r=r, sigma=v, q=q,
                early_exercise_multiple=m,
                pre_vesting_forfeiture_rate=pre_vesting_forfeiture_rate,
                post_vesting_turnover_rate=post_vesting_turnover_rate,
                steps=aligned_steps(S, K, T, vesting_years, v, m)
            )
            row.append(res["fair_value"])
        matrix.append(row)

    sensitivity_data = {
        "volatilities": vols,
        "multiples": multiples,
        "matrix": matrix
    }

    # Output Console Tables
    print("\n" + "=" * 78)
    print("                    FAIR VALUE BENCHMARK SUMMARY                     ")
    print("=" * 78)
    print(f"{'Methodology':<36} | {'Fair Value ($)':<14} | {'Variance vs Contractual':<22}")
    print("-" * 78)
    diff_exp = ((bsm_expected_life - bsm_contractual) / bsm_contractual) * 100
    diff_lat = ((lattice_results['fair_value'] - bsm_contractual) / bsm_contractual) * 100
    diff_mc = ((mc_results['fair_value'] - bsm_contractual) / bsm_contractual) * 100

    print(f"{'1. Black-Scholes (Contractual Life)':<36} | ${bsm_contractual:>11.2f} | {'Baseline (0.0%)':>22}")
    print(f"{'2. Black-Scholes (Expected Term SAB 107)':<36} | ${bsm_expected_life:>11.2f} | {diff_exp:>21.1f}%")
    print(f"{'3. Hull-White Lattice (Fair Value)':<36} | ${lattice_results['fair_value']:>11.2f} | {diff_lat:>21.1f}%")
    print(f"{'4. Monte Carlo (check of the lattice)':<36} | ${mc_results['fair_value']:>11.2f} | {diff_mc:>21.1f}%")
    print("=" * 78)
    print(f"  Monte Carlo standard error: +/- ${mc_results['standard_error']:.2f}")
    print(f"  Options expected to vest: {lattice_results['vesting_probability'] * 100:.1f}%. Expected cost per option granted: "
          f"${lattice_results['expected_cost_per_grant']:.2f}")
    print("  (Leavers before vesting change the number of options, not the fair value: IFRS 2 para. 19.)")

    print("\n[+] Analytical Greeks (Evaluated at Expected Life):")
    print(f"  Delta:  {greeks['delta_call']:+.4f} (dV/dS)    |  Gamma: {greeks['gamma']:.6f}")
    print(f"  Vega:   ${greeks['vega']:+.4f} / +1% vol  |  Theta: ${greeks['theta_call_daily']:.4f} / day")
    print(f"  Rho:    ${greeks['rho_call']:+.4f} / +1% r    |  d1:    {greeks['d1']:.4f}  |  d2: {greeks['d2']:.4f}")

    print("\n[+] Monte Carlo Outcomes (risk-neutral, not a forecast):")
    print(f"  * Exercised Early (Post-Vesting S >= M*K): {mc_results['exercised_early_pct']}%")
    print(f"  * Left After Vesting, Exercised:           {mc_results['left_exercised_pct']}%")
    print(f"  * Left After Vesting, Worthless:           {mc_results['left_worthless_pct']}%")
    print(f"  * Exercised at Final Maturity:             {mc_results['exercised_at_maturity_pct']}%")
    print(f"  * Forfeited (Pre-Vesting Turnover):        {mc_results['forfeited_pct']}%")
    print(f"  * Expired Out-of-the-Money:                {mc_results['expired_worthless_pct']}%")
    print(f"  * Average Realized Life:                   {mc_results['avg_exercise_year']:.2f} Years")

    # Export to Excel
    os.makedirs(output_dir, exist_ok=True)
    excel_path = os.path.join(output_dir, "esop_valuation_model.xlsx")
    saved_excel = export_valuation_to_excel(
        inputs=inputs,
        bsm_results=bsm_results,
        lattice_results=lattice_results,
        mc_results=mc_results,
        greeks=greeks,
        sensitivity_data=sensitivity_data,
        output_path=excel_path
    )
    print(f"\n[OK] Excel Valuation Model successfully generated:")
    print(f"     -> {saved_excel}")

    # Generate Visualization Charts
    plot_paths = generate_valuation_plots(
        inputs=inputs,
        bsm_results=bsm_results,
        lattice_results=lattice_results,
        mc_results=mc_results,
        sensitivity_data=sensitivity_data,
        output_dir=output_dir
    )
    print(f"[OK] Visual Charts successfully saved to {output_dir}:")
    for k, v in plot_paths.items():
        print(f"     -> [{k}]: {v}")

    print("\nValuation execution complete.\n")


def main():
    parser = argparse.ArgumentParser(description="ESOP & Option Valuation Engine")
    parser.add_argument("--spot", "-s", type=float, default=100.0, help="Underlying spot price (default: 100.0)")
    parser.add_argument("--strike", "-k", type=float, default=100.0, help="Strike price (default: 100.0)")
    parser.add_argument("--term", "-t", type=float, default=7.0, help="Contractual term in years (default: 7.0)")
    parser.add_argument("--vesting", "-v", type=float, default=3.0, help="Vesting years (default: 3.0)")
    parser.add_argument("--rate", "-r", type=float, default=0.065, help="Risk free rate (default: 0.065)")
    parser.add_argument("--vol", type=float, default=0.35, help="Volatility sigma (default: 0.35)")
    parser.add_argument("--div", "-q", type=float, default=0.01, help="Dividend yield (default: 0.01)")
    parser.add_argument("--multiple", "-m", type=float, default=2.0, help="Early exercise multiple (default: 2.0)")
    parser.add_argument("--forfeiture", type=float, default=0.03, help="Pre-vesting forfeiture rate (default: 0.03)")
    parser.add_argument("--turnover", type=float, default=0.02, help="Post-vesting turnover rate (default: 0.02)")
    parser.add_argument("--steps", type=int, default=300, help="Minimum lattice steps, adjusted so that a tree price lands on M*K (default: 300)")
    parser.add_argument("--sims", type=int, default=50000, help="Monte Carlo simulations (default: 50000)")
    parser.add_argument("--out", type=str, default="reports", help="Output directory (default: reports)")

    args = parser.parse_args()

    run_full_valuation(
        S=args.spot,
        K=args.strike,
        T=args.term,
        vesting_years=args.vesting,
        r=args.rate,
        sigma=args.vol,
        q=args.div,
        early_exercise_multiple=args.multiple,
        pre_vesting_forfeiture_rate=args.forfeiture,
        post_vesting_turnover_rate=args.turnover,
        lattice_steps=args.steps,
        mc_simulations=args.sims,
        output_dir=args.out
    )


if __name__ == "__main__":
    main()
