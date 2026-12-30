"""
Generate REPORT.pdf (<=5 pages) at /spend-it-right/REPORT.pdf using ReportLab,
embedding actual results from /eval/outputs/eval_results.json and PNG charts.
"""

from __future__ import annotations

import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent.parent


def build_report() -> None:
    ev = json.loads((ROOT / "eval" / "outputs" / "eval_results.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "models" / "model_metadata.json").read_text(encoding="utf-8"))
    out_pdf = ROOT / "REPORT.pdf"

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=36,
        bottomMargin=36,
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1Custom", parent=styles["Heading1"], fontSize=16, spaceAfter=6, textColor=colors.HexColor("#111114"))
    h2 = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#2F6FED"))
    body = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1F2024"))

    story = []

    # Page 1: Title, Thesis & Data
    story.append(Paragraph("<b>Spend It Right — The Campaign Underwriting Desk</b>", h1))
    story.append(Paragraph("<i>EnCode 2027 · Live2.ai · UDGAM · E-Cell IIT Guwahati</i>", body))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "<b>Thesis:</b> Don't buy creators. Underwrite a campaign with staged money and falsifiable claims. "
        "Instead of leaving managers with an analytics dashboard or a chatbot, Spend It Right turns a plain-language "
        "goal and budget (e.g. INR 10,00,000 for a college sunscreen launch) into a one-page Underwriting Memo where "
        "every creator allocation carries a P10/P50/P90 quantile forecast, non-accusatory audit grade, trend tailwind, "
        "Pilot/Scale/Reserve tranche rule, regret counterfactual, explicit falsifier, and NumberGateway receipt.",
        body,
    ))

    story.append(Paragraph("1. Data & Anonymization Provenance", h2))
    story.append(Paragraph(
        "Our dataset (/data/creator_posts.csv) contains <b>1,191 posts across 60 anonymized creators (C-001..C-060)</b>: "
        "<b>1,023 REAL posts</b> across 48 Indian channels from the public Indian YouTube Trending dataset (INvideos.csv, "
        "retrieved 2026-12-30; all channel titles permanently stripped during ingestion) and <b>168 SIM posts</b> across "
        "12 synthetic domain/edge-case creators (C-049..C-060). All INR creator rate cards and campaign constraints "
        "(/data/sim_creator_pricing.json) are explicitly labelled <b>SIM</b> throughout the API and UI.",
        body,
    ))

    story.append(Paragraph("2. Three-Agent Architecture & NumberGateway", h2))
    story.append(Paragraph(
        "<b>Trend Scout (trend-scout-gbr-v1.0.0):</b> Gradient-boosted weekly topic momentum regressor generating "
        "momentum scores [-1, +1] and 3–4 week growth intervals.<br/>"
        f"<b>Influencer Intel ({meta['model_version']}):</b> Quantile GBDT (alpha = 0.10, 0.50, 0.90) with finite-sample "
        f"Conformalized Quantile Regression (margin = {meta['cqr_margin_log']} log-views) trained strictly on 19 pre-post "
        "features. Post-hoc fields (<i>follower_count_later, collected_at, post-publish views/likes/comments</i>) are "
        "explicitly flagged and excluded.<br/>"
        "<b>Campaign Auditor (auditor-iforest-v1.0.0):</b> Isolation Forest + RobustScaler engagement diagnostics and "
        "TF-IDF Logistic Regression brand-fit classifier enforcing non-accusatory language (TRUSTED / VERIFY / HIGH RISK).<br/>"
        "<b>Dissent Ledger & Tranche Optimizer:</b> Settles agent conflicts into Pilot (40%) / Scale (45%) / Reserve (15%) rules.<br/>"
        "<b>NumberGateway Guard:</b> Every rendered number has a provenance receipt; LLM responses are validated via "
        "LLMNumericGuard and rejected if any unverified numeric token appears.",
        body,
    ))

    # Page 2: Evaluation Metrics & Calibration/Baseline Charts
    story.append(PageBreak())
    story.append(Paragraph("3. Temporal Evaluation & Baseline Comparison", h2))
    tt = ev["temporal_test"]
    bs = ev["baselines"]
    story.append(Paragraph(
        f"Using a strict temporal split at <b>{tt['split_timestamp']}</b> ({tt['train_rows']} train posts, "
        f"{tt['test_rows']} future holdout posts), Influencer Intel outperforms both baselines on RMSE and 80% interval calibration:",
        body,
    ))
    story.append(Spacer(1, 6))

    tbl_data = [
        ["Model", "MAE (log views)", "RMSE (log views)", "80% Coverage", "Mean Width (log)"],
        [
            "Influencer Intel (Quantile GBDT + CQR)",
            f"{bs['influencer_intel_quantile_gbdt']['mae']:.4f}",
            f"{bs['influencer_intel_quantile_gbdt']['rmse']:.4f}",
            f"{bs['influencer_intel_quantile_gbdt']['coverage_80']:.2%}",
            f"{bs['influencer_intel_quantile_gbdt']['mean_width_log']:.4f}",
        ],
        [
            "Baseline A: Creator Recent Average",
            f"{bs['creator_recent_average']['mae']:.4f}",
            f"{bs['creator_recent_average']['rmse']:.4f}",
            f"{bs['creator_recent_average']['coverage_80']:.2%}",
            f"{bs['creator_recent_average']['mean_width_log']:.4f}",
        ],
        [
            "Baseline B: LLM Zero-Shot Heuristic",
            f"{bs['llm_zero_shot_heuristic']['mae']:.4f}",
            f"{bs['llm_zero_shot_heuristic']['rmse']:.4f}",
            f"{bs['llm_zero_shot_heuristic']['coverage_80']:.2%}",
            f"{bs['llm_zero_shot_heuristic']['mean_width_log']:.4f}",
        ],
    ]
    t = Table(tbl_data, colWidths=[185, 75, 80, 75, 85])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111114")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))

    cal_img = ROOT / "eval" / "outputs" / "calibration_plot.png"
    base_img = ROOT / "eval" / "outputs" / "baseline_comparison.png"
    if cal_img.exists() and base_img.exists():
        img_tbl = Table(
            [[Image(str(cal_img), width=245, height=178), Image(str(base_img), width=245, height=178)]],
            colWidths=[255, 255],
        )
        story.append(img_tbl)

    # Page 3: Plan Backtest, Ablation & Honest Limits
    story.append(PageBreak())
    story.append(Paragraph("4. Held-Out Plan Backtest & Ablation Proof", h2))
    pb = ev["plan_backtest"]
    ab = ev["ablation"]
    fr = ev["failure_report"]

    story.append(Paragraph(
        f"<b>Plan Backtest:</b> Under the INR 10,00,000 sunscreen charter, our underwritten portfolio backs 5 diversified "
        f"creators (INR {pb['underwritten_spend_inr']:,} deployed, holding reserve) achieving <b>{pb['underwritten_realized_engagements']:,} "
        f"realized test-window engagements</b> vs <b>{pb['top_follower_realized_engagements']:,}</b> for the Top-Follower Baseline "
        f"(1 generic mega-creator, INR {pb['top_follower_spend_inr']:,}).<br/>"
        f"<b>Where Plan Loses (Honest Reporting):</b> {pb['where_plan_loses'].replace('₹', 'INR ')}",
        body,
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Ablation Proof:</b> Shuffling Influencer Intel predictions drops creator set Jaccard similarity from 1.000 to "
        f"<b>{ab['creator_jaccard_similarity']}</b>, reallocates <b>INR {ab['budget_reallocated_inr']:,} ({ab['budget_reallocated_pct']}%)</b> "
        f"of the budget, and shifts expected P50 views by <b>{ab['expected_p50_shift_pct']:+.1f}%</b>—proving the trained quantile "
        "model directly drives allocation decisions.",
        body,
    ))
    story.append(Spacer(1, 8))

    ab_img = ROOT / "eval" / "outputs" / "ablation_diff.png"
    pb_img = ROOT / "eval" / "outputs" / "plan_backtest.png"
    if ab_img.exists() and pb_img.exists():
        img_tbl2 = Table(
            [[Image(str(ab_img), width=250, height=168), Image(str(pb_img), width=240, height=168)]],
            colWidths=[255, 255],
        )
        story.append(img_tbl2)

    story.append(Paragraph("5. Honest Failure Cases & Future Limits", h2))
    story.append(Paragraph(
        f"• <b>Interval Misses:</b> {fr['honest_note']}<br/>"
        f"• <b>Real vs SIM Split:</b> Empirical 80% coverage is {tt['coverage_80_real_subset']:.1%} on the REAL YouTube subset and "
        f"{tt['coverage_80_sim_subset']:.1%} on the SIM cohort. All INR rate cards and follower tiers are simulated.<br/>"
        "• <b>Future Work:</b> Connect live platform OAuth/Creator Marketplace pricing and automated 72h webhook falsifier settlement.",
        body,
    ))

    doc.build(story)
    print(f"Generated {out_pdf} ({out_pdf.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_report()
