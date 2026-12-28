# AI ModelBench

Compare two language models on identical coding, reasoning and cybersecurity tasks.

**Live demo:** https://ai-modelbench-beeampxiram6p6zxjqgyuf.streamlit.app/

![Comparison screen](docs/compare.png)
![Results and charts](docs/results.png)

## Features
- Gemini and OpenRouter free models, side by side
- Visible fallback when a model is rate-limited or unavailable
- Automated checks against reference answers and static code checks
- Optional AI-judge scores, clearly labelled as opinion
- Charts and Markdown, CSV and JSON reports
- Local unit-test runner for model-written code

## How evaluation works
| Evidence | What it shows | What it does not show |
|---|---|---|
| Reference answer or label | Matches the developer's answer key | General ability |
| Static code checks | Parses, right function, docstring, no risky calls | That the code works |
| `verify_locally.py` | Unit tests passed on your machine | Correctness beyond those tests |
| AI judge | Another model's opinion | Verified accuracy |

## Run locally (Python 3.12)
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env           # then add your own keys
streamlit run app.py
```

## Test
```bash
python -m pytest -q
```

## Project structure
- `app.py` user interface
- `providers.py` API calls and fallback
- `benchmarks.py` tasks and reference answers
- `evaluator.py` checks and judge parsing
- `reporting.py` summaries and exports
- `security.py` input and output safety helpers
- `verify_locally.py` local unit tests

## Security
Keys are read from environment variables or Streamlit secrets and are never committed.
Model-written code is not executed by the web app. Do not submit private data.

## Limitations
Small task set, single attempt per task, changing free models, and a per-session
request limit that resets when the page is reloaded.

## Author
Inaya Shahid. Built with AI assistance; MIT licensed.
