"""Run the unit tests on model-written code, on YOUR computer, after YOU read it.

Usage:  python verify_locally.py modelbench_results.json
This is NOT a sandbox. Only answer 'y' for short code that you understand.
"""
import json
import os
import subprocess
import sys
import tempfile

from benchmarks import TASKS
from evaluator import extract_code


def run_tests(code, task, timeout=5):
    """Return (passed, total, message)."""
    total = len(task.tests)
    runner = code + "\n\n" + "\n".join([
        "_passed = 0",
        f"for _args, _want in {task.tests!r}:",
        "    try:",
        f"        _passed += {task.function_name}(*_args) == _want",
        "    except Exception:",
        "        pass",
        "print('RESULT', _passed)",
    ])
    env = {k: os.environ[k] for k in ("SYSTEMROOT",) if k in os.environ}  # no API keys
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "candidate.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(runner)
        try:
            done = subprocess.run([sys.executable, "-I", path], capture_output=True,
                                  text=True, timeout=timeout, cwd=folder, env=env)
        except subprocess.TimeoutExpired:
            return 0, total, "timed out"
    for line in reversed(done.stdout.splitlines()):
        if line.startswith("RESULT "):
            return int(line.split()[1]), total, "ok"
    return 0, total, "code crashed"


def main(path):
    with open(path, encoding="utf-8") as handle:
        records = json.load(handle)
    tasks = {t.id: t for t in TASKS if t.kind == "code"}
    for record in records:
        task = tasks.get(record["task_id"])
        code = extract_code(record["response"]) if task else ""
        if not code:
            continue
        print(f"\n===== {task.id} by {record['actual_model']} =====\n{code}")
        if input("Run the tests on this code? [y/N] ").strip().lower() != "y":
            continue
        passed, total, message = run_tests(code, task)
        print(f"Unit tests passed: {passed}/{total} ({message})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python verify_locally.py modelbench_results.json")
    main(sys.argv[1])
