"""
Hull-White / Cox-Ross-Rubinstein (CRR) Binomial Lattice Model for ESOP Valuation.
Follows US GAAP ASC 718, IFRS 2, and Ind AS 102 share-based payment standards.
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


def aligned_steps(
    S: float,
    K: float,
    T: float,
    vesting_years: float,
    sigma: float,
    early_exercise_multiple: float,
    min_steps: int = 300
) -> int:
    """
    A number of steps (about min_steps or more) that fits the option's two special points:
    a tree price lands on the exercise level M * K, and a step ends close to the vesting date.

    With an arbitrary number of steps the level usually falls between two tree prices, the rule acts at
    the higher one, and the value comes out too high (it zigzags as steps are added).
    """
    distance = math.log(early_exercise_multiple * K / S) if early_exercise_multiple * K > S else 0.0
    if distance == 0.0:
        return min_steps
    fewest_moves = math.ceil(distance / sigma * math.sqrt(min_steps / T))
    best_miss, best_steps = math.inf, min_steps
    for moves in range(fewest_moves, fewest_moves + 4):
        steps = math.floor((moves * sigma / distance) ** 2 * T)
        if steps > 4 * min_steps:  # level less than one up-move away: aligning would need too many steps
            break
        dt = T / steps
        late = math.ceil(vesting_years / dt - 1e-9) * dt - vesting_years
        above = moves * sigma * math.sqrt(dt) - distance
        if late + 3.0 * above < best_miss:
            best_miss, best_steps = late + 3.0 * above, steps
    return best_steps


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
      - 'fair_value': value of one option that vests. Leaving before vesting is not part of it:
        IFRS 2 (para. 19), Ind AS 102 and ASC 718 adjust the number of options for that instead.
      - 'vesting_probability': share of options expected to vest
      - 'expected_cost_per_grant': fair_value * vesting_probability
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

    # Probability that the employee stays until the vesting date
    vesting_probability = math.exp(-pre_vesting_forfeiture_rate * vesting_years)
    # Post-vesting turnover probability in dt
    p_exit_post = 1.0 - math.exp(-post_vesting_turnover_rate * dt)

    vesting_step = int(math.ceil(vesting_years / dt - 1e-9))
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
            # Pre-vesting: early exercise is not allowed, so the value is the continuation value.
            # Leavers are handled by vesting_probability below, not in the price.
            new_values = continuation
        else:
            # Post-vesting, at or above M * K: the employee exercises.
            # Below it: the employee leaves with probability p_exit_post and takes the intrinsic value
            # (zero if out of the money); otherwise the option is held, or exercised if that is worth more.
            below = (1.0 - p_exit_post) * np.maximum(intrinsic, continuation) + p_exit_post * intrinsic
            new_values = np.where(st_prices >= exercise_barrier * (1.0 - 1e-12), intrinsic, below)

        values = new_values
        if store_lattice:
            lattice_stock.append(st_prices.tolist())
            lattice_option.append(values.tolist())

    fair_value = float(values[0])

    return {
        "fair_value": round(fair_value, 4),
        "vesting_probability": round(vesting_probability, 4),
        "expected_cost_per_grant": round(fair_value * vesting_probability, 4),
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
