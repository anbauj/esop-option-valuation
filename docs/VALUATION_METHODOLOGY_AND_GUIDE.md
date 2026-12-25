# Technical Valuation Methodology & User Guide: Employee Stock Option (ESOP) & Financial Instrument Valuation Engine

**Document Standards Alignment**: US GAAP ASC 718 | IFRS 2 | Ind AS 102 (*Share-Based Payment*)  
**Independent personal project**, built for learning. Not commissioned by, done for, affiliated with or endorsed by any company or organisation. Not accounting advice.  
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

A **lattice model (Hull-White)** can include vesting, turnover and the employees' exercise level at every step, which plain Black-Scholes cannot. The accounting standards do not prescribe one particular model.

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
- Contractual Term                      - Hull-White (2004) Binomial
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
   * The value is the continuation value:
     $$V_{i, j} = C_{i, j}$$
   * Pre-vesting turnover at annual rate $f_{pre}$ is **not** part of the fair value. Under IFRS 2 (paragraph 19), Ind AS 102 and ASC 718 it changes the number of options expected to vest:
     $$\text{Expected cost per option granted} = V_{0,0} \cdot e^{-f_{pre} T_{vest}}$$
2. **Post-Vesting Period ($t_i \ge T_{vest}$)**:
   * **Suboptimal Early Exercise Multiple ($M$)**: If stock price hits the barrier $S_{i, j} \ge M \cdot K$, risk-averse employees immediately exercise:
     $$V_{i, j} = I_{i, j} \quad \text{if } S_{i, j} \ge M \cdot K$$
   * **Below Barrier ($S_{i, j} < M \cdot K$)**: Employees hold options, subject to background departure rate $f_{post}$:
     $$V_{i, j} = (1 - p_{exit}) \cdot \max(I_{i, j}, C_{i, j}) + p_{exit} \cdot I_{i, j}$$
     where $p_{exit} = 1 - e^{-f_{post} \Delta t}$.

**Choosing the number of steps:** if $M \cdot K$ falls between two tree prices, the rule acts at the higher one and the value is too high. The number of steps is therefore chosen so that a tree price lands on $M \cdot K$ and a step ends close to the vesting date (`aligned_steps`).

---

### C. Monte Carlo Path Simulation Engine
Simulates 50,000 sample paths of Geometric Brownian Motion:

$$S_{t + \Delta t} = S_t \exp\left(\left(r - q - \frac{1}{2}\sigma^2\right)\Delta t + \sigma \sqrt{\Delta t} Z\right), \quad Z \sim \mathcal{N}(0, 1)$$

* Pre-vesting survival is evaluated using a Bernoulli trial with survival probability $P(S) = e^{-f_{pre} \cdot T_{vest}}$. It affects the outcome shares and the cost per option granted, not the fair value.
* After vesting, employees leave with probability $p_{exit}$ per step, exactly as in the lattice.
* The price is only checked 252 times, so the exercise level is lowered by the factor $e^{-0.5826 \sigma \sqrt{\Delta t}}$ to correct for touches between two checks (Broadie, Glasserman and Kou, 1997).
* Post-vesting steps are sequentially evaluated against the barrier $S_t \ge M \cdot K$. The earliest hit time $\tau$ records immediate exercise payoff discounted to $t=0$:
  $$\text{Payoff} = (S_\tau - K) e^{-r \tau}$$
* Evaluates empirical exercise distributions, standard error ($\text{SE} = \frac{s}{\sqrt{N_{sim}}}$), and confidence intervals.

---

## 3. Case Study: Benchmark Parameters & Valuation Findings

### Input Assumptions (Illustrative Base Case):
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
| Valuation Methodology | Fair Value ($) | Variance vs Contractual | Comment |
| :--- | :---: | :---: | :--- |
| **1. Contractual Black-Scholes** | **\$45.02** | Baseline (0.0%) | Unadjusted standard model; overstates liability |
| **2. Expected Term BSM (SEC SAB 107)** | **\$38.38** | **-14.7%** | Midpoint heuristic: $T_{exp} = (3.0 + 7.0)/2 = 5.0$ yrs |
| **3. Hull-White Lattice** | **\$40.63** | **-9.7%** | Fair value of an option that vests |
| **4. Monte Carlo Simulation (50k paths)** | **\$40.55** | **-9.9%** | Check with the same rules ($\text{SE} = \pm \$0.26$) |

