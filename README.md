# Quantitative ESOP & Financial Instrument Valuation Engine

> **Independent personal project.** Built on my own initiative as a student. It was not commissioned by, done for, affiliated with or endorsed by any company or organisation named here. Company data is from public sources or is synthetic.
> Follows the fair-value methodology of **US GAAP ASC 718**, **IFRS 2** and **Ind AS 102** (share-based payments). Educational project.  
> **Live interactive site:** https://anbauj.github.io/esop-option-valuation/

<!-- hero -->
<img src="docs/img/model_comparison_benchmark.png" alt="Fair value under Black-Scholes, SAB 107, the Hull-White lattice and Monte Carlo" width="760">

*Fair value under Black-Scholes, SAB 107, the Hull-White lattice and Monte Carlo.*

---

## Overview

Valuation of **Employee Stock Options (ESOPs)** and exotic financial instruments requires modeling unique economic realities that standard Black-Scholes cannot capture: **vesting lockups, employee forfeiture rates, and suboptimal early exercise behavior**.

This repository implements a quantitative valuation suite comparing:
1. **Black-Scholes-Merton (BSM)** (Contractual Term)
2. **Simplified Expected Term BSM** (SEC Staff Accounting Bulletin SAB 107/110)
3. **Hull-White Enhanced Binomial Lattice** (The ASC 718 Institutional Standard)
4. **Monte Carlo Path Simulation** (50,000 Geometric Brownian Motion paths)

It automatically produces:
* **Interactive CLI execution** with real-time analytics.
* **Audit-ready Excel Financial Model** (`esop_valuation_model.xlsx`) with formatted assumption tables, comparative outputs, and 2D sensitivity grids.
* **Publication-Quality Visual Charts** (Model comparisons, Volatility sensitivity surfaces, and Monte Carlo outcome distributions).
* **Comprehensive Technical Valuation Documentation** (`docs/VALUATION_METHODOLOGY_AND_GUIDE.md`).

---

## Key Results (Base Case Benchmark: Spot = $100, Strike = $100, 7-Yr Term, 3-Yr Vesting)

| Valuation Methodology | Fair Value ($) | Variance vs Contractual | Status under ASC 718 |
| :--- | :---: | :---: | :--- |
| **Black-Scholes (Contractual Life)** | **$45.02** | Baseline (0.0%) | Unadjusted standard model (overstates fair value) |
| **Black-Scholes (Expected Term SAB 107)** | **$38.38** | -14.7% | SEC simplified heuristic |
| **Hull-White Binomial Lattice** | **$37.51** | **-16.7%** | Behaviour-aware lattice (Hull–White 2004) |
| **Monte Carlo Simulation (50,000 paths)** | **$37.77** | -16.1% | Numerical verification (Std Error: ±$0.17) |

---

## Visual Analytics & Sensitivity Surfaces

### 1. Model Comparison Benchmark (BSM vs. Hull-White Lattice vs. 50k Monte Carlo)
![Model Comparison Benchmark](reports/model_comparison_benchmark.png)

### 2. Volatility & Early-Exercise Multiple Sensitivity Surface
![Volatility and Exercise Sensitivity](reports/volatility_exercise_sensitivity.png)

### 3. 50,000-Path Geometric Brownian Motion (GBM) Outcome Distribution
![Monte Carlo Outcome Distribution](reports/monte_carlo_outcome_distribution.png)

---

## Quickstart

### 1. Installation
```bash
pip install numpy scipy pandas openpyxl matplotlib
```

### 2. Run Valuation Engine
```bash
python cli.py
```

### 3. Run Custom Scenarios
```bash
python cli.py --spot 100 --strike 100 --term 10 --vesting 3 --vol 0.40 --multiple 2.2 --forfeiture 0.04
```

---

## Project Structure
```
esop-option-valuation/
│
├── models/
│   ├── black_scholes.py        # Closed-form BSM with continuous dividend & Greeks
│   ├── binomial_lattice.py     # Hull-White (2004) lattice with vesting & exercise barrier
│   └── monte_carlo.py          # 50,000 path simulation with hazard-rate survival
│
├── utils/
│   ├── excel_export.py         # OpenPyXL audit-ready workbook generator
│   └── charting.py             # Matplotlib visual reporting charts
│
├── reports/
│   ├── esop_valuation_model.xlsx
│   ├── model_comparison_benchmark.png
│   ├── volatility_exercise_sensitivity.png
│   └── monte_carlo_outcome_distribution.png
│
├── docs/
│   └── VALUATION_METHODOLOGY_AND_GUIDE.md   # Complete regulatory & mathematical manual
│
├── cli.py                      # Main entrypoint and CLI runner
└── README.md
```

---

## Author
**Daksh Jain**  
B.Tech Biomedical Engineering | Thapar Institute of Engineering & Technology (TIET)  
*Focus*: Financial Valuations, Process Automation & Systems Modeling
