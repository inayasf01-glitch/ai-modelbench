"""AI ModelBench - Streamlit interface."""
import hmac
import json
import os
import uuid
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

import evaluator
import providers
import reporting
from benchmarks import SYSTEM_PROMPT, TASKS, Task
from security import safe_markdown, validate_prompt

load_dotenv(override=True)
st.set_page_config(page_title="AI ModelBench", page_icon="🧪", layout="wide")


def setting(name, default=""):
    """Read from Streamlit secrets first, then environment variables."""
    try:
        if name in st.secrets:
            return st.secrets[name]
    except FileNotFoundError:
        pass
    return os.getenv(name, default)


@st.cache_data(ttl=3600)
def free_models():
    return providers.list_openrouter_free_models()


keys = {"Gemini": setting("GEMINI_API_KEY"), "OpenRouter": setting("OPENROUTER_API_KEY")}
MAX_CALLS = int(setting("MAX_CALLS_PER_SESSION", 40))
ACCESS_CODE = str(setting("APP_ACCESS_CODE"))

st.session_state.setdefault("records", [])
st.session_state.setdefault("calls", 0)

st.title("🧪 AI ModelBench")
st.caption("Compare two language models on identical tasks.")

if ACCESS_CODE:
    entered = st.sidebar.text_input("Access code", type="password")
    if not hmac.compare_digest(entered.encode(), ACCESS_CODE.encode()):
        st.info("Enter the access code in the sidebar to run the app.")
        st.stop()


def pick_model(label, default_provider, default_model=0):
    st.sidebar.subheader(label)
    provider = st.sidebar.selectbox("Provider", ["Gemini", "OpenRouter"],
                                    index=0 if default_provider == "Gemini" else 1,
                                    key=f"{label}-provider")
    options = providers.GEMINI_MODELS if provider == "Gemini" else free_models()
    model = st.sidebar.selectbox("Model", options,
                                 index=min(default_model, len(options) - 1),
                                 key=f"{label}-model-{provider}")
    return provider, model


model_a = pick_model("Model A", "Gemini")
model_b = pick_model("Model B", "OpenRouter")
st.sidebar.divider()
use_judge = st.sidebar.checkbox("Add AI-judge scores (uses 2 extra calls per task)")
judge = pick_model("Judge", "Gemini", 1) if use_judge else None
st.sidebar.caption(f"API requests used this session: {st.session_state.calls}/{MAX_CALLS}")
for name, value in keys.items():
    if not value:
        st.sidebar.warning(f"{name} key is missing.")


def call(provider, model, prompt, system):
    result = providers.call_model(provider, model, prompt, system, keys)
    st.session_state.calls += max(1, len(result.attempts) + (1 if result.ok else 0))
    return result


def run_task(task):
    """Run one task on both models and save two records."""
    run_id = uuid.uuid4().hex[:8]
    for slot, (provider, model) in (("A", model_a), ("B", model_b)):
        result = call(provider, model, task.full_prompt(), SYSTEM_PROMPT)
        checks = evaluator.run_checks(task, result.text) if result.ok else []
        scores, judge_model, judge_error = None, "", ""
        if judge and result.ok:
            prompt = evaluator.build_judge_prompt(task.full_prompt(), result.text,
                                                  task.kind == "code")
            verdict = call(*judge, prompt, "You are a strict, fair grader.")
            scores = evaluator.parse_judge(verdict.text) if verdict.ok else None
            judge_model = verdict.actual_model
            if not scores:
                judge_error = verdict.error or "Judge reply was not valid JSON."
        st.session_state.records.append({
            "run_id": run_id, "slot": slot,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "task_id": task.id, "task_title": task.title, "category": task.category,
            "prompt": task.full_prompt(), "provider": provider,
            "requested_model": model, "actual_model": result.actual_model,
            "fallback_used": result.fallback_used, "attempts": result.attempts,
            "latency_s": result.latency_s, "response": result.text, "error": result.error,
            "checks": checks, "passed": sum(c["passed"] for c in checks), "total": len(checks),
            "judge": scores, "judge_model": judge_model, "judge_error": judge_error,
            "human_rating": None,
        })
    return run_id


def budget_ok(tasks):
    needed = tasks * (4 if judge else 2)
    if st.session_state.calls + needed > MAX_CALLS:
        st.error("Session request limit reached. This protects the free API quota.")
        return False
    return True


