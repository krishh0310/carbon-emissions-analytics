from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf" / "carbonscope_datasets_models_metrics_report.pdf"
METRICS = ROOT / "results" / "tables" / "metrics.csv"
STATE_REGISTRY = ROOT / "results" / "model_registry.json"
SECTOR_REGISTRY = ROOT / "results" / "sector_registry.json"

NAVY = colors.HexColor("#123047")
BLUE = colors.HexColor("#1976A3")
TEAL = colors.HexColor("#16877A")
GREEN = colors.HexColor("#3C9566")
PALE = colors.HexColor("#EAF4F7")
LIGHT = colors.HexColor("#F5F8FA")
MID = colors.HexColor("#D5E2E8")
INK = colors.HexColor("#1D2935")
MUTED = colors.HexColor("#5C6B76")
ORANGE = colors.HexColor("#E58D3D")


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleBig", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=26,
                          leading=31, textColor=colors.white, alignment=TA_LEFT, spaceAfter=8))
styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"], fontName="Helvetica", fontSize=11,
                          leading=16, textColor=colors.HexColor("#DDECF3")))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=18,
                          leading=22, textColor=NAVY, spaceBefore=2, spaceAfter=9))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5,
                          leading=16, textColor=BLUE, spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle(name="BodyX", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.8,
                          leading=12.3, textColor=INK, spaceAfter=5))
styles.add(ParagraphStyle(name="SmallX", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.1,
                          leading=9.5, textColor=INK))
styles.add(ParagraphStyle(name="TinyX", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.2,
                          leading=7.7, textColor=INK))
styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9,
                          leading=13, textColor=NAVY, backColor=PALE, borderPadding=8, spaceBefore=5, spaceAfter=7))
styles.add(ParagraphStyle(name="Caption", parent=styles["BodyText"], fontName="Helvetica-Oblique", fontSize=7,
                          leading=9, textColor=MUTED, alignment=TA_CENTER, spaceAfter=7))
styles.add(ParagraphStyle(name="TOC", parent=styles["BodyText"], fontName="Helvetica", fontSize=10,
                          leading=15, textColor=INK, leftIndent=8))


def P(text: str, style: str = "BodyX") -> Paragraph:
    return Paragraph(text, styles[style])


def footer(canvas, doc):
    canvas.saveState()
    width, _ = doc.pagesize
    canvas.setStrokeColor(MID)
    canvas.line(doc.leftMargin, 13 * mm, width - doc.rightMargin, 13 * mm)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 8.5 * mm, "CarbonScope India - Technical Project Report")
    canvas.drawRightString(width - doc.rightMargin, 8.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


class ReportDoc(BaseDocTemplate):
    def __init__(self, filename: str):
        super().__init__(filename, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                         topMargin=17 * mm, bottomMargin=18 * mm, title="CarbonScope India: Datasets, Models and Metrics",
                         author="CarbonScope India")
        portrait_frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="portrait")
        self.addPageTemplates(PageTemplate(id="main", frames=portrait_frame, onPage=footer))


def table(data, widths, header=True, font=7.2, aligns=None, repeat=1):
    cooked = []
    for r, row in enumerate(data):
        cooked.append([P(str(x), "TinyX" if font < 7 else "SmallX") for x in row])
    t = Table(cooked, colWidths=widths, repeatRows=repeat if header else 0, hAlign="LEFT")
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("GRID", (0, 0), (-1, -1), 0.35, MID),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT]),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                 ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    if aligns:
        for col, align in aligns.items():
            cmds.append(("ALIGN", (col, 1 if header else 0), (col, -1), align))
    t.setStyle(TableStyle(cmds))
    return t


