"""
Black-Scholes-Merton (BSM) Valuation Engine for Options & Plain-Vanilla ESOPs.
Includes analytical Greeks calculation and dividend yield adjustment (Merton 1973).
"""

import math
from typing import Dict, Any
from scipy.stats import norm


def black_scholes_call(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0
) -> float:
    """
    Calculate the European Call Option price using the Black-Scholes-Merton formula.

    Parameters:
    -----------
    S : float : Current underlying stock price
    K : float : Strike / Exercise price
    T : float : Time to maturity in years (or Expected Life for simplified ESOP)
    r : float : Continuously compounded risk-free rate (annualized, e.g. 0.065 for 6.5%)
    sigma : float : Annualized asset volatility (e.g. 0.35 for 35%)
    q : float : Continuous dividend yield (annualized, e.g. 0.015 for 1.5%)

    Returns:
    --------
    float : Fair value of the call option
    """
    if T <= 0:
        return max(0.0, S - K)
    if sigma <= 0:
        return max(0.0, S * math.exp(-q * T) - K * math.exp(-r * T))

    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    call_price = S * math.exp(-q * T) * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return max(0.0, call_price)


def black_scholes_put(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0
) -> float:
    """
    Calculate European Put Option price using Black-Scholes-Merton formula.
    """
    if T <= 0:
        return max(0.0, K - S)
    if sigma <= 0:
        return max(0.0, K * math.exp(-r * T) - S * math.exp(-q * T))

    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    put_price = K * math.exp(-r * T) * norm.cdf(-d2) - S * math.exp(-q * T) * norm.cdf(-d1)
    return max(0.0, put_price)


def calculate_greeks(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0
) -> Dict[str, float]:
    """
    Calculate first and second-order Greeks for Call and Put options.
    """
    if T <= 0 or sigma <= 0:
        return {
            "d1": 0.0,
            "d2": 0.0,
            "delta_call": 1.0 if S > K else 0.0,
            "delta_put": -1.0 if S < K else 0.0,
            "gamma": 0.0,
            "vega": 0.0,
            "theta_call": 0.0,
            "theta_put": 0.0,
            "rho_call": 0.0,
            "rho_put": 0.0
        }

    sqrt_T = math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * sqrt_T)
    d2 = d1 - sigma * sqrt_T

    pdf_d1 = norm.pdf(d1)
    cdf_d1 = norm.cdf(d1)
    cdf_d2 = norm.cdf(d2)
    cdf_neg_d1 = norm.cdf(-d1)
    cdf_neg_d2 = norm.cdf(-d2)
    exp_minus_qT = math.exp(-q * T)
    exp_minus_rT = math.exp(-r * T)

    # Delta
    delta_call = exp_minus_qT * cdf_d1
    delta_put = -exp_minus_qT * cdf_neg_d1

    # Gamma (identical for Call and Put)
    gamma = (exp_minus_qT * pdf_d1) / (S * sigma * sqrt_T)

    # Vega (per 1% volatility change, divide by 100 for percentage point sensitivity)
    vega = S * exp_minus_qT * pdf_d1 * sqrt_T

    # Theta (annualized decay; divide by 365 for daily decay)
    term1 = -(S * sigma * exp_minus_qT * pdf_d1) / (2 * sqrt_T)
    theta_call = term1 - r * K * exp_minus_rT * cdf_d2 + q * S * exp_minus_qT * cdf_d1
    theta_put = term1 + r * K * exp_minus_rT * cdf_neg_d2 - q * S * exp_minus_qT * cdf_neg_d1

    # Rho (per 1% interest rate change)
    rho_call = K * T * exp_minus_rT * cdf_d2
    rho_put = -K * T * exp_minus_rT * cdf_neg_d2

    return {
        "d1": round(d1, 4),
        "d2": round(d2, 4),
        "delta_call": round(delta_call, 4),
        "delta_put": round(delta_put, 4),
        "gamma": round(gamma, 6),
        "vega": round(vega / 100.0, 4),  # per 1% move in sigma
        "theta_call_daily": round(theta_call / 365.0, 4),
        "theta_call_annual": round(theta_call, 4),
        "rho_call": round(rho_call / 100.0, 4)  # per 1% move in r
    }
