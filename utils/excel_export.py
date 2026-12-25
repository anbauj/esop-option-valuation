"""
Excel Export Utility for ESOP & Option Valuation.
Creates a formatted workbook with the inputs, the model comparison and a sensitivity table.
"""

import os
from typing import Dict, Any
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def export_valuation_to_excel(
    inputs: Dict[str, Any],
    bsm_results: Dict[str, Any],
    lattice_results: Dict[str, Any],
    mc_results: Dict[str, Any],
    greeks: Dict[str, Any],
    sensitivity_data: Dict[str, Any],
    output_path: str = "esop_valuation_model.xlsx"
) -> str:
    """
    Exports full valuation package into a multi-tab formatted Excel model.
    """
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # Styles
    navy_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    accent_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    highlight_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    gray_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

    font_title = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    font_section = Font(name="Calibri", size=12, bold=True, color="1F4E78")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=11, bold=True)
    font_regular = Font(name="Calibri", size=11)
    font_small = Font(name="Calibri", size=9, italic=True, color="595959")

    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    double_bottom_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='double', color='000000')
    )

    # ==========================================
    # SHEET 1: Executive Summary & Model Outputs
    # ==========================================
    ws1 = wb.create_sheet(title="Valuation Summary")
    ws1.views.sheetView[0].showGridLines = True

    # Title Banner
    ws1.merge_cells("A1:G2")
    ws1["A1"] = "EMPLOYEE STOCK OPTION (ESOP) VALUATION ENGINE"
    ws1["A1"].font = font_title
    ws1["A1"].fill = navy_fill
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("A3:G3")
    ws1["A3"] = "Independent personal project, for learning. Method: grant-date fair value as in IFRS 2, Ind AS 102 and ASC 718. Not accounting advice."
    ws1["A3"].font = font_small
    ws1["A3"].alignment = Alignment(horizontal="center", vertical="center")

    # Inputs Table
    ws1["A5"] = "1. VALUATION PARAMETERS & ASSUMPTIONS"
    ws1["A5"].font = font_section

    input_rows = [
        ("Underlying Stock Price (Spot)", inputs["S"], "$#,##0.00", "Current market price or fair market value per share"),
        ("Exercise / Strike Price", inputs["K"], "$#,##0.00", "Contractual strike price granted to employee"),
        ("Contractual Option Life", inputs["T"], "0.00\" Years\"", "Legal term until expiration"),
        ("Vesting Period (Cliff)", inputs["vesting_years"], "0.00\" Years\"", "Lockup period before employee can exercise"),
        ("Expected Asset Volatility (sigma)", inputs["sigma"], "0.0%", "Annualized historical or implied volatility"),
        ("Risk-Free Interest Rate (r)", inputs["r"], "0.00%", "Continuously compounded yield of sovereign bond"),
        ("Dividend Yield (q)", inputs["q"], "0.00%", "Expected annual dividend distribution rate"),
        ("Suboptimal Early Exercise Multiple (M)", inputs["early_exercise_multiple"], "0.00\"x Strike\"", "Hull-White factor: exercise threshold upon vesting"),
        ("Pre-Vesting Forfeiture Rate", inputs["pre_vesting_forfeiture_rate"], "0.00%", "Annualized voluntary/involuntary turnover pre-vesting"),
        ("Post-Vesting Turnover Rate", inputs["post_vesting_turnover_rate"], "0.00%", "Annual employee exit rate after vesting"),
    ]

    ws1["A6"] = "Parameter Name"
    ws1["B6"] = "Value"
    ws1["C6"] = "Technical Description & Source"
    for col in ["A", "B", "C"]:
        ws1[f"{col}6"].font = font_header
        ws1[f"{col}6"].fill = header_fill
        ws1[f"{col}6"].alignment = Alignment(horizontal="center")

    curr_row = 7
    for name, val, num_fmt, desc in input_rows:
        ws1[f"A{curr_row}"] = name
        ws1[f"B{curr_row}"] = val
        ws1[f"C{curr_row}"] = desc
        ws1[f"A{curr_row}"].font = font_bold
        ws1[f"B{curr_row}"].font = font_regular
        ws1[f"C{curr_row}"].font = font_regular
        ws1[f"B{curr_row}"].number_format = num_fmt
        ws1[f"B{curr_row}"].alignment = Alignment(horizontal="right")
        ws1[f"A{curr_row}"].border = thin_border
        ws1[f"B{curr_row}"].border = thin_border
        ws1[f"C{curr_row}"].border = thin_border
        curr_row += 1

    # Comparative Results Table
    curr_row += 1
    ws1[f"A{curr_row}"] = "2. FAIR VALUE MODEL COMPARISON"
    ws1[f"A{curr_row}"].font = font_section
    curr_row += 1

    ws1[f"A{curr_row}"] = "Valuation Methodology"
    ws1[f"B{curr_row}"] = "Fair Value ($)"
    ws1[f"C{curr_row}"] = "Difference to Black-Scholes (full life)"
    ws1[f"D{curr_row}"] = "Comments"
    for col in ["A", "B", "C", "D"]:
        ws1[f"{col}{curr_row}"].font = font_header
        ws1[f"{col}{curr_row}"].fill = header_fill
        ws1[f"{col}{curr_row}"].alignment = Alignment(horizontal="center")

    curr_row += 1
    bsm_contractual = bsm_results["contractual_bsm"]
    comp_rows = [
        ("Black-Scholes (Contractual Life)", bsm_contractual, 0.0, "Overstates value: ignores early exercise"),
        ("Black-Scholes (Expected Term SAB 107/110)", bsm_results["expected_life_bsm"], 
         (bsm_results["expected_life_bsm"] - bsm_contractual) / bsm_contractual, "Simplified SEC method (midpoint of vesting & term)"),
        ("Hull-White Enhanced Binomial Lattice", lattice_results["fair_value"], 
         (lattice_results["fair_value"] - bsm_contractual) / bsm_contractual, "Fair value of an option that vests: models vesting, the M*K level and leaving after vesting"),
        (f"Monte Carlo Simulation ({mc_results['num_simulations']:,} paths)", mc_results["fair_value"], 
         (mc_results["fair_value"] - bsm_contractual) / bsm_contractual, f"Check of the lattice with the same rules (standard error: ±${mc_results['standard_error']:.2f})"),
        ("Expected cost per option granted", lattice_results["expected_cost_per_grant"],
         (lattice_results["expected_cost_per_grant"] - bsm_contractual) / bsm_contractual,
         f"Fair value x {lattice_results['vesting_probability']:.1%} expected to vest. Not a fair value")
    ]

    for meth, val, disc, comm in comp_rows:
        is_highlight = "Hull-White" in meth
        fill_to_use = highlight_fill if is_highlight else (accent_fill if "Expected" in meth else gray_fill)
        
        ws1[f"A{curr_row}"] = meth
        ws1[f"B{curr_row}"] = val
        ws1[f"C{curr_row}"] = disc
        ws1[f"D{curr_row}"] = comm

        ws1[f"A{curr_row}"].font = font_bold if is_highlight else font_regular
        ws1[f"B{curr_row}"].font = font_bold if is_highlight else font_regular
        ws1[f"C{curr_row}"].font = font_regular
        ws1[f"D{curr_row}"].font = font_regular

        ws1[f"A{curr_row}"].fill = fill_to_use
        ws1[f"B{curr_row}"].fill = fill_to_use
        ws1[f"C{curr_row}"].fill = fill_to_use
        ws1[f"D{curr_row}"].fill = fill_to_use

        ws1[f"B{curr_row}"].number_format = "$#,##0.00"
        ws1[f"C{curr_row}"].number_format = "0.0%"
        ws1[f"B{curr_row}"].alignment = Alignment(horizontal="right")
        ws1[f"C{curr_row}"].alignment = Alignment(horizontal="right")

        border = double_bottom_border if is_highlight else thin_border
        for col in ["A", "B", "C", "D"]:
            ws1[f"{col}{curr_row}"].border = border
        curr_row += 1

    # Key Takeaways Box
    curr_row += 1
    ws1[f"A{curr_row}"] = "Note: leaving before vesting does not lower the fair value. IFRS 2 (para. 19), Ind AS 102 and ASC 718 adjust the number of options that are expected to vest instead."
    ws1[f"A{curr_row}"].font = font_small

    # ==========================================
    # SHEET 2: Sensitivity Analysis
    # ==========================================
    ws2 = wb.create_sheet(title="Sensitivity Analysis")
    ws2.views.sheetView[0].showGridLines = True

    ws2.merge_cells("A1:G1")
    ws2["A1"] = "ESOP FAIR VALUE SENSITIVITY MATRIX (HULL-WHITE LATTICE)"
    ws2["A1"].font = font_title
    ws2["A1"].fill = navy_fill
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws2["A3"] = "Fair value of an option that vests: volatility (rows) and early-exercise multiple M (columns)"
    ws2["A3"].font = font_section

    multiples = sensitivity_data["multiples"]
    vols = sensitivity_data["volatilities"]
    matrix = sensitivity_data["matrix"]

    # Header Row (Multiples)
    ws2["A5"] = "Volatility (sigma) \\ Multiple (M)"
    ws2["A5"].font = font_header
    ws2["A5"].fill = header_fill
    ws2["A5"].alignment = Alignment(horizontal="center")

    for col_idx, m_val in enumerate(multiples, start=2):
        col_letter = get_column_letter(col_idx)
        cell = ws2[f"{col_letter}5"]
        cell.value = f"{m_val:.1f}x Strike"
        cell.font = font_header
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Data Rows
    for row_idx, vol in enumerate(vols, start=6):
        ws2[f"A{row_idx}"] = vol
        ws2[f"A{row_idx}"].font = font_bold
        ws2[f"A{row_idx}"].number_format = "0.0%"
        ws2[f"A{row_idx}"].fill = accent_fill
        ws2[f"A{row_idx}"].alignment = Alignment(horizontal="center")

        for col_idx, m_val in enumerate(multiples, start=2):
            col_letter = get_column_letter(col_idx)
            val = matrix[row_idx - 6][col_idx - 2]
            cell = ws2[f"{col_letter}{row_idx}"]
            cell.value = val
            cell.font = font_regular
            cell.number_format = "$#,##0.00"
            cell.alignment = Alignment(horizontal="right")
            cell.border = thin_border

    # ==========================================
    # SHEET 3: Greeks & Risk Sensitivities
    # ==========================================
    ws3 = wb.create_sheet(title="Option Greeks")
    ws3.views.sheetView[0].showGridLines = True

    ws3.merge_cells("A1:E1")
    ws3["A1"] = "ANALYTICAL GREEKS & FIRST/SECOND-ORDER RISK MEASURES"
    ws3["A1"].font = font_title
    ws3["A1"].fill = navy_fill
    ws3["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws3["A3"] = "Greek Measure"
    ws3["B3"] = "Value"
    ws3["C3"] = "Unit / Scale"
    ws3["D3"] = "Meaning"
    for col in ["A", "B", "C", "D"]:
        ws3[f"{col}3"].font = font_header
        ws3[f"{col}3"].fill = header_fill
        ws3[f"{col}3"].alignment = Alignment(horizontal="center")

    greek_rows = [
        ("Delta (Call)", greeks["delta_call"], "dV / dS", "Option value change per $1 increase in stock price"),
        ("Gamma", greeks["gamma"], "d²V / dS²", "Rate of change in Delta per $1 stock move (curvature)"),
        ("Vega", greeks["vega"], "$ / +1% vol", "Option price sensitivity to a 100 bps shift in implied volatility"),
        ("Theta (Daily)", greeks["theta_call_daily"], "$ / day", "Daily time decay erosion holding underlying constant"),
        ("Theta (Annual)", greeks["theta_call_annual"], "$ / year", "Annualized time decay rate"),
        ("Rho", greeks["rho_call"], "$ / +1% rate", "Sensitivity to a 100 bps change in risk-free interest rates"),
        ("Cumulative d1", greeks["d1"], "Norm Std Dev", "Risk-neutral moneyness measure"),
        ("Cumulative d2", greeks["d2"], "Norm Std Dev", "Risk-neutral probability of finishing in-the-money")
    ]

    for idx, (name, val, unit, interp) in enumerate(greek_rows, start=4):
        ws3[f"A{idx}"] = name
        ws3[f"B{idx}"] = val
        ws3[f"C{idx}"] = unit
        ws3[f"D{idx}"] = interp
        ws3[f"A{idx}"].font = font_bold
        ws3[f"B{idx}"].font = font_regular
        ws3[f"C{idx}"].font = font_regular
        ws3[f"D{idx}"].font = font_regular
        ws3[f"B{idx}"].alignment = Alignment(horizontal="right")
        for col in ["A", "B", "C", "D"]:
            ws3[f"{col}{idx}"].border = thin_border

    # Auto-adjust column widths
    for ws in [ws1, ws2, ws3]:
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                # ignore merged title cells for width calculation
                if cell.row in [1, 2]:
                    continue
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    wb.save(output_path)
    return os.path.abspath(output_path)