def title_page():
    hero = Table([[P("CARBONSCOPE INDIA", "TitleBig"), ""],
                  [P("Datasets, forecasting models, evaluation metrics and current results", "Subtitle"), ""]],
                 colWidths=[155 * mm, 20 * mm], rowHeights=[35 * mm, 30 * mm])
    hero.setStyle(TableStyle([
        ("SPAN", (0, 0), (1, 0)), ("SPAN", (0, 1), (1, 1)),
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12 * mm),
    ]))
    cards = table([
        ["DATA COVERAGE", "FORECAST TARGETS", "MODEL FAMILIES"],
        ["36 states/UTs\n64 cities\n1990-2024 training history",
         "State CO2\nState-sector CO2e\n2025-2029 forecasts",
         "Baselines, statistical, tree-based, recurrent, attention and probabilistic models"],
    ], [58 * mm, 58 * mm, 59 * mm])
    return [Spacer(1, 18 * mm), hero, Spacer(1, 18 * mm), cards, Spacer(1, 20 * mm),
            P("Purpose", "H1x"),
            P("This report consolidates the complete technical explanation of the CarbonScope India data pipeline, "
              "forecasting models, evaluation metrics and current test results. It is written for project review, "
              "presentation preparation and viva examination."),
            Spacer(1, 18 * mm), P("Prepared from the current processed datasets and saved model registries.", "Caption"),
            PageBreak()]


