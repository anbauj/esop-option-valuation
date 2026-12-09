# Technical Valuation Methodology & User Guide: Employee Stock Option (ESOP) & Financial Instrument Valuation Engine

**Document Standards Alignment**: US GAAP ASC 718 | IFRS 2 | Ind AS 102 (*Share-Based Payment*)  
**Practitioner Focus**: Valuation Services / Financial Valuation Advisory (Kroll / Duff & Phelps / Big 4 Standards)  
**Author**: Daksh Jain | B.Tech, Thapar Institute of Engineering & Technology (TIET)  

---

## 1. Executive Summary & Regulatory Framework

Under accounting standards such as **US GAAP ASC 718**, **IFRS 2**, and **Ind AS 102**, companies granting share-based compensation to employees must measure and recognize the **grant-date fair value** of the awards as an expense over the requisite service (vesting) period.

### Why Standard Black-Scholes Fails for ESOPs
Exchange-traded options (e.g., standard American/European equity options) are:
1. Freely transferable and liquid in public markets.
2. Subject to rational exercise strategies (exercised early only under specific dividend boundary conditions).
3. Free of vesting restrictions or employment forfeiture conditions.

In contrast, **Employee Stock Options (ESOPs)** possess unique non-market structural characteristics:
* **Vesting Lockup ($T_{vest}$)**: Employees cannot exercise before vesting conditions are fulfilled.
* **Pre-Vesting Forfeiture**: If an employee leaves the company prior to vesting, unvested options lapse with zero payout.
* **Non-Transferability & Risk Aversion**: Because employees cannot hedge or sell their options in secondary markets, their concentrated financial exposure leads to **suboptimal early exercise** once the stock reaches a threshold profit multiple ($M \times K$).
* **Post-Vesting Turnover**: If an employee terminates employment after vesting, they typically have a narrow window (e.g., 90 days) to exercise in-the-money options or forfeit them.

Consequently, regulatory bodies (SEC Staff Accounting Bulletins SAB 107/110) and premier valuation advisory practices (Kroll) favor **multinomial lattice models (Hull-White)** over plain-vanilla Black-Scholes because lattices explicitly capture path-dependent vesting, turnover, and employee exercise thresholds at each discrete state.

---

## 2. Mathematical Formulations & Engine Architecture

The valuation engine implements three distinct, cross-verifying quantitative methodologies:

```
+-----------------------------------------------------------------------------------+
|                        Quantitative Valuation Engine                              |
+-----------------------------------------------------------------------------------+
                               |
         +---------------------+---------------------+
         |                                           |
         v                                           v
[Closed-Form BSM Engine]                [Discrete Lattice Engine]
- Contractual Term                      - Hull-White (2004) Trinomial/Binomial
- SAB 107/110 Expected Life             - Vesting Boundary Mask
- Full Greeks Matrix                    - Suboptimal Exercise Barrier (M * K)
         |                                           |
         +---------------------+---------------------+
                               |
                               v
                 [Monte Carlo Verification]
                 - 50,000 Geometric Brownian Paths
                 - Realized Exercise Hazard Distribution
```

### A. Closed-Form Black-Scholes-Merton (Merton 1973 Continuous Dividend Model)
For a call option on a dividend-paying asset:

$$C_{BSM} = S e^{-q T} N(d_1) - K e^{-r T} N(d_2)$$

Where:
$$d_1 = \frac{\ln(S / K) + \left(r - q + \frac{1}{2}\sigma^2\right)T}{\sigma \sqrt{T}}, \quad d_2 = d_1 - \sigma \sqrt{T}$$

* $S$: Current spot price of the underlying equity
* $K$: Contractual exercise / strike price
* $T$: Contractual option life (years) or Expected Term ($T_{exp} = \frac{T_{vest} + T}{2}$ under SAB 107)
* $r$: Continuously compounded risk-free rate
* $\sigma$: Expected annualized volatility
* $q$: Continuous dividend yield
* $N(\cdot)$: Cumulative standard normal distribution function

