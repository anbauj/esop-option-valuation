"""
Hull-White / Cox-Ross-Rubinstein (CRR) Binomial Lattice Model for ESOP Valuation.
Complies with US GAAP ASC 718, IFRS 2, and Ind AS 102 share-based payment standards.
Supports:
- Pre-vesting forfeiture rate
- Vesting lockup barrier (no exercise prior to vesting date)
- Post-vesting suboptimal early exercise multiple (M * K)
- Post-vesting employee turnover / forced early exercise
"""

import math
import numpy as np
from typing import Dict, Any, List, Tuple


def crr_standard_american_call(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0,
    steps: int = 100
) -> float:
    """
    Standard American Call option using Cox-Ross-Rubinstein (CRR) Binomial Tree.
    """
    dt = T / steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp((r - q) * dt) - d) / (u - d)
    df = math.exp(-r * dt)

    # Asset prices at maturity
    st_prices = np.array([S * (u ** j) * (d ** (steps - j)) for j in range(steps + 1)])
    # Option payoff at maturity
    values = np.maximum(0.0, st_prices - K)

    # Backward induction
    for i in range(steps - 1, -1, -1):
        st_prices = np.array([S * (u ** j) * (d ** (i - j)) for j in range(i + 1)])
        continuation = df * (p * values[1:i + 2] + (1.0 - p) * values[0:i + 1])
        intrinsic = np.maximum(0.0, st_prices - K)
        values = np.maximum(intrinsic, continuation)

    return float(values[0])


def esop_hull_white_lattice(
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
    steps: int = 100,
    store_lattice: bool = False
) -> Dict[str, Any]:
    """
    Enhanced Binomial Lattice Model for Employee Stock Options (Hull-White 2004).

    Parameters:
    -----------
    S : float : Current stock price
    K : float : Exercise / Strike price
    T : float : Contractual option life (years, e.g. 7.0 or 10.0)
    vesting_years : float : Vesting period (years, e.g. 2.0 or 3.0)
    r : float : Continuously compounded risk-free rate (e.g. 0.065)
    sigma : float : Expected annualized volatility (e.g. 0.35)
    q : float : Annual dividend yield (e.g. 0.01)
    early_exercise_multiple : float : Suboptimal exercise threshold multiple (M), e.g. 2.0 means exercise when S >= 2.0 * K
    pre_vesting_forfeiture_rate : float : Annualized employee voluntary/involuntary turnover pre-vesting (e.g. 0.03 = 3%)
    post_vesting_turnover_rate : float : Annualized employee departure rate post-vesting (e.g. 0.02 = 2%)
    steps : int : Number of time steps in the binomial lattice (default 100)
    store_lattice : bool : If True, stores stock and option price matrices (useful for smaller steps / tree display)

    Returns:
    --------
    Dict containing:
      - 'fair_value': ESOP fair value per option
      - 'vesting_step': Step index corresponding to vesting boundary
      - 'dt': Time delta per step
      - 'u', 'd', 'p': Lattice parameters
      - 'exercise_barrier': S >= M * K
    """
    dt = T / steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp((r - q) * dt) - d) / (u - d)
    df = math.exp(-r * dt)

    # Per-step survival / forfeiture probabilities
    # Probability employee remains through dt pre-vesting
    p_survive_pre = math.exp(-pre_vesting_forfeiture_rate * dt)
    # Post-vesting turnover probability in dt
    p_exit_post = 1.0 - math.exp(-post_vesting_turnover_rate * dt)

    vesting_step = int(math.ceil(vesting_years / dt))
    exercise_barrier = early_exercise_multiple * K

    # Node values array at terminal step N
    st_prices = np.array([S * (u ** j) * (d ** (steps - j)) for j in range(steps + 1)])
    values = np.maximum(0.0, st_prices - K)

    # Matrices for diagnostic storage if requested
    lattice_stock = []
    lattice_option = []

    if store_lattice:
        lattice_stock.append(st_prices.tolist())
        lattice_option.append(values.tolist())

    # Backward induction from step N-1 down to 0
    for i in range(steps - 1, -1, -1):
        t_curr = i * dt
        st_prices = np.array([S * (u ** j) * (d ** (i - j)) for j in range(i + 1)])
        intrinsic = np.maximum(0.0, st_prices - K)
        continuation = df * (p * values[1:i + 2] + (1.0 - p) * values[0:i + 1])

        new_values = np.zeros(i + 1)

        if i < vesting_step:
            # Pre-vesting: early exercise is legally forbidden.
            # If employee leaves (rate pre_vesting_forfeiture_rate), unvested options are forfeited (value = 0).
            # If employee stays, value is continuation.
            new_values = p_survive_pre * continuation
        else:
            # Post-vesting: options are vested.
            for j in range(i + 1):
                s_node = st_prices[j]
                node_intrinsic = intrinsic[j]
                node_cont = continuation[j]

                # Check Hull-White early exercise threshold
                if s_node >= exercise_barrier:
                    # Stock exceeded hurdle multiple M -> suboptimal employee early exercise
                    new_values[j] = node_intrinsic
                else:
                    # Below barrier:
                    # Employee may exit post-vesting with probability p_exit_post:
                    # - If in the money, employee exercises to harvest intrinsic value.
                    # - If out of the money, option expires unexercised.
                    exit_payoff = node_intrinsic if node_intrinsic > 0 else 0.0
                    hold_payoff = max(node_intrinsic, node_cont)
                    new_values[j] = (1.0 - p_exit_post) * hold_payoff + p_exit_post * exit_payoff

        values = new_values
        if store_lattice:
            lattice_stock.append(st_prices.tolist())
            lattice_option.append(values.tolist())

    fair_value = float(values[0])

    return {
        "fair_value": round(fair_value, 4),
        "steps": steps,
        "dt": round(dt, 4),
        "u": round(u, 4),
        "d": round(d, 4),
        "risk_neutral_p": round(p, 4),
        "vesting_step": vesting_step,
        "vesting_time": vesting_years,
        "exercise_barrier": round(exercise_barrier, 2),
        "early_exercise_multiple": early_exercise_multiple,
        "pre_vesting_forfeiture_rate": pre_vesting_forfeiture_rate,
        "post_vesting_turnover_rate": post_vesting_turnover_rate,
        "contractual_life": T,
        "lattice_stock": lattice_stock[::-1] if store_lattice else None,
        "lattice_option": lattice_option[::-1] if store_lattice else None
    }
