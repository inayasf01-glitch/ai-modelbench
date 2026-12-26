"""Turns saved run records into summaries, a Markdown report and CSV."""
from datetime import datetime, timezone

import pandas as pd

from security import safe_csv_cell, safe_markdown


def summarise(records):
    """One row per model that actually answered."""
    rows = []
    groups = {}
    for record in records:
        key = record["actual_model"] or f"{record['requested_model']} (failed)"
        groups.setdefault(key, []).append(record)
    for model, items in groups.items():
        good = [r for r in items if not r["error"]]
        passed = sum(r["passed"] for r in good)
        total = sum(r["total"] for r in good)
        judged = [r["judge"]["average"] for r in good if r["judge"]]
        rated = [r["human_rating"] for r in good if r["human_rating"]]
        rows.append({
            "model": model,
            "answers": len(good),
            "errors": len(items) - len(good),
            "checks_passed": f"{passed}/{total}",
            "check_pass_%": round(100 * passed / total, 1) if total else None,
            "ai_judge_avg": round(sum(judged) / len(judged), 1) if judged else None,
            "human_avg_1to5": round(sum(rated) / len(rated), 1) if rated else None,
            "avg_latency_s": round(sum(r["latency_s"] for r in good) / len(good), 2) if good else None,
        })
    return pd.DataFrame(rows)


def recommendation(records):
    """Compare A and B only on runs where BOTH answered and checks exist."""
    pairs = {}
    for record in records:
        if not record["error"] and record["total"]:
            pairs.setdefault(record["run_id"], {})[record["slot"]] = record
    both = [p for p in pairs.values() if "A" in p and "B" in p]
    if not both:
        return "No paired, checkable results yet, so no recommendation can be made."
    score = {s: sum(p[s]["passed"] / p[s]["total"] for p in both) / len(both) for s in "AB"}
    text = (f"Across {len(both)} paired task(s), mean check pass rate was "
            f"Model A {score['A']:.0%} and Model B {score['B']:.0%}. ")
    if abs(score["A"] - score["B"]) < 0.05:
        text += "There is no clear difference on these checks."
    else:
        winner = "A" if score["A"] > score["B"] else "B"
        text += f"Model {winner} did better on these checks."
    for slot in "AB":
        served = sorted({p[slot]["actual_model"] for p in both})
        text += f" Model {slot} was served by: {', '.join(served)}."
    return text + " This is a small sample and not a general ranking."


def markdown_report(records):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = ["# AI ModelBench Evaluation Report", f"Generated: {now}", "",
             "## Summary", ""]
    table = summarise(records)
    lines.append("| " + " | ".join(table.columns) + " |")
    lines.append("|" + "---|" * len(table.columns))
    for row in table.itertuples(index=False):
        lines.append("| " + " | ".join("-" if pd.isna(v) else str(v) for v in row) + " |")
    lines += ["", "## Recommendation", "", recommendation(records), "",
              "## How to read this", "",
              "- Checks are deterministic. Code checks are static: they do NOT prove the code works.",
              "- AI-judge scores are a model's opinion, not verified accuracy.",
              "- Latency depends on free-tier load and network.", "", "## Runs", ""]
    for r in records:
        lines += [f"### {r['task_id']} {r['task_title']} - Model {r['slot']}",
                  f"Requested `{r['requested_model']}`, served `{r['actual_model'] or 'none'}`"
                  + (" (fallback used)" if r["fallback_used"] else ""), ""]
        if r["error"]:
            lines += [f"Error: {r['error']}", ""]
            continue
        for c in r["checks"]:
            lines.append(f"- {'PASS' if c['passed'] else 'FAIL'}: {c['name']} {c['detail']}".rstrip())
        if r["judge"]:
            j = r["judge"]
            lines += [f"- AI judge ({r['judge_model']}): {j['average']}/100",
                      f"- Strengths: {safe_markdown(j['strengths'])}",
                      f"- Weaknesses: {safe_markdown(j['weaknesses'])}",
                      f"- Possible hallucinations: {safe_markdown('; '.join(j['hallucination_flags'])) or 'none flagged'}"]
        if r["human_rating"]:
            lines.append(f"- Human rating: {r['human_rating']}/5")
        lines += ["", "Response:", "", safe_markdown(r["response"]), ""]
    return "\n".join(lines)


def to_csv(records):
    keys = ["time", "task_id", "category", "slot", "requested_model", "actual_model",
            "fallback_used", "passed", "total", "latency_s", "human_rating", "error", "response"]
    rows = [{k: safe_csv_cell(r[k]) for k in keys} for r in records]
    return pd.DataFrame(rows, columns=keys).to_csv(index=False)
