"""Job-board applications, Jul-Sep 2026: cleaning + answers to the three questions.

Run:  python analysis.py [path/to/job-board-applications.csv]
Writes: applications_clean.csv, results.txt, chart_q3_reply_speed.png
Needs: pandas, scipy, matplotlib (no randomness, so every run gives the same numbers).
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import fisher_exact, chi2_contingency

SRC = sys.argv[1] if len(sys.argv) > 1 else "job-board-applications.csv"
out = []
def say(*a):
    line = " ".join(str(x) for x in a)
    print(line); out.append(line)

def wilson(k, n, z=1.96):
    """95% Wilson interval for a proportion, returned in percent."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return (100 * (c - h), 100 * (c + h))

# ---------------------------------------------------------------- 1. Load + clean
raw = pd.read_csv(SRC, dtype=str, keep_default_na=False)
say(f"Raw rows: {len(raw)}")
say("\n=== CLEANING LOG ===")

df = raw.copy()
for c in df.columns:
    df[c] = df[c].str.strip()

n_dup = df.duplicated().sum()
df = df.drop_duplicates()
say(f"- Removed {n_dup} exact duplicate rows (same application_id, every field identical).")
assert df.application_id.is_unique

bad_mode = (~df.work_mode.isin(["remote", "hybrid", "on_site"])).sum()
df["work_mode"] = df.work_mode.str.lower().str.replace("-", "_")
say(f"- Standardised {bad_mode} work_mode values ('On-site', 'Hybrid', 'Remote') to lower-case labels.")

n_blank_src = (df.source == "").sum()
df["source"] = df.source.replace("", "unknown")
say(f"- {n_blank_src} rows have a blank source; kept as 'unknown' (used in Q2/Q3, left out of Q1).")

df["applied_on"] = pd.to_datetime(df.applied_on, format="%Y-%m-%d")
df["stipend_inr_month"] = df.stipend_inr_month.astype(int)
df["steps_done"] = df.steps_done.astype(int)
df["days_to_first_reply"] = pd.to_numeric(df.days_to_first_reply.replace("", np.nan))
for c in ["shortlisted", "interviewed", "hired"]:
    assert set(df[c]) <= {"yes", "no"}
    df[c] = df[c] == "yes"

# Checks that passed (reported so the reader knows they were done)
assert df.applied_on.between("2026-07-01", "2026-09-30").all()
assert df.steps_done.between(0, 4).all()
assert (df.days_to_first_reply.dropna() >= 0).all()
assert not (df.hired & ~df.interviewed).any() and not (df.interviewed & ~df.shortlisted).any()
assert not (df.shortlisted & df.days_to_first_reply.isna()).any()
say("- Checked and found fine: dates all within Jul-Sep 2026; steps 0-4; no negative reply times; "
    "funnel is consistent (every hire was interviewed, every interviewee shortlisted, every shortlisted "
    "applicant got a reply).")
odd = (df.shortlisted & (df.steps_done == 0)).sum()
say(f"- Flagged, not changed: {odd} applicants shortlisted with 0 of 4 steps done; "
    f"{(df.days_to_first_reply >= 20).sum()} reply times of 20+ days (max {df.days_to_first_reply.max():.0f}), all unpaid roles.")
say(f"Clean rows: {len(df)}")
df.to_csv("applications_clean.csv", index=False, date_format="%Y-%m-%d")

df["month"] = df.applied_on.dt.strftime("%Y-%m")
say("\nHires per 100 by month applied (later months have had less time to reach a hire):")
for m, g in df.groupby("month"):
    say(f"  {m}: {100*g.hired.mean():.1f}  (n={len(g)})")

# ---------------------------------------------------------------- Q1
say("\n=== Q1: hires per 100 applications, by source ===")
q1 = df[df.source != "unknown"]
tab = q1.groupby("source").hired.agg(hires="sum", apps="count")
tab["per_100"] = 100 * tab.hires / tab.apps
tab[["ci_low", "ci_high"]] = [wilson(h, n) for h, n in zip(tab.hires, tab.apps)]
tab = tab.sort_values("per_100", ascending=False)
say(tab.round(1).to_string())
chi2, p_all, *_ = chi2_contingency(pd.crosstab(q1.source, q1.hired))
say(f"Chi-square test, hire rate differs across sources: p = {p_all:.4f}")
r, s = tab.loc["referral"], tab.loc["search"]
_, p_rs = fisher_exact([[r.hires, r.apps - r.hires], [s.hires, s.apps - s.hires]])
say(f"Referral vs search (2nd-biggest rate among large sources): Fisher p = {p_rs:.3f}")

say("\nBy role category: hires / applications (per 100)")
h = q1.pivot_table(index="role_category", columns="source", values="hired", aggfunc="sum")
n = q1.pivot_table(index="role_category", columns="source", values="hired", aggfunc="count")
cells = h.astype(int).astype(str) + "/" + n.astype(int).astype(str) + " (" + (100 * h / n).round(1).astype(str) + ")"
say(cells.to_string())
best = (100 * h / n).idxmax(axis=1).where(h.sum(axis=1) > 1, "too few hires")
say("Top source per role: " + ", ".join(f"{k}: {v}" for k, v in best.items()))
say(f"Hires per role category (total): " + ", ".join(f"{k} {int(v)}" for k, v in h.sum(axis=1).items()))