#### Analytical First & Second-Order Greeks:
* **Delta ($\Delta$)**: $\frac{\partial C}{\partial S} = e^{-q T} N(d_1)$
* **Gamma ($\Gamma$)**: $\frac{\partial^2 C}{\partial S^2} = \frac{e^{-q T} N'(d_1)}{S \sigma \sqrt{T}}$
* **Vega ($\mathcal{V}$)**: $\frac{\partial C}{\partial \sigma} = S e^{-q T} N'(d_1) \sqrt{T}$
* **Theta ($\Theta$)**: $\frac{\partial C}{\partial t} = -\frac{S \sigma e^{-q T} N'(d_1)}{2 \sqrt{T}} - r K e^{-r T} N(d_2) + q S e^{-q T} N(d_1)$
* **Rho ($\rho$)**: $\frac{\partial C}{\partial r} = K T e^{-r T} N(d_2)$

---

### B. Hull-White Enhanced Binomial Lattice Model
The Cox-Ross-Rubinstein (CRR) framework is parameterized over $N$ discrete intervals $\Delta t = T / N$:

$$u = e^{\sigma \sqrt{\Delta t}}, \quad d = \frac{1}{u}, \quad p = \frac{e^{(r - q)\Delta t} - d}{u - d}, \quad \text{Discount Factor } df = e^{-r \Delta t}$$

At each node $(i, j)$ where $i \in [0, N]$ is the time step and $j \in [0, i]$ represents the number of up moves:
* Stock price: $S_{i, j} = S_0 \cdot u^j \cdot d^{i - j}$
* Intrinsic value: $I_{i, j} = \max(0, S_{i, j} - K)$
* Continuation value: $C_{i, j} = df \cdot \left[p \cdot V_{i+1, j+1} + (1 - p) \cdot V_{i+1, j}\right]$

#### ESOP Specific State Rules (Backward Induction):
1. **Pre-Vesting Period ($t_i = i \Delta t < T_{vest}$)**:
   * Legal lockup: Early exercise is prohibited ($V_{i, j} \neq I_{i, j}$).
   * Pre-vesting turnover: Unvested options forfeit if employee departs at annual rate $f_{pre}$:
     $$V_{i, j} = e^{-f_{pre} \Delta t} \cdot C_{i, j}$$
2. **Post-Vesting Period ($t_i \ge T_{vest}$)**:
   * **Suboptimal Early Exercise Multiple ($M$)**: If stock price hits the barrier $S_{i, j} \ge M \cdot K$, risk-averse employees immediately exercise:
     $$V_{i, j} = I_{i, j} \quad \text{if } S_{i, j} \ge M \cdot K$$
   * **Below Barrier ($S_{i, j} < M \cdot K$)**: Employees hold options, subject to background departure rate $f_{post}$:
     $$V_{i, j} = (1 - p_{exit}) \cdot \max(I_{i, j}, C_{i, j}) + p_{exit} \cdot I_{i, j}$$
     where $p_{exit} = 1 - e^{-f_{post} \Delta t}$.

---

### C. Monte Carlo Path Simulation Engine
Simulates 50,000 sample paths of Geometric Brownian Motion:

$$S_{t + \Delta t} = S_t \exp\left(\left(r - q - \frac{1}{2}\sigma^2\right)\Delta t + \sigma \sqrt{\Delta t} Z\right), \quad Z \sim \mathcal{N}(0, 1)$$

* Pre-vesting survival is evaluated using a Bernoulli trial with survival probability $P(S) = e^{-f_{pre} \cdot T_{vest}}$.
* Post-vesting steps are sequentially evaluated against the barrier $S_t \ge M \cdot K$. The earliest hit time $\tau$ records immediate exercise payoff discounted to $t=0$:
  $$\text{Payoff} = (S_\tau - K) e^{-r \tau}$$
* Evaluates empirical exercise distributions, standard error ($\text{SE} = \frac{s}{\sqrt{N_{sim}}}$), and confidence intervals.

---

## 3. Case Study: Benchmark Parameters & Valuation Findings

### Input Assumptions (Institutional Base Case):
| Parameter | Value | Economic Sourcing & Justification |
| :--- | :--- | :--- |
| **Spot Stock Price ($S$)** | \$100.00 | Latest round valuation or public trading close |
| **Exercise Strike Price ($K$)** | \$100.00 | At-the-money grant ($S / K = 1.00$) |
| **Contractual Life ($T$)** | 7.00 Years | Legal expiration term defined in ESOP Grant Letter |
| **Vesting Period ($T_{vest}$)** | 3.00 Years | 3-year cliff or graded service condition |
| **Expected Volatility ($\sigma$)** | 35.0% | Annualized peer group / historical 5-year volatility |
| **Risk-Free Rate ($r$)** | 6.50% | Sovereign benchmark yield matching expected option term |
| **Continuous Dividend Yield ($q$)** | 1.00% | Historical annual cash dividend payout rate |
| **Suboptimal Exercise Multiple ($M$)** | 2.00x | Empirical employee exercise trigger (\$200.00) |
| **Pre-Vesting Forfeiture Rate ($f_{pre}$)** | 3.00% p.a. | Historical annualized employee attrition pre-vesting |
| **Post-Vesting Turnover Rate ($f_{post}$)** | 2.00% p.a. | Post-vesting resignation frequency |

---

### Comparative Model Output:
| Valuation Methodology | Fair Value ($) | Variance vs Contractual | Method Characteristics & Accounting Status |
| :--- | :---: | :---: | :--- |
| **1. Contractual Black-Scholes** | **\$45.02** | Baseline (0.0%) | Unadjusted standard model; overstates liability |
| **2. Expected Term BSM (SEC SAB 107)** | **\$38.38** | **-14.7%** | Midpoint heuristic: $T_{exp} = (3.0 + 7.0)/2 = 5.0$ yrs |
| **3. Hull-White Lattice (Benchmark)** | **\$37.51** | **-16.7%** | **ASC 718 Preferred Standard**; dynamic path model |
| **4. Monte Carlo Simulation (50k paths)** | **\$37.77** | **-16.1%** | Numerical verification ($\text{SE} = \pm \$0.17$) |

> **Key Valuation Finding**: Standard Black-Scholes **overstates the fair value of employee options by 20.0%** (\$45.02 vs \$37.51) because it assumes options will be held across all 7 years without forfeiture or premature exercise. Applying the Hull-White Lattice provides an economically sound, auditable **\$7.51 per share discount** for corporate financial reporting.

---

### Empirical Path Distribution (Monte Carlo 50,000 Paths):
* **34.73%** Exercised early post-vesting (stock reached $2.0 \times K$).
* **12.59%** Held to contractual maturity and exercised in-the-money.
* **8.47%** Forfeited prior to vesting due to employee departures.
* **44.21%** Expired worthless (stock remained below strike at maturity).
* **Average Realized Option Life**: **5.88 Years** (significantly lower than the 7.0-year contractual term).

---

## 4. Sensitivity Analysis (Volatility vs. Exercise Multiple M)

Fair value matrix generated by Hull-White Lattice ($N=50$ steps):

| Volatility ($\sigma$) \ Hurdle ($M$) | 1.5x (\$150) | 1.8x (\$180) | 2.0x (\$200) | 2.2x (\$220) | 2.5x (\$250) | 3.0x (\$300) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **20.0%** | \$22.56 | \$24.89 | \$25.82 | \$26.38 | \$26.85 | \$27.14 |
| **25.0%** | \$26.97 | \$29.98 | \$31.25 | \$32.06 | \$32.81 | \$33.35 |
| **30.0%** | \$30.87 | \$34.50 | \$36.14 | \$37.26 | \$38.34 | \$39.26 |
| **35.0%** | \$34.33 | \$38.54 | \$40.54 | \$41.97 | \$43.40 | \$44.75 |
| **40.0%** | \$37.42 | \$42.19 | \$44.52 | \$46.26 | \$48.03 | \$49.85 |
| **45.0%** | \$40.21 | \$45.50 | \$48.16 | \$50.18 | \$52.31 | \$54.55 |
| **50.0%** | \$42.74 | \$48.51 | \$51.49 | \$53.80 | \$56.28 | \$58.94 |

---

## 5. User Guide & Execution Manual

### Prerequisites
* Python 3.9+ with `numpy`, `scipy`, `pandas`, `openpyxl`, and `matplotlib`.

### Running the Engine via CLI

#### 1. Run Base Case with Default Parameters:
```bash
python cli.py
```
This automatically computes all models, outputs ASCII summary tables to terminal, and generates:
* `reports/esop_valuation_model.xlsx`: Full multi-tab financial model.
* `reports/model_comparison_benchmark.png`: Bar chart comparing models.
* `reports/volatility_exercise_sensitivity.png`: 2D sensitivity multi-curve plot.
* `reports/monte_carlo_outcome_distribution.png`: Exercise outcome donut chart.

#### 2. Run with Custom Parameters:
```bash
python cli.py \
  --spot 120.0 \
  --strike 100.0 \
  --term 10.0 \
  --vesting 4.0 \
  --rate 0.07 \
  --vol 0.40 \
  --multiple 2.5 \
  --forfeiture 0.05 \
  --sims 100000 \
  --out "custom_reports"
```

#### CLI Parameter Reference:
* `--spot`, `-s`: Current stock price (default: `100.0`)
* `--strike`, `-k`: Exercise strike price (default: `100.0`)
* `--term`, `-t`: Contractual term in years (default: `7.0`)
* `--vesting`, `-v`: Vesting cliff in years (default: `3.0`)
* `--rate`, `-r`: Risk-free rate as decimal (e.g., `0.065` for 6.5%)
* `--vol`: Expected volatility as decimal (e.g., `0.35` for 35%)
* `--div`, `-q`: Annual dividend yield as decimal (default: `0.01`)
* `--multiple`, `-m`: Early exercise hurdle multiple $M$ (default: `2.0`)
* `--forfeiture`: Pre-vesting forfeiture rate (default: `0.03`)
* `--turnover`: Post-vesting turnover rate (default: `0.02`)
* `--steps`: Lattice time steps (default: `100`)
* `--sims`: Monte Carlo path iterations (default: `50000`)
* `--out`: Target output directory (default: `reports`)

---

## 6. How to Inspect the Excel Model (`esop_valuation_model.xlsx`)

The generated Excel workbook contains 3 audit-ready sheets:
1. **`Valuation Summary`**:
   * Top parameter assumption block formatted in standard corporate blue/gray.
   * Model comparison table highlighting the **Hull-White Fair Value (\$37.51)** with double-underlined accounting borders.
   * ASC 718 audit notes and parameter sources.
2. **`Sensitivity Analysis`**:
   * Ready-to-use $7 \times 6$ matrix cross-referencing volatility against early exercise multiples.
3. **`Option Greeks`**:
   * Analytical Delta, Gamma, Vega, Theta (daily/annual), and Rho with clear units and financial advisory interpretations.

---

## 7. How to Present This on Daksh Jain's Resume

Copy-paste this project directly into your resume under **Key Projects & Systems Engineering**:

```markdown
**Quantitative ESOP & Financial Instrument Valuation Engine** | *Python, Binomial Lattice, Monte Carlo, ASC 718*
* Architected an institutional-grade valuation engine evaluating Employee Stock Options (ESOPs) under US GAAP ASC 718, IFRS 2, and Ind AS 102 regulatory standards.
* Implemented a Hull-White Binomial Lattice capturing vesting barriers, pre-vesting forfeiture rates (3% p.a.), and suboptimal early exercise multiples (2.0x strike), demonstrating a 16.7% fair value haircut versus standard Black-Scholes.
* Built a 50,000-path Monte Carlo simulation engine validating lattice convergence (within ±$0.26) and mapping empirical option exercise and forfeiture probability distributions.
* Automated multi-tab audit-ready Excel models and 2D volatility sensitivity matrices via openpyxl and Matplotlib for financial reporting advisory engagements.
```
