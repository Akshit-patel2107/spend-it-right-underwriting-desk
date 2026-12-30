"""Generate downloadable Underwriting Memo PDF using ReportLab."""

from __future__ import annotations

import io
from typing import Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_memo_pdf(memo: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"<b>SPEND IT RIGHT — UNDERWRITING DOSSIER ({memo['file_no']} · {memo['version']})</b>", styles["Title"]))
    story.append(Paragraph(f"Status: {memo['status']} | Memo ID: {memo['memo_id']} | Timestamp: {memo['created_at']}", styles["Normal"]))
    story.append(Spacer(1, 10))

    s = memo["summary"]
    story.append(Paragraph(f"<b>Campaign Goal:</b> {memo['charter']['goal_text']}", styles["Normal"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Executive Summary:</b> {s['narrative']}", styles["Normal"]))
    story.append(Spacer(1, 10))

    tranche_data = [
        ["Metric", "Value", "Rule / Provenance"],
        ["Total Budget", f"INR {s['total_budget_inr']:,}", "Manager Input (SIM)"],
        ["Pilot Tranche", f"INR {s['pilot_inr']:,} ({s['pilot_pct']}%)", "Released Immediately"],
        ["Scale Tranche", f"INR {s['scale_inr']:,} ({s['scale_pct']}%)", "Gated on 72h Checkpoint"],
        ["Reserve Tranche", f"INR {s['reserve_inr']:,} ({s['reserve_pct']}%)", "Held for Risk / Upside"],
        ["Expected P50 Views (80% CI)", f"{s['expected_p50_views']:,} [{s['expected_p10_views']:,} - {s['expected_p90_views']:,}]", "Quantile GBDT"],
    ]
    t1 = Table(tranche_data, colWidths=[150, 180, 190])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111114")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ]))
    story.append(t1)
    story.append(Spacer(1, 12))

    alloc_rows = [["Creator", "Posts", "Spend (INR)", "P10 / P50 / P90 Views", "Audit", "Trend", "Label"]]
    for a in memo["allocations"]:
        alloc_rows.append([
            f"{a['creator_id']} ({a['content_type']})",
            f"P:{a['pilot_posts']} S:{a['scale_posts']}",
            f"{a['total_amount_inr']:,}",
            f"{a['p10_views']:,} / {a['p50_views']:,} / {a['p90_views']:,}",
            a["audit_grade"],
            f"{a['trend']['tailwind']} ({a['trend']['momentum_score']:+.2f})",
            a["data_label"],
        ])
    t2 = Table(alloc_rows, colWidths=[115, 55, 70, 130, 60, 65, 35])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F6FED")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
    ]))
    story.append(Paragraph("<b>Creator Allocations & Falsifiers</b>", styles["Heading3"]))
    story.append(t2)
    story.append(Spacer(1, 10))

    for a in memo["allocations"]:
        story.append(Paragraph(f"• <b>{a['creator_id']} Falsifier:</b> {a['falsifier']['rule']}", styles["Normal"]))

    doc.build(story)
    return buf.getvalue()