def show_record(record):
    st.subheader(f"Model {record['slot']}")
    if record["error"]:
        st.error(record["error"])
        return
    st.caption(f"Served by `{record['actual_model']}` in {record['latency_s']} s")
    if record["fallback_used"]:
        st.warning(f"Fallback used. You asked for {record['requested_model']}.")
    if record["total"]:
        st.metric("Automated checks passed", f"{record['passed']}/{record['total']}")
        for item in record["checks"]:
            st.write(("✅ " if item["passed"] else "❌ ") + item["name"],
                     f"({item['detail']})" if item["detail"] else "")
    else:
        st.info("No automated checks for custom tasks.")
    if record["judge"]:
        st.metric("AI-judge opinion (unverified)", f"{record['judge']['average']}/100")
        for flag in record["judge"]["hallucination_flags"]:
            st.warning("Possible hallucination: " + safe_markdown(flag))
    elif record["judge_error"]:
        st.warning("Judge unavailable: " + record["judge_error"])
    with st.container(height=420, border=True):
        st.markdown(safe_markdown(record["response"]))
    rating = st.feedback("stars", key=f"rate-{record['run_id']}-{record['slot']}")
    if rating is not None:
        record["human_rating"] = rating + 1


compare, suite, report, about = st.tabs(
    ["Compare", "Benchmark suite", "Results & report", "About & limitations"])

with compare:
    choices = ["Custom task"] + [f"{t.id} - {t.category}: {t.title}" for t in TASKS]
    choice = st.selectbox("Task", choices, index=1)
    if choice == "Custom task":
        custom = st.text_area("Your task", max_chars=4000, height=140)
        task = Task("X", "Custom", "Custom task", custom, "open")
    else:
        task = TASKS[choices.index(choice) - 1]
        st.code(task.full_prompt(), language=None, wrap_lines=True)
    if st.button("Run comparison", type="primary"):
        problem = validate_prompt(task.prompt)
        if problem:
            st.error(problem)
        elif budget_ok(1):
            with st.spinner("Asking both models..."):
                st.session_state.last_run = run_task(task)
            st.rerun()
    latest = [r for r in st.session_state.records
              if r["run_id"] == st.session_state.get("last_run")]
    if latest:
        st.divider()
        st.markdown(f"**Results for {latest[0]['task_id']}: {latest[0]['task_title']}**")
        for column, record in zip(st.columns(2), latest):
            with column:
                show_record(record)

with suite:
    st.write("Run every task in one category on both models.")
    category = st.selectbox("Category", ["Cybersecurity", "Coding", "Reasoning"])
    batch = [t for t in TASKS if t.category == category]
    st.caption(f"{len(batch)} tasks, about {len(batch) * (4 if judge else 2)} API requests.")
    if st.button("Run suite", type="primary") and budget_ok(len(batch)):
        bar = st.progress(0.0, text="Starting...")
        for number, item in enumerate(batch, start=1):
            bar.progress((number - 1) / len(batch), text=f"Running {item.id}: {item.title}")
            run_task(item)
        bar.progress(1.0, text="Finished. Open 'Results & report'.")
        st.success("Suite finished.")

with report:
    records = st.session_state.records
    if not records:
        st.info("Run a comparison first.")
    else:
        table = reporting.summarise(records)
        st.dataframe(table, hide_index=True, width="stretch")
        st.write(reporting.recommendation(records))

        for column, title in (("check_pass_%", "Automated check pass rate (%)"),
                              ("avg_latency_s", "Average latency (seconds, lower is better)"),
                              ("ai_judge_avg", "AI-judge average (opinion, not accuracy)")):
            data = table.dropna(subset=[column])
            if not data.empty:
                st.plotly_chart(px.bar(data, x="model", y=column, color="model", title=title),
                                width="stretch")

        judged = [{"model": r["actual_model"], "criterion": c, "score": r["judge"][c]}
                  for r in records if r["judge"] for c in evaluator.CRITERIA
                  if r["judge"][c] is not None]
        if judged:
            means = pd.DataFrame(judged).groupby(["model", "criterion"], as_index=False)["score"].mean()
            st.plotly_chart(px.bar(means, x="criterion", y="score", color="model",
                                   barmode="group", title="AI-judge scores by criterion"),
                            width="stretch")

        one, two, three = st.columns(3)
        one.download_button("Download report (.md)", reporting.markdown_report(records),
                            "modelbench_report.md", "text/markdown")
        two.download_button("Download CSV", reporting.to_csv(records),
                            "modelbench_results.csv", "text/csv")
        three.download_button("Download raw JSON", json.dumps(records, indent=2),
                              "modelbench_results.json", "application/json")
        if st.button("Clear results"):
            st.session_state.records = []
            st.rerun()

with about:
    st.markdown("""
**Evidence types, kept separate on purpose**

- **Automated checks:** reference answers and labels, plus static code checks.
  Code is never executed by this app.
- **AI judge:** another model's opinion. It can be wrong or favour its own style.
- **Human rating:** your own 1 to 5 stars.

**Limitations:** 11 small tasks, one attempt each, free-tier models that change over time.
Results are not a general model ranking.

**Privacy:** prompts go to Google and/or OpenRouter. Free tiers may use them to
improve services, so never enter personal, confidential or secret data.
""")


