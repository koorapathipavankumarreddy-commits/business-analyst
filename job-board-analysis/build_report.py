"""Builds report.pdf from applications_clean.csv, the chart and NOTE_TO_MANAGER.md.
Run after analysis.py:  python build_report.py
"""
import re
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table,
                                TableStyle, PageBreak, Preformatted)

df = pd.read_csv("applications_clean.csv")
ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["Normal"], fontSize=9.5, leading=13.5, spaceAfter=5)
h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=8, spaceAfter=4)
small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#555555"))
code = ParagraphStyle("c", parent=ss["Code"], fontSize=7.5, leading=9.5)
P = lambda t, s=body: Paragraph(t, s)

def table(rows, widths=None):
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5),
        ("LINEBELOW", (0, 0), (-1, 0), .6, colors.black),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f5f8")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t

def md_to_rl(text):
    text = text.replace("&", "&amp;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)

story = []
# ---------- Page 1: note + chart
note = open("NOTE_TO_MANAGER.md", encoding="utf-8").read().strip().split("\n")
story.append(P(note[0].lstrip("# "), h1))
story.append(P("Note to manager (about 200 words). Every number comes from <i>analysis.py</i>; "
               "full output in <i>results.txt</i>.", small))
for para in [l for l in note[1:] if l.strip()]:
    story.append(P(md_to_rl(para)))
story.append(Spacer(1, 4))
story.append(Image("chart_q3_reply_speed.png", width=16.5 * cm, height=9.9 * cm))

# ---------- Page 2: the numbers behind each answer
story.append(PageBreak())
story.append(P("Supporting numbers", h1))

story.append(P("Q1. Hires per 100 applications, by source", h2))
q1 = df[df.source != "unknown"]
g = q1.groupby("source").hired.agg(["sum", "count"])
g["r"] = 100 * g["sum"] / g["count"]
g = g.sort_values("r", ascending=False)
story.append(table([["Source", "Applications", "Hires", "Hires per 100"]] +
                   [[s, int(r["count"]), int(r["sum"]), f"{r.r:.1f}"] for s, r in g.iterrows()],
                   [3.2 * cm, 3 * cm, 2 * cm, 3 * cm]))
story.append(P("Sources differ overall (chi-square p = 0.004), but referral vs search alone is p = 0.065, "
               "so referral's lead over search is suggestive rather than proven. 15 rows with a blank source are excluded.", small))

story.append(P("Q1 (continued). Hires / applications within each role category", h2))
srcs = list(g.index)
rows = [["Role"] + srcs + ["Top source"]]
for role, rg in q1.groupby("role_category"):
    cells, rates = [], {}
    for s in srcs:
        x = rg[rg.source == s]
        cells.append(f"{int(x.hired.sum())}/{len(x)} ({100*x.hired.mean():.0f})")
        rates[s] = x.hired.mean()
    top = max(rates, key=rates.get) if rg.hired.sum() > 1 else "too few hires"
    rows.append([role] + cells + [top])
story.append(table(rows, [2.3 * cm] + [2.35 * cm] * len(srcs) + [2.4 * cm]))
story.append(P("Referral leads only in Design and Marketing. Each cell is hires/applications (per 100); "
               "most cells hold 0 to 7 hires, so differences inside a role are not reliable.", small))

story.append(P("Q2. Shortlist rate by steps finished", h2))
rows = [["Steps done", "Applications", "Shortlisted", "Shortlist rate"]]
for k, x in df.groupby("steps_done"):
    rows.append([str(k), len(x), int(x.shortlisted.sum()), f"{100*x.shortlisted.mean():.1f}%"])
a, b = df[df.steps_done == 4], df[df.steps_done < 4]
rows.append(["All 4", len(a), int(a.shortlisted.sum()), f"{100*a.shortlisted.mean():.1f}%"])
rows.append(["0 to 3", len(b), int(b.shortlisted.sum()), f"{100*b.shortlisted.mean():.1f}%"])
story.append(table(rows, [3.2 * cm, 3 * cm, 2.5 * cm, 3 * cm]))
story.append(P("Gap: 39.1 percentage points (5.2 times as likely), Fisher p &lt; 0.001. Holds in all six role categories "
               "(41.5% to 57.4% vs 6.7% to 14.1%). The jump is at step 4, not gradual.", small))

story.append(P("Q3. First reply, paid vs unpaid roles", h2))
df["pay"] = df.stipend_inr_month.gt(0).map({True: "Paid", False: "Unpaid"})
rows = [["Roles", "Applications", "Median days*", "Mean days*", "Replied within 3 days", "Never replied"]]
for k, x in df.groupby("pay"):
    d = x.days_to_first_reply.dropna()
    rows.append([k, len(x), f"{d.median():.0f}", f"{d.mean():.1f}",
                 f"{100*(d <= 3).sum()/len(x):.0f}%", f"{100*x.days_to_first_reply.isna().mean():.1f}%"])
story.append(table(rows, [2 * cm, 2.6 * cm, 2.6 * cm, 2.4 * cm, 3.6 * cm, 2.6 * cm]))
story.append(P("* Among applicants who got a reply. No-reply gap 16.5 points, Fisher p &lt; 0.001. Unpaid is slower "
               "in every role and every month. Applications from the last two weeks of September have the same no-reply "
               "share as earlier ones, so blanks are not just applications too recent to have a reply.", small))

# ---------- Page 3: cleaning, method, re-run, tool use
story.append(PageBreak())
story.append(P("Cleaning, method and how to re-run", h1))
story.append(P("What I fixed", h2))
for t in [
    "Removed 6 exact duplicate rows (repeated application_id, every field identical): 1,206 to 1,200 rows.",
    "Standardised 9 work_mode values with odd casing (On-site, Hybrid, Remote) to on_site, hybrid, remote.",
    "Labelled 15 blank sources as 'unknown': excluded from Q1, kept in Q2 and Q3.",
    "Kept blank days_to_first_reply as 'no reply yet'; nothing was filled in or guessed.",
]:
    story.append(P("&bull; " + t))
story.append(P("Checked and found fine", h2))
story.append(P("All dates fall in July to September 2026; steps are 0 to 4; no negative reply times; the funnel is consistent "
               "(every hire was interviewed, every interviewee shortlisted, every shortlisted applicant got a reply); "
               "stipends are 0 or one of nine paid levels (5,000 to 40,000)."))
story.append(P("What I would not trust", h2))
for t in [
    "September hire rates. Hires per 100 fall by month applied (7.0, 5.0, 4.0), most likely because later pipelines are still open. "
    "Source mix is similar each month, so the Q1 ranking should hold, but absolute hire rates are understated.",
    "'Never replied'. There is no data-extract date, so some blanks may be late replies still to come.",
    "11 applicants shortlisted with 0 of 4 steps done, and 5 reply times of 20 to 32 days (all unpaid). Kept, but flagged.",
    "Small groups in the role-by-source table (Q1) and Finance overall (1 hire in 100 applications).",
]:
    story.append(P("&bull; " + t))
story.append(P("Method", h2))
story.append(P("Rates are simple counts divided by applications. I added 95% Wilson intervals and Fisher's exact or chi-square tests "
               "to tell real gaps from noise, and checked each answer within role categories (and months for Q3) so a mix effect "
               "could not create it. Paid means stipend above 0. Reply speed is measured only among those who got a reply; the "
               "never-replied share is reported separately, over all applications."))
story.append(P("Re-run", h2))
story.append(Preformatted("pip install -r requirements.txt\npython analysis.py job-board-applications.csv\npython build_report.py", code))
story.append(P("No randomness: every run gives the same results.txt, applications_clean.csv, chart and report.", small))
story.append(P("Tool use", h2))
story.append(P("An AI assistant (Claude, by Anthropic) wrote analysis.py and build_report.py, made the chart and drafted "
               "the note and this report. Changes I made: none so far."))

doc = SimpleDocTemplate("report.pdf", pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                        title="Job-board applications, Jul-Sep 2026", author="")
doc.build(story)
print("Wrote report.pdf")
