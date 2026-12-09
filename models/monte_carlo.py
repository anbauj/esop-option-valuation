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
    pre_vesting_forfeiture_rate : float : Annual forfeiture hazard rate
    num_simulations : int : Number of simulated asset paths
    num_steps : int : Number of discrete time steps
    seed : int : Random seed for reproducibility

    Returns:
    --------
    Dict containing fair value, standard error, exercise statistics.
    """
    np.random.seed(seed)
    dt = T / num_steps
    vesting_step = int(math.ceil(vesting_years / dt))
    exercise_barrier = early_exercise_multiple * K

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

    # Pre-vesting survival check per path
    # Probability of surviving until vesting: exp(-pre_vesting_forfeiture_rate * vesting_years)
    p_survive_vesting = math.exp(-pre_vesting_forfeiture_rate * vesting_years)
    survived_vesting = np.random.uniform(0, 1, num_simulations) < p_survive_vesting

    discounted_payoffs = np.zeros(num_simulations)
    exercise_times = np.full(num_simulations, T)
    exercised_early_count = 0
    exercised_at_maturity_count = 0
    expired_worthless_count = 0
    forfeited_count = np.sum(~survived_vesting)

    for i in range(num_simulations):
        if not survived_vesting[i]:
            discounted_payoffs[i] = 0.0
            continue

        exercised = False
        # Post-vesting: check each step for suboptimal early exercise
        for step in range(vesting_step, num_steps + 1):
            curr_price = price_paths[i, step]
            t_curr = step * dt
            if curr_price >= exercise_barrier:
                # Early exercise triggered
                payoff = max(0.0, curr_price - K)
                discounted_payoffs[i] = payoff * math.exp(-r * t_curr)
                exercise_times[i] = t_curr
                exercised = True
                exercised_early_count += 1
                break

        if not exercised:
            # Reached maturity
            final_price = price_paths[i, -1]
            payoff = max(0.0, final_price - K)
            discounted_payoffs[i] = payoff * math.exp(-r * T)
            if payoff > 0:
                exercised_at_maturity_count += 1
            else:
                expired_worthless_count += 1

    fair_value = float(np.mean(discounted_payoffs))
    std_err = float(np.std(discounted_payoffs) / math.sqrt(num_simulations))

    return {
        "fair_value": round(fair_value, 4),
        "standard_error": round(std_err, 4),
        "confidence_interval_95": [
            round(fair_value - 1.96 * std_err, 4),
            round(fair_value + 1.96 * std_err, 4)
        ],
        "num_simulations": num_simulations,
        "forfeited_pct": round((forfeited_count / num_simulations) * 100, 2),
        "exercised_early_pct": round((exercised_early_count / num_simulations) * 100, 2),
        "exercised_at_maturity_pct": round((exercised_at_maturity_count / num_simulations) * 100, 2),
        "expired_worthless_pct": round((expired_worthless_count / num_simulations) * 100, 2),
        "avg_exercise_year": round(float(np.mean(exercise_times[survived_vesting])), 2)
    }