# ---------------------------------------------------------------- Q2
say("\n=== Q2: shortlist rate, all 4 steps vs fewer ===")
df["all_4"] = df.steps_done == 4
q2 = df.groupby("all_4").shortlisted.agg(shortlisted="sum", apps="count")
q2["rate_%"] = 100 * q2.shortlisted / q2.apps
q2[["ci_low", "ci_high"]] = [wilson(k, m) for k, m in zip(q2.shortlisted, q2.apps)]
say(q2.round(1).to_string())
a, b = q2.loc[True], q2.loc[False]
_, p2 = fisher_exact([[a.shortlisted, a.apps - a.shortlisted], [b.shortlisted, b.apps - b.shortlisted]])
say(f"Gap: {a['rate_%'] - b['rate_%']:.1f} percentage points; {a['rate_%'] / b['rate_%']:.1f}x as likely. Fisher p = {p2:.1e}")
say("Shortlist rate by steps done:")
for k, g in df.groupby("steps_done"):
    say(f"  {k} steps: {100*g.shortlisted.mean():.1f}%  (n={len(g)})")
say("Holds within every role category (all 4 vs fewer, %):")
say((100 * df.pivot_table(index="role_category", columns="all_4", values="shortlisted", aggfunc="mean")).round(1).to_string())

# ---------------------------------------------------------------- Q3
say("\n=== Q3: reply speed and no-reply share, paid vs unpaid ===")
df["pay"] = np.where(df.stipend_inr_month > 0, "paid", "unpaid")
rows = []
for k, g in df.groupby("pay"):
    d = g.days_to_first_reply.dropna()
    nr = g.days_to_first_reply.isna().sum()
    rows.append(dict(pay=k, apps=len(g), replied=len(d), median_days=d.median(), mean_days=d.mean(),
                     p75_days=d.quantile(.75), replied_within_3d_pct=100 * (d <= 3).sum() / len(g),
                     no_reply_pct=100 * nr / len(g), no_reply_ci_low=wilson(nr, len(g))[0], no_reply_ci_high=wilson(nr, len(g))[1]))
q3 = pd.DataFrame(rows).set_index("pay")
say(q3.round(1).to_string())
pd_, up = q3.loc["paid"], q3.loc["unpaid"]
_, p3 = fisher_exact([[up.apps - up.replied, up.replied], [pd_.apps - pd_.replied, pd_.replied]])
say(f"No-reply gap: {up.no_reply_pct - pd_.no_reply_pct:.1f} pp (Fisher p = {p3:.1e}); "
    f"median reply {up.median_days:.0f} vs {pd_.median_days:.0f} days.")
say("Median days to first reply, by role (paid vs unpaid):")
say(df.pivot_table(index="role_category", columns="pay", values="days_to_first_reply", aggfunc="median").to_string())
late = df.applied_on >= "2026-09-16"
say(f"No-reply share, applications from the last 2 weeks vs earlier: paid {100*df[late&(df.pay=='paid')].days_to_first_reply.isna().mean():.1f}% vs "
    f"{100*df[~late&(df.pay=='paid')].days_to_first_reply.isna().mean():.1f}%; unpaid "
    f"{100*df[late&(df.pay=='unpaid')].days_to_first_reply.isna().mean():.1f}% vs {100*df[~late&(df.pay=='unpaid')].days_to_first_reply.isna().mean():.1f}%")

# ---------------------------------------------------------------- Chart (Q3)
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
days = np.arange(0, 33)
colors = {"paid": "#1f6feb", "unpaid": "#d1495b"}
for k, g in df.groupby("pay"):
    share = [100 * (g.days_to_first_reply <= t).sum() / len(g) for t in days]
    ax.step(days, share, where="post", lw=2.2, color=colors[k], label=f"{k.capitalize()} roles (n={len(g)})")
    ax.annotate(f"{share[-1]:.0f}% ever replied\n{100-share[-1]:.0f}% never",
                xy=(32, share[-1]), xytext=(24, share[-1] - 13),
                color=colors[k], fontsize=9, arrowprops=dict(arrowstyle="-", color=colors[k], lw=.8))
ax.axvline(3, color="#888", ls=":", lw=1)
ax.text(3.3, 4, "3 days", color="#666", fontsize=8)
ax.set_xlim(0, 32); ax.set_ylim(0, 100)
ax.set_xlabel("Days since application")
ax.set_ylabel("% of applicants who have had a first reply")
ax.set_title("Paid roles reply in a median 3 days; unpaid in 7, and 30% of unpaid\n"
             "applicants never hear back (vs 13% for paid)", fontsize=11, loc="left")
ax.legend(loc="lower right", frameon=False)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=.25)
fig.text(0.01, 0.01, "Source: job-board applications Jul–Sep 2026 (synthetic), 1,200 after removing 6 duplicates.",
         fontsize=7, color="#666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("chart_q3_reply_speed.png")

with open("results.txt", "w") as f:
    f.write("\n".join(out) + "\n")