def metric_chart(state_all: pd.DataFrame):
    order = ["lightgbm", "seq2seq_attn", "deepar", "arima", "naive", "lstm", "tft"]
    vals = []
    for model in order:
        q = state_all[state_all.model == model].set_index("horizon")
        vals.append([float(q.loc[h, "mase"]) for h in [1, 3, 5]])
    d = Drawing(490, 210)
    chart = VerticalBarChart()
    chart.x = 42
    chart.y = 35
    chart.height = 145
    chart.width = 425
    chart.data = list(map(list, zip(*vals)))
    chart.categoryAxis.categoryNames = [x.replace("seq2seq_attn", "Seq2Seq").replace("lightgbm", "LGBM").title() for x in order]
    chart.categoryAxis.labels.fontName = "Helvetica"
    chart.categoryAxis.labels.fontSize = 6.5
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 7
    chart.valueAxis.valueStep = 1
    chart.valueAxis.labels.fontSize = 6.5
    chart.bars[0].fillColor = BLUE
    chart.bars[1].fillColor = TEAL
    chart.bars[2].fillColor = ORANGE
    chart.barSpacing = 1
    chart.groupSpacing = 5
    d.add(chart)
    d.add(String(210, 195, "State test MASE by forecast horizon", fontName="Helvetica-Bold", fontSize=10,
                 fillColor=NAVY, textAnchor="middle"))
    d.add(String(350, 190, "H1", fontSize=7, fillColor=BLUE))
    d.add(String(380, 190, "H3", fontSize=7, fillColor=TEAL))
    d.add(String(410, 190, "H5", fontSize=7, fillColor=ORANGE))
    return d


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    metrics = pd.read_csv(METRICS)
    state_registry = json.loads(STATE_REGISTRY.read_text())
    sector_registry = json.loads(SECTOR_REGISTRY.read_text())
    state = metrics[(metrics.level == "state") & (metrics.state_code == "ALL") &
                    (metrics.sector == "TOTAL") & (metrics.split == "test")]
    state = state[state.horizon.isin([1, 3, 5])].copy()
    sector = metrics[(metrics.level == "state_sector") & (metrics.state_code == "ALL") &
                     (metrics.sector == "ALL") & (metrics.split == "test")]
    sector = sector[sector.horizon.isin([1, 3, 5])].copy()

    story = []
    story += title_page()
    story += [P("Contents", "H1x")]
    for x in ["1. Executive summary", "2. Prediction tasks and data structure", "3. Data sources and purpose",
              "4. Data preparation and quality controls", "5. Forecasting design", "6. Models and why they are used",
              "7. Evaluation metrics", "8. State-level results", "9. State-sector results",
              "10. Interpretation, limitations and conclusions", "Appendix A. Model configuration",
              "Appendix B. Reporting guidance"]:
        story.append(P(x, "TOC"))
    story += [Spacer(1, 8 * mm), P("Report scope", "H2x"),
              P(f"The current metrics file contains <b>{len(metrics):,}</b> rows across "
                f"{metrics.model.nunique()} model names, five forecast horizons, three data splits, "
                "state totals and state-sector series."), PageBreak()]

    story += [P("1. Executive summary", "H1x"),
              P("CarbonScope India forecasts annual greenhouse-gas emissions for all 28 states and 8 union "
                "territories. The system combines spatially downscaled EDGAR emissions with electricity, economy, "
                "population, weather, fuel-sales and policy variables."),
              P("Two related prediction systems are maintained: a state-total CO2 model and a more detailed "
                "state-sector CO2e model. The sector system covers seven sectors and supplies the more stable, "
                "reconciled forecasts used by the State Explorer."),
              P("Current headline results", "H2x"),
              table([
                  ["Task", "Best horizon", "Model", "MAE", "MAPE", "sMAPE", "R-squared", "MASE"],
                  ["State CO2", "1 year", "LightGBM", "3.70 Mt", "5.90%", "5.67%", "0.9923", "1.72"],
                  ["State CO2", "3 years", "Seq2Seq-Attention", "7.10 Mt", "10.96%", "11.77%", "0.9754", "3.32"],
                  ["State CO2", "5 years", "Seq2Seq-Attention", "6.77 Mt", "10.34%", "9.92%", "0.9774", "3.08"],
                  ["State-sector CO2e", "1 year", "LightGBM", "0.75 Mt", "4.66%", "4.50%", "0.9932", "1.31"],
                  ["State-sector CO2e", "3 years", "TFT-lite", "1.43 Mt", "8.97%", "8.41%", "0.9767", "2.49"],
                  ["State-sector CO2e", "5 years", "TFT-lite", "1.42 Mt", "8.63%", "8.04%", "0.9741", "2.28"],
              ], [31*mm, 18*mm, 31*mm, 18*mm, 18*mm, 18*mm, 19*mm, 17*mm], font=6.2),
              P("Regression does not have a single classification-style accuracy. MAPE can be translated informally "
                "as 100 - MAPE, but the report should state the actual error metric. Model selection uses MASE because "
                "it compares errors fairly across states of very different size.", "Callout"),
              metric_chart(state), P("Lower MASE is better. ARIMA covers only the ten largest emitters.", "Caption"),
              PageBreak()]

    story += [P("2. Prediction tasks and data structure", "H1x"),
              P("State-total task", "H2x"),
              P("The target is <b>co2_mt</b>: annual carbon-dioxide emissions in million tonnes for each state or "
                "union territory. The processed panel contains 1,260 rows: 36 units x 35 years from 1990 to 2024, "
                "with 57 target, driver, metadata and missingness columns."),
              P("State-sector task", "H2x"),
              P("The target is <b>co2e_mt</b>: CO2-equivalent emissions after converting methane and nitrous oxide "
                "using IPCC AR6 100-year global warming potentials. The table contains 8,820 rows: 36 units x 7 "
                "sectors x 35 years."),
              table([
                  ["Sector", "Main EDGAR components", "Why it matters"],
                  ["Power", "ENE", "Electricity generation is India's largest emissions source."],
                  ["Transport", "Road, rail, navigation, airport LTO, coastal shipping", "Connects mobility and fuel demand."],
                  ["Industry", "Industry, cement, steel, chemicals, non-ferrous and refining", "Captures manufacturing and construction activity."],
                  ["Buildings", "Residential and commercial combustion", "Responds to population, urbanisation and weather."],
                  ["Agriculture", "Livestock, manure, rice, soils, urea and residue burning", "Adds important CH4 and N2O emissions."],
                  ["Waste", "Landfill, incineration and wastewater", "Captures urban waste and methane."],
                  ["Other", "Residual CO2, fugitive CH4 and indirect N2O", "Preserves complete accounting."],
              ], [27*mm, 68*mm, 80*mm]),
              P("City estimates", "H2x"),
              P("The city panel contains 2,240 rows for 64 cities from 1990 to 2024. Values are spatial proxy "
                "estimates based on EDGAR grid cells around each city, using approximately 25 km buffers for metros "
                "and 12 km buffers for smaller cities. They are not measured city inventories."), PageBreak()]

    story += [P("3. Data sources and purpose", "H1x"),
              table([
                  ["Source", "Variables contributed", "Why it is used", "Important limitation"],
                  ["EDGAR 2025 (JRC)", "Total CO2; sector CO2, CH4 and N2O", "Consistent, gridded 1990-2024 backbone for all states", "Downscaled estimates, not official state inventories"],
                  ["CEA CO2 Baseline DB", "Fuel-wise generation, power CO2, grid factor", "Explains and validates the power sector", "Main series begins around FY2017-18"],
                  ["MoSPI / state GSDP", "Current and constant-price economic output", "Represents industrial and energy demand; supports carbon intensity", "Earlier years and some UTs require backcasting or imputation"],
                  ["World Bank", "GDP, deflator and national GHG comparison", "Adjusts economic values and supports external comparison", "National data does not replace state estimates"],
                  ["Census / population tables", "Population, urban share and density", "Explains demand and enables per-capita indicators", "Inter-census years are interpolated"],
                  ["IMD / NASA POWER", "Temperature, rainfall, CDD, HDD and drought", "Captures cooling demand, hydro conditions and climate variation", "NASA values use representative state locations"],
                  ["PPAC", "Petrol, diesel and petroleum-product sales", "Provides transport and fuel-demand signals", "Coverage differs by year and product"],
                  ["Oxford OxCGRT", "Lockdown stringency", "Explains the exceptional COVID emissions shock", "Policy index is not a direct emissions measurement"],
                  ["Policy indicators", "UJALA, PAT, solar mission, NDC, EV and renewable targets", "Represents structural policy changes and known future inputs", "Presence does not prove causal impact"],
                  ["Indian boundary files", "State and UT polygons", "Aggregates EDGAR grids and renders maps", "Boundary harmonisation is required"],
                  ["OWID / Climate TRACE", "Historical comparisons, sectors and facilities", "Analytics, triangulation and validation", "Primarily contextual rather than core state training targets"],
              ], [29*mm, 42*mm, 57*mm, 47*mm], font=6.2),
              Spacer(1, 3*mm), P("Why multiple driver groups are necessary", "H2x"),
              P("Emissions history captures persistence, while economic, demographic and energy variables explain "
                "structural demand. Weather explains year-to-year variability. Fuel sales improve transport signals. "
                "Policy and COVID variables help distinguish interventions and shocks from ordinary trends."),
              P("RBI manual tables, MoRTH vehicles and VIIRS nightlights are supported as optional inputs, but no "
                "manual files are present in the current workspace. Missing optional features are marked rather than fabricated.", "Callout"),
              PageBreak()]

    story += [P("4. Data preparation and quality controls", "H1x"),
              table([
                  ["Operation", "Implementation", "Reason"],
                  ["Spatial aggregation", "Exact grid-cell x polygon area overlay in an equal-area projection", "Avoids dropping coastal cells and small UTs"],
                  ["Unit harmonisation", "CO2 in Mt; CH4 and N2O converted to CO2e", "Creates comparable targets"],
                  ["Missing values", "Imputation plus explicit *_missing indicators", "Retains observations while recording uncertainty"],
                  ["Skew correction", "log1p on strongly skewed variables", "Reduces domination by very large values"],
                  ["Outlier control", "Winsorisation at the 1st and 99th percentiles", "Limits extreme-value influence without deleting rows"],
                  ["Standardisation", "Scaling fitted on training years only", "Prevents future information leakage"],
                  ["Temporal split", "Train through 2014; validation 2015-2019; test 2020-2024", "Reproduces real forecasting order"],
                  ["Reconciliation", "MinT across national, state and sector levels", "Guarantees internally consistent totals"],
                  ["Traceability", "Source, method, confidence and imputation reports", "Supports audit and transparent limitations"],
              ], [38*mm, 69*mm, 68*mm]),
              P("Data honesty", "H2x"),
              P("State values should be described as EDGAR-downscaled estimates. City values should be described as "
                "proxy estimates. Power, industry and transport sector estimates carry higher confidence than diffuse "
                "agriculture, waste and residual categories."),
              P("The 2020-2024 test period is unusually difficult because it contains the COVID shock. Results are "
                "valid for this held-out period but should not be interpreted as typical performance in stable years.", "Callout"),
              PageBreak()]

    story += [P("5. Forecasting design", "H1x"),
              table([
                  ["Design element", "Current implementation", "Purpose"],
                  ["Historical window", "10 years", "Provides medium-term temporal context"],
                  ["Forecast horizons", "1 through 5 years; 1, 3 and 5 highlighted", "Supports near-, medium- and long-term planning"],
                  ["Target transformation", "Log growth relative to the last observed year", "Makes large and small states more comparable"],
                  ["Global model", "One model learns across all 36 units", "Shares information and increases effective sample size"],
                  ["State representation", "Learned 8-dimensional embedding plus region, coastal, UT and income information", "Captures persistent structural differences"],
                  ["Sector representation", "Joint state and sector embeddings", "Shares patterns while preserving sector identity"],
                  ["Optimisation", "AdamW, gradient clipping and early stopping", "Controls unstable deep-model training"],
                  ["Uncertainty", "P10, P50 and P90 quantiles or probabilistic heads", "Communicates forecast ranges"],
                  ["Production refit", "Selected configuration refitted on all available years", "Uses maximum data for 2025-2029 forecasts"],
              ], [38*mm, 76*mm, 61*mm]),
              P("Forecast flow", "H2x"),
              table([["1990-2014", "2015-2019", "2020-2024", "2025-2029"],
                     ["Training", "Validation and tuning", "Final held-out test", "Production forecasts"]],
                    [43.75*mm]*4),
              P("Validation performance guides tuning and champion decisions. Test results are retained for final, "
                "unbiased reporting and should not be repeatedly used to tune the model.", "Callout"), PageBreak()]

    story += [P("6. Models and why they are used", "H1x")]
    model_rows = [
        ["Model", "How it works", "Why included", "Main trade-off"],
        ["Naive", "Repeats the latest observed value", "Essential persistence baseline", "Cannot model trends or drivers"],
        ["Drift", "Extends average historical change", "Simple trend baseline", "Assumes trend continues"],
        ["Ridge", "Regularised linear regression", "Interpretable linear benchmark; handles correlated inputs", "Misses nonlinear relationships"],
        ["LightGBM", "Boosted decision trees; quantile outputs", "Strong on small tabular data; nonlinear; SHAP explanations", "Long-horizon extrapolation can weaken"],
        ["ARIMA(1,1,0)", "Autoregressive differenced time-series model", "Classical statistical benchmark", "Used only for top ten emitters"],
        ["LSTM", "Gated recurrent network with long-term memory", "Learns nonlinear temporal dependencies", "Data hungry and potentially unstable"],
        ["GRU", "Simpler gated recurrent network", "Fewer parameters than LSTM", "May lose complex long memory"],
        ["TCN", "Dilated causal temporal convolutions", "Parallel training and broad temporal receptive field", "Performance depends on receptive-field design"],
        ["Seq2Seq-Attention", "GRU encoder-decoder with Bahdanau attention", "Direct multi-horizon forecasts; horizon-specific historical focus", "Attention is not causal proof"],
        ["TFT-lite", "Variable selection, GRU processing, attention and quantiles", "Mixed static/historical/future inputs; uncertainty and explanations", "Complex relative to panel size"],
        ["DeepAR-style", "Shared recurrent Gaussian distribution head", "Probabilistic neural benchmark", "Distribution assumptions may be restrictive"],
        ["MT-GRU / MT-TFT", "Shared sector encoders plus cross-sector attention and sector heads", "Models interaction among seven sectors", "More complexity does not always improve accuracy"],
    ]
    story += [table(model_rows, [30*mm, 55*mm, 55*mm, 35*mm], font=6.2),
              P("Why multiple models are retained", "H2x"),
              P("Different models win at different horizons. Baselines establish whether complexity is justified. "
                "Linear and statistical models provide interpretability. LightGBM is strong for short-term tabular "
                "prediction. Sequence models capture temporal dependencies. TFT and DeepAR provide uncertainty-aware "
                "alternatives. The comparison prevents selecting a model because it is fashionable rather than accurate."),
              PageBreak()]

    story += [P("7. Evaluation metrics", "H1x"),
              table([
                  ["Metric", "Plain-language meaning", "Interpretation", "Caution"],
                  ["n", "Number of evaluated forecasts", "Larger samples are more reliable", "Different n values can make comparisons unfair"],
                  ["MAE", "Average absolute error in Mt", "0 is perfect; easy physical interpretation", "Large states dominate pooled MAE"],
                  ["RMSE", "Square-root average squared error", "0 is perfect; strongly penalises large misses", "Can be dominated by a few outliers"],
                  ["MAPE", "Average absolute percentage error", "0% is perfect; 100-MAPE is an informal accuracy", "Unstable when actual values approach zero"],
                  ["sMAPE", "Symmetric percentage difference", "0% is perfect; balances over/under prediction", "Still sensitive for tiny series"],
                  ["MASE", "MAE divided by a historical naive error scale", "Below 1 beats naive; primary comparison metric", "A stable small state can produce a high scaled error"],
                  ["R-squared", "Share of pooled variation explained", "1 is perfect; 0 matches the mean benchmark", "High values may mostly reflect differences in state size"],
                  ["Reconciled MASE", "MASE after enforcing accounting totals", "Measures served, coherent forecasts", "Consistency may slightly change individual accuracy"],
                  ["Training time", "Seconds required to fit the model", "Lower is operationally cheaper", "Hardware and run configuration dependent"],
              ], [28*mm, 58*mm, 50*mm, 39*mm], font=6.2),
              P("Why high R-squared and MASE above 1 can coexist", "H2x"),
              P("R-squared is calculated across states with very different emission levels. Correctly separating very "
                "large emitters from very small emitters produces a high R-squared. MASE evaluates error relative to "
                "each state's own historical variability. A small miss in a normally stable state can therefore yield "
                "a high MASE. These results are complementary, not contradictory."),
              P("Recommended reporting set: MASE for model selection, sMAPE for a readable percentage error, MAE for "
                "physical scale, RMSE for large-error sensitivity, R-squared as a secondary fit measure, and reconciled "
                "MASE for the forecasts actually served.", "Callout"), PageBreak()]

    story += [P("8. State-level results", "H1x"),
              P("All complete-panel models use 180 test observations per horizon: 36 states x 5 test years. ARIMA "
                "uses 50 observations because it covers only the ten largest emitters."),
              P("Complete comparison by horizon", "H2x")]
    for horizon in [1, 3, 5]:
        q = state[state.horizon == horizon].sort_values("mase")
        rows = [["Model", "n", "MAE", "RMSE", "MAPE", "sMAPE", "MASE", "R2", "Rec. MASE"]]
        for _, x in q.iterrows():
            rows.append([x.model.replace("seq2seq_attn", "Seq2Seq-Attn").replace("lightgbm", "LightGBM").replace("deepar", "DeepAR").upper() if x.model in ["arima", "tcn", "gru", "lstm", "tft"] else x.model.replace("seq2seq_attn", "Seq2Seq-Attn").replace("lightgbm", "LightGBM").replace("deepar", "DeepAR").title(),
                         f"{int(x.n)}", f"{x.mae:.2f}", f"{x.rmse:.2f}", f"{x.mape:.2f}%", f"{x.smape:.2f}%",
                         f"{x.mase:.2f}", f"{x.r2:.4f}", f"{x.reconciled_mase:.2f}"])
        story += [P(f"{horizon}-year horizon", "H2x"),
                  table(rows, [33*mm, 13*mm, 17*mm, 18*mm, 19*mm, 19*mm, 17*mm, 18*mm, 21*mm], font=7.1)]
        if horizon == 3:
            story.append(PageBreak())
        elif horizon != 5:
            story.append(Spacer(1, 4*mm))
    story += [Spacer(1, 5*mm), P("State-result interpretation", "H1x"),
              table([
                  ["Horizon", "Selected result", "Interpretation"],
                  ["1 year", "LightGBM: MAE 3.70 Mt, MAPE 5.90%, R2 0.9923, MASE 1.72", "Best complete-panel short-term result; informal MAPE accuracy about 94.10%"],
                  ["3 years", "Seq2Seq-Attention: MAE 7.10 Mt, MAPE 10.96%, R2 0.9754, MASE 3.32", "Attention-based sequence model best captures medium-term change"],
                  ["5 years", "Seq2Seq-Attention: MAE 6.77 Mt, MAPE 10.34%, R2 0.9774, MASE 3.08", "Best overall long-horizon result; informal MAPE accuracy about 89.66%"],
              ], [25*mm, 76*mm, 74*mm]),
              P("DeepAR has the lowest five-year MAPE at 10.16%, but Seq2Seq-Attention is better on MAE, RMSE, "
                "sMAPE, MASE, R-squared and reconciled MASE. A model should not be declared best from one metric alone."),
              P("The five-year aggregate score being slightly better than the three-year score is a property of the "
                "rolling test windows and COVID disruption. It does not imply that five-year forecasting is generally easier.", "Callout"),
              PageBreak()]

    story += [P("9. State-sector results", "H1x"),
              P("The aggregate sector evaluation contains 1,135 material test forecasts per horizon. Twenty-five "
                "near-zero state-sector cells are excluded from the aggregate MASE because percentage and scaled errors "
                "become unstable, while their individual rows remain available."),
              table([
                  ["Horizon", "Best raw model", "MAE", "RMSE", "MAPE", "sMAPE", "MASE", "R2", "Rec. MASE"],
                  ["1 year", "LightGBM", "0.75", "2.27", "4.66%", "4.50%", "1.31", "0.9932", "1.38"],
                  ["3 years", "TFT-lite", "1.43", "4.21", "8.97%", "8.41%", "2.49", "0.9767", "2.61"],
                  ["5 years", "TFT-lite", "1.42", "4.44", "8.63%", "8.04%", "2.28", "0.9741", "2.50"],
              ], [20*mm, 29*mm, 17*mm, 18*mm, 19*mm, 19*mm, 17*mm, 18*mm, 20*mm]),
              P("All sector models by MASE", "H2x")]
    pivot = sector.pivot(index="model", columns="horizon", values=["mase", "reconciled_mase"])
    rows = [["Model", "Raw H1", "Raw H3", "Raw H5", "Rec. H1", "Rec. H3", "Rec. H5", "Train sec"]]
    times = sector.groupby("model").training_time.first()
    for model in sorted(pivot.index, key=lambda m: pivot.loc[m, ("mase", 5)]):
        rows.append([model.replace("seq2seq_attn", "Seq2Seq-Attn").replace("lightgbm_sector", "LightGBM-sector").replace("lightgbm", "LightGBM").replace("mt_gru", "MT-GRU").replace("mt_tft", "MT-TFT").replace("tft", "TFT").replace("tcn", "TCN").replace("gru", "GRU").title(),
                     *[f"{pivot.loc[model, ('mase', h)]:.2f}" for h in [1,3,5]],
                     *[f"{pivot.loc[model, ('reconciled_mase', h)]:.2f}" for h in [1,3,5]],
                     f"{times[model]:.2f}"])
    story += [table(rows, [39*mm] + [19*mm]*7),
              P("Informal MAPE-based accuracy is about 95.34% for one-year LightGBM, 91.04% for three-year TFT "
                "and 91.37% for five-year TFT. The technically correct presentation is the corresponding MAPE itself."),
              P("Two-level MinT can add roughly 0.05-0.2 MASE, but it guarantees that all state-sector cells sum "
                "exactly to state, sector and national totals. The coherent result is preferable for a public dashboard.", "Callout"),
              PageBreak()]

    story += [P("10. Interpretation, limitations and conclusions", "H1x"),
              P("What the results support", "H2x"),
              table([
                  ["Finding", "Evidence", "Decision"],
                  ["Tree models are strongest for short-term forecasts", "LightGBM leads both one-year state and sector MASE", "Use LightGBM as the principal short-horizon benchmark"],
                  ["Sequence attention helps state long horizons", "Seq2Seq-Attention leads state H3 and H5", "Retain direct multi-horizon neural forecasts"],
                  ["Sector modelling is more stable", "Sector TFT H5 MASE 2.28 versus state TFT 4.47", "Build State Explorer totals from reconciled sector forecasts"],
                  ["Complexity alone does not guarantee improvement", "MT-TFT and several deep state models do not consistently beat simpler models", "Require validation evidence before promotion"],
                  ["One metric is insufficient", "DeepAR has best H5 MAPE while Seq2Seq wins most other H5 metrics", "Report a metric set rather than a single score"],
              ], [45*mm, 65*mm, 65*mm]),
              P("Principal limitations", "H2x"),
              P("1. EDGAR state totals are spatial estimates with proxy uncertainty. 2. City values are not measured "
                "inventories. 3. Thirty-five annual observations per state are limited for deep learning. 4. Some "
                "economic and population history is imputed. 5. CEA data covers only recent years. 6. Policy indicators "
                "represent policy presence rather than verified causal effect. 7. The test set contains COVID. 8. Model "
                "rankings can change after data corrections or retraining."),
              P("Conclusion", "H2x"),
              P("CarbonScope India uses an evidence-based model comparison rather than relying on one algorithm. "
                "LightGBM is the strongest short-term predictor. Seq2Seq-Attention is strongest for medium- and "
                "long-term state totals. TFT-lite is strongest for medium- and long-term sector forecasts. MinT then "
                "turns these forecasts into a coherent emissions hierarchy suitable for the dashboard."),
              P("The most defensible headline is percentage error plus physical error, accompanied by MASE and a "
                "clear statement that the underlying state and city emissions are estimates.", "Callout"), PageBreak()]

    story += [P("Appendix A. Model configuration", "H1x")]
    config_rows = [["Model", "Key current parameters", "Checkpoint / status"]]
    for name, rec in state_registry.items():
        params = rec.get("params") or {}
        ptxt = ", ".join(f"{k}={v}" for k, v in params.items()) or "No tunable parameters"
        config_rows.append([name, ptxt, rec.get("checkpoint_path") or "Recorded in registry"])
    story += [table(config_rows, [31*mm, 89*mm, 55*mm], font=7.1),
              Spacer(1, 5*mm), P("Registry summary", "H2x"),
              P(f"State registry contains {len(state_registry)} models. Sector registry contains {len(sector_registry)} "
                "models. The current configuration uses a 10-year window and seed 42. Deep models use early stopping, "
                "dropout, weight decay and gradient clipping to control overfitting."), PageBreak()]

    story += [P("Appendix B. Reporting guidance", "H1x"),
              P("Recommended wording", "H2x"),
              P("'LightGBM produced the best one-year state forecast with MAE of 3.70 MtCO2, MAPE of 5.90%, "
                "R-squared of 0.9923 and MASE of 1.72. Seq2Seq-Attention performed best at three and five years. "
                "For state-sector forecasts, LightGBM led at one year and TFT-lite led at three and five years.'", "Callout"),
              P("Statements to avoid", "H2x"),
              table([
                  ["Avoid", "Use instead"],
                  ["The model is 99.23% accurate.", "The pooled test R-squared is 0.9923 and one-year MAPE is 5.90%."],
                  ["City emissions are measured.", "City emissions are EDGAR-based proxy estimates."],
                  ["The policy caused the reduction.", "The policy indicator is associated with the forecast inputs; causal impact was not estimated."],
                  ["The deep model is automatically better.", "The selected model achieved the best validation or test result for the stated horizon and metric."],
                  ["All data is official state inventory data.", "EDGAR grids were spatially aggregated to consistent state estimates and compared with supporting sources."],
              ], [70*mm, 105*mm]),
              P("Source files used for this report", "H2x"),
              P("results/tables/metrics.csv; results/model_registry.json; results/sector_registry.json; "
                "data/processed/india_states_panel.parquet; data/processed/india_states_sector_panel.parquet; "
                "data/processed/india_cities_panel.parquet; configs/models.yaml; README.md."),
              Spacer(1, 12*mm), P("End of report", "Caption")]

    doc = ReportDoc(str(OUT))
    doc.build(story)
    print(OUT)


if __name__ == "__main__":
    main()
