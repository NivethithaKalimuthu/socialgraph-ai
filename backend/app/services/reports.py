"""Downloadable threat reports: PDF, CSV and JSON."""
import csv
import io
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DISCLAIMER = ("Scores rank accounts for human review. They are not probabilities of criminal activity, and a "
              "coordinated pattern is not proof of malicious intent.")


def _safe_cell(value):
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text  # spreadsheet formula injection


def to_csv(result: dict) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["account_id", "username", "risk_score", "level", "priority", "confidence", "group_id", "evidence"])
    for a in result["accounts"]:
        writer.writerow([_safe_cell(v) for v in (a["id"], a["username"], a["score"], a["level"], a["priority"],
                                                 a["confidence"], a["group_id"] or "", " | ".join(a["evidence"]))])
    return out.getvalue().encode("utf-8")


def to_json(result: dict, meta: dict) -> bytes:
    return json.dumps({"meta": meta, "disclaimer": DISCLAIMER, **result}, indent=2).encode()


def to_pdf(result: dict, meta: dict) -> bytes:
    buf, styles = io.BytesIO(), getSampleStyleSheet()
    p = lambda text, style="BodyText": Paragraph(escape(str(text)), styles[style])

    def table(rows, widths):
        t = Table([[p(c) for c in row] for row in rows], colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e6f8")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    s = result["summary"]
    story = [p("SocialGraph AI Threat Report", "Title")]
    if meta.get("is_demo"):
        story.append(p("DEMO MODE: based on synthetic data. No real accounts are described.", "Heading2"))
    story += [p(f"Dataset: {meta.get('dataset_name')} | Analysed: {meta.get('created_at')}"), p(DISCLAIMER, "Italic"),
              p("Summary", "Heading2"),
              table([["Accounts", "Posts", "Coordinated groups", "Critical", "High"],
                     [s["accounts"], s["posts"], s["groups"], s["levels"]["critical"], s["levels"]["high"]]], [100] * 5),
              p("Coordinated groups", "Heading2")]
    for g in result["groups"]:
        story += [p(f"Group {g['id']}: {g['size']} accounts, {g['level']} risk ({g['risk_score']:.2f})", "Heading3"),
                  p("; ".join(g["explanation"])), p("Members: " + ", ".join(g["members"]))]
    if not result["groups"]:
        story.append(p("No coordinated groups detected."))
    story += [Spacer(1, 10), p("Highest-risk accounts (top 25)", "Heading2"),
              table([["Account", "Score", "Priority", "Evidence"]] +
                    [[a["username"], f"{a['score']:.2f}", a["priority"], " | ".join(a["evidence"])] for a in result["accounts"][:25]],
                    [90, 40, 45, 340])]
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, title="SocialGraph AI Threat Report").build(story)
    return buf.getvalue()
