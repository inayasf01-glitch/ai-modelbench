
# AI ModelBench

AI ModelBench is a comparative evaluation platform for assessing two language models on identical coding, reasoning, and cybersecurity tasks.

The project explores how model responses can be evaluated through reference-based validation, static code analysis, optional AI judging, and local unit testing.

## Project Demonstration

**[Watch the AI ModelBench Demonstration](docs/AI_ModelBench_Demo.mp4)**

**[Launch the Live Application](https://ai-modelbench-beeampxiram6p6zxjqgyuf.streamlit.app/)**

The demonstration showcases provider configuration, model comparisons, evaluation results, cybersecurity benchmarks, and analytics.

## Screenshots

![Comparison screen](docs/compare.png)

![Results and charts](docs/results.png)

## Features

- Side-by-side comparisons using Gemini and OpenRouter models.
- Identical task inputs for comparative evaluation.
- Visible fallback behavior when a model is rate-limited or unavailable.
- Automated reference-answer and reference-label checks.
- Static code analysis and validation.
- Optional AI-judge scores, clearly identified as model-generated opinions.
- Performance analytics and visualizations.
- Markdown, CSV, and JSON reporting.
- Separate local unit-test runner for evaluating model-written code.
- Input validation and output-safety protections.

## How Evaluation Works

| Evaluation method | What it establishes | What it does not establish |
|---|---|---|
| Reference answer or label | Whether a response matches the developer-defined answer key | General model capability or universal correctness |
| Static code checks | Syntax parsing, expected functions, docstrings, and checks for risky calls | Whether the code executes correctly |
| `verify_locally.py` | Whether candidate code passes configured local unit tests | Correctness beyond those tests |
| Optional AI judge | Another model's assessment of a response | Independently verified accuracy |

The platform separates deterministic checks from AI-generated assessments so evaluation results are not presented as more conclusive than the underlying evidence supports.

## Technical Architecture

| Component | Responsibility |
|---|---|
| `app.py` | Streamlit application interface and workflow |
| `providers.py` | Model-provider API requests and fallback handling |
| `benchmarks.py` | Benchmark tasks and reference answers |
| `evaluator.py` | Evaluation checks and AI-judge response parsing |
| `reporting.py` | Result summaries and report exports |
| `security.py` | Input validation and output-safety helpers |
| `verify_locally.py` | Separate local unit-test execution |

## Testing and Validation

- Automated test suite: 9 passing tests.
- Local verification: 40 assertions passed across 8 candidate responses.
- GitHub Actions workflow for automated testing.

## Security

- API keys are read from environment variables or Streamlit secrets.
- Credentials are not committed to the repository.
- Model-written code is not executed by the web application.
- Local verification executes candidate code separately on the user's machine; it is not a security sandbox.
- Input validation and output-safety measures help reduce unsafe or malformed content.
- Do not submit private or sensitive information.

## Development and Debugging

The development process, significant debugging incidents, testing decisions, security considerations, and engineering lessons are documented in:

**[Development and Debugging Record](docs/development-and-debugging-record.md)**

## Limitations

- Relatively small, developer-defined benchmark task set.
- Single attempt per task.
- Free model availability and behavior can change.
- Provider rate limits and session request limits may affect availability.
- Reference checks and AI-judge assessments have inherent evaluation limitations.

## Run Locally

Requires Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
# Add your own API keys, then run:

streamlit run app.py
```

## Run Tests

```bash
python -m pytest -q
```

## Author

**Inaya Shahid**

Built with AI assistance.

Licensed under the MIT License.