> **Key finding**: Black-Scholes over the full 7 years overstates the fair value by **\$4.39, or 10.8%** (\$45.02 vs \$40.63), because it assumes that nobody exercises early. With 91.4% of the options expected to vest, the average cost per option granted is \$40.63 × 91.4% = **\$37.13**.
>
> An earlier version of this guide gave \$37.51 as the fair value and ±\$0.17 as the simulation error. Both were wrong; the [study report](../reports/ESOP_Valuation_Report.pdf) explains why.

---

### Simulated Outcomes (Monte Carlo, 50,000 Paths; risk-neutral shares, not a forecast):
* **35.74%** Exercised early post-vesting (stock reached $2.0 \times K$).
* **1.39%** Left after vesting and exercised.
* **3.53%** Left after vesting with a worthless option.
* **10.62%** Held to contractual maturity and exercised in-the-money.
* **8.47%** Forfeited prior to vesting due to employee departures.
* **40.25%** Expired worthless (stock remained below strike at maturity).
* **Average Realized Option Life**: **5.70 Years** for options that vest (contractual term: 7 years).

---

## 4. Sensitivity Analysis (Volatility vs. Exercise Multiple M)

Fair value of an option that vests, from the Hull-White lattice (`python cli.py` writes the same table to the workbook):

| Volatility ($\sigma$) \ Hurdle ($M$) | 1.5x (\$150) | 1.8x (\$180) | 2.0x (\$200) | 2.2x (\$220) | 2.5x (\$250) | 3.0x (\$300) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **20.0%** | \$28.85 | \$31.37 | \$32.44 | \$33.18 | \$33.87 | \$34.40 |
| **25.0%** | \$31.47 | \$33.93 | \$34.96 | \$35.74 | \$36.52 | \$37.24 |
| **30.0%** | \$34.21 | \$36.67 | \$37.77 | \$38.58 | \$39.41 | \$40.22 |
| **35.0%** | \$37.01 | \$39.52 | \$40.63 | \$41.46 | \$42.38 | \$43.32 |
| **40.0%** | \$39.79 | \$42.31 | \$43.47 | \$44.38 | \$45.36 | \$46.39 |
| **45.0%** | \$42.50 | \$45.07 | \$46.26 | \$47.20 | \$48.27 | \$49.36 |
| **50.0%** | \$45.17 | \$47.75 | \$48.94 | \$49.97 | \$51.03 | \$52.29 |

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
* `reports/monte_carlo_outcome_distribution.png`: Bar chart of the simulated outcomes.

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
* `--steps`: Minimum lattice steps, adjusted so that a tree price lands on $M \cdot K$ (default: `300`)
* `--sims`: Monte Carlo path iterations (default: `50000`)
* `--out`: Target output directory (default: `reports`)

---

## 6. How to Inspect the Excel Model (`esop_valuation_model.xlsx`)

The generated Excel workbook contains 3 sheets:
1. **`Valuation Summary`**:
   * Top parameter assumption block formatted in standard corporate blue/gray.
   * Model comparison table highlighting the **Hull-White Fair Value (\$40.63)** with double-underlined accounting borders.
   * Expected cost per option granted, and a note on the accounting rule.
2. **`Sensitivity Analysis`**:
   * Ready-to-use $7 \times 6$ matrix cross-referencing volatility against early exercise multiples.
3. **`Option Greeks`**:
   * Analytical Delta, Gamma, Vega, Theta (daily/annual), and Rho with units and a short explanation.

---

## 7. How to Present This on Daksh Jain's Resume

Copy-paste this project directly into your resume under **Key Projects & Systems Engineering**:

```markdown
**Quantitative ESOP & Financial Instrument Valuation Engine** | *Python, Binomial Lattice, Monte Carlo, ASC 718*
* Independent personal project: built a Python model that values Employee Stock Options (ESOPs) following the grant-date fair value approach of IFRS 2, Ind AS 102 and ASC 718.
* Implemented a Hull-White Binomial Lattice with vesting, early exercise at 2.0x the strike and employee turnover; fair value 9.7% below standard Black-Scholes (\$40.63 vs \$45.02).
* Built a 50,000-path Monte Carlo simulation engine with the same rules as an independent check (\$40.55 ± \$0.26).
* Automated a multi-tab Excel workbook, a volatility sensitivity table and charts with openpyxl and Matplotlib.
```
