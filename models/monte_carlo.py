"""
Monte Carlo Simulation Engine for Employee Stock Options (ESOPs).
Simulates geometric Brownian motion paths with discrete exercise boundaries,
vesting conditions, and suboptimal exercise multiple triggers.
"""

import math
import numpy as np
from typing import Dict, Any


def esop_monte_carlo(
    S: float,
    K: float,
    T: float,
    vesting_years: float,
    r: float,
    sigma: float,
    q: float = 0.0,
    early_exercise_multiple: float = 2.0,
    pre_vesting_forfeiture_rate: float = 0.03,
    post_vesting_turnover_rate: float = 0.02,
    num_simulations: int = 50000,
    num_steps: int = 252,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Monte Carlo path simulation for ESOP fair value.

    Parameters:
    -----------
    S : float : Current stock price
    K : float : Strike price
    T : float : Contractual life in years
    vesting_years : float : Vesting cliff in years
    r : float : Risk-free rate
    sigma : float : Volatility
    q : float : Dividend yield
    early_exercise_multiple : float : Suboptimal exercise multiple (M)
    pre_vesting_forfeiture_rate : float : Annual rate of leaving before vesting (option lost)
    post_vesting_turnover_rate : float : Annual rate of leaving after vesting (option exercised if in the money, else lost)
    num_simulations : int : Number of simulated asset paths
    num_steps : int : Number of discrete time steps
    seed : int : Random seed for reproducibility

    Returns:
    --------
    Dict with the same rules and definitions as the lattice: 'fair_value' is for an option that vests,
    'expected_cost_per_grant' includes employees who leave before vesting. The shares of outcomes are
    risk-neutral, so they are not forecasts.
    """
    np.random.seed(seed)
    dt = T / num_steps
    vesting_step = int(math.ceil(vesting_years / dt - 1e-9))
    # The price is only checked num_steps times, so a short touch of M * K can be missed. Lowering the
    # level slightly corrects this (Broadie, Glasserman and Kou, 1997).
    exercise_barrier = early_exercise_multiple * K * math.exp(-0.5826 * sigma * math.sqrt(dt))
    p_exit_post = 1.0 - math.exp(-post_vesting_turnover_rate * dt)

    drift = (r - q - 0.5 * sigma**2) * dt
    vol = sigma * math.sqrt(dt)

    # Generate random normal increments
    # Shape: (num_simulations, num_steps)
    z = np.random.standard_normal((num_simulations, num_steps))
    log_returns = drift + vol * z

    # Simulate price paths
    price_paths = np.zeros((num_simulations, num_steps + 1))
    price_paths[:, 0] = S
    for step in range(1, num_steps + 1):
        price_paths[:, step] = price_paths[:, step - 1] * np.exp(log_returns[:, step - 1])

    # Pre-vesting: does the employee stay until the vesting date?
    p_survive_vesting = math.exp(-pre_vesting_forfeiture_rate * vesting_years)
    vested = np.random.uniform(0, 1, num_simulations) < p_survive_vesting

    # Payoffs are computed for every path as if it vests; whether it does is independent of the price.
    discounted_payoffs = np.zeros(num_simulations)
    exercise_times = np.full(num_simulations, float(T))
    outcome = np.full(num_simulations, -1)  # 0 early, 1 left with value, 2 left without, 3 maturity, 4 worthless
    active = np.ones(num_simulations, dtype=bool)

    for step in range(vesting_step, num_steps + 1):
        price = price_paths[:, step]
        intrinsic = np.maximum(0.0, price - K)
        discount = math.exp(-r * step * dt)

        hit = active & (price >= exercise_barrier)
        left = active & ~hit & (np.random.uniform(0, 1, num_simulations) < p_exit_post) & (step < num_steps)
        end = active & ~hit & (step == num_steps)

        done = hit | left | end
        discounted_payoffs[done] = intrinsic[done] * discount
        exercise_times[done] = step * dt
        outcome[hit] = 0
        outcome[left] = np.where(intrinsic[left] > 0, 1, 2)
        outcome[end] = np.where(intrinsic[end] > 0, 3, 4)
        active &= ~done

    fair_value = float(np.mean(discounted_payoffs))
    std_err = float(np.std(discounted_payoffs) / math.sqrt(num_simulations))

    def share(code: int) -> float:
        return round(float(np.mean(vested & (outcome == code))) * 100, 2)

    return {
        "fair_value": round(fair_value, 4),
        "standard_error": round(std_err, 4),
        "confidence_interval_95": [
            round(fair_value - 1.96 * std_err, 4),
            round(fair_value + 1.96 * std_err, 4)
        ],
        "expected_cost_per_grant": round(fair_value * p_survive_vesting, 4),
        "num_simulations": num_simulations,
        "forfeited_pct": round(float(np.mean(~vested)) * 100, 2),
        "exercised_early_pct": share(0),
        "left_exercised_pct": share(1),
        "left_worthless_pct": share(2),
        "exercised_at_maturity_pct": share(3),
        "expired_worthless_pct": share(4),
        "avg_exercise_year": round(float(np.mean(exercise_times[vested])), 2)
    }
