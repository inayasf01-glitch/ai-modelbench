# AI ModelBench — Development and Debugging Record

## 1. Purpose

This document records significant engineering issues encountered during the development of AI ModelBench v1.0, the diagnostic process, corrective actions, and available verification evidence.

It focuses on distinct technical challenges rather than routine development commands or repeated troubleshooting attempts.

## 2. Development Environment

- Operating system: Windows
- Development environment: Visual Studio Code
- Programming language: Python 3.12
- Application framework: Streamlit
- Environment isolation: Python virtual environment (`.venv`)
- Version control: Git and GitHub

## 3. Significant Debugging Incidents

### 3.1 Python Architecture and Dependency Compatibility

**Problem**

During initial environment setup, installation of a dependency involving PyArrow encountered a build failure. The attempted build required Windows native build tools, including `nmake` and a configured C/C++ compiler.

**Diagnosis**

The development environment initially involved an ARM64 Python configuration. The dependency installation path attempted a source build rather than successfully using a compatible prebuilt package.

**Corrective action**

The development environment was moved to an x64 Python 3.12 configuration. A compatible virtual environment was established for the project.

**Verification**

The Python platform configuration was checked using Python's `sysconfig` module. The reported platform was `win-amd64`.

**Evidence**

- Python interpreter and architecture verification.
- Virtual environment configuration.
- Dependency installation results.

### 3.2 PowerShell and Virtual Environment Configuration

**Problem**

PowerShell initially prevented activation of the project's virtual environment because of its script execution policy.

**Diagnosis**

The activation script was being restricted by PowerShell's execution-policy settings rather than by a defect in the Python environment itself.

**Corrective action**

A process-scoped execution-policy adjustment was used to permit activation in the current PowerShell session.

**Verification**

The virtual environment subsequently activated successfully. The active Python interpreter was checked to confirm that it pointed to the project's `.venv`.

**Evidence**

- Successful virtual environment activation.
- Python interpreter path verification.

### 3.3 OpenRouter Authentication and Environment Variable Precedence

**Problem**

OpenRouter authentication did not initially use the API key expected from the project's `.env` configuration. The application environment and `.env` file contained different key values.

**Diagnosis**

The existing environment variable took precedence over the value loaded from `.env`. The default `load_dotenv()` behavior does not override an already-defined environment variable.

**Corrective action**

The dotenv initialization in `app.py` was changed to:

`load_dotenv(override=True)`

This allowed the `.env` value to override an existing environment variable during local development.

**Verification**

The environment configuration was inspected to confirm that the expected key was being loaded. Subsequent provider testing confirmed successful OpenRouter authentication and comparison execution.

Invalid credentials were also tested separately. The provider returned the expected HTTP 401 authentication error.

**Evidence**

- Updated dotenv initialization in `app.py`.
- Environment configuration checks.
- Invalid-credential test.
- Successful subsequent OpenRouter comparison.

**Security note**

Actual API keys and credential values are intentionally excluded from this document.

### 3.4 Git and GitHub Repository Synchronization

**Problem**

The local Git repository and remote GitHub repository contained histories that required reconciliation before the latest project changes could be pushed.

**Diagnosis**

The local and remote commit histories had diverged following changes made to the remote repository.

**Corrective action**

The histories were reconciled using Git rebase. The updated project documentation was then committed and pushed.

**Verification**

The local `master` branch was confirmed to be synchronized with `origin/master`. Git reported that the working tree was clean.

**Evidence**

- Git branch and status output.
- Successful push.
- Repository commit history.

## 4. Application Testing and Validation

### 4.1 Automated Testing

The project uses Pytest for automated testing.

Latest recorded result:

- 9 tests passed.
- No failing tests in the reported run.

### 4.2 Local Candidate-Response Verification

The local verification utility, `verify_locally.py`, was used to evaluate candidate responses against defined assertions.

Latest recorded result:

- 8 candidate responses.
- 40 assertions passed.

This verification is distinct from the application's automated Pytest suite.

### 4.3 Provider Integration Testing

Both Gemini and OpenRouter integrations were tested through the application.

Testing included:

- Successful model comparisons.
- Provider authentication failure.
- Provider fallback behavior.
- Verification of the actual model identifier returned when fallback occurred.

### 4.4 Application Feature Testing

Manual testing covered:

- Coding benchmark comparisons.
- Reasoning and cybersecurity benchmark tasks.
- Custom task input validation.
- Optional AI judge functionality.
- Human response ratings.
- Markdown, CSV, and JSON report exports.
- Clearing comparison results.

## 5. Security and Reliability Implementation

The following defensive and reliability mechanisms are implemented in v1.0:

- API credentials are loaded through environment variables or Streamlit secrets rather than hardcoded into application code.
- Prompt validation rejects empty prompts and prompts exceeding 4,000 characters.
- Markdown sanitization removes remote Markdown image references and HTML image tags from model-generated content.
- CSV export applies formula-injection protection by prefixing string values beginning with spreadsheet formula characters.
- Provider errors and fallback behavior are handled.
- The web application does not execute model-generated code.

The reporting implementation also generates Markdown summaries and recommendations, and supports CSV export. JSON export is implemented separately in app.py.

### Local Execution Boundary

The separate `verify_locally.py` utility executes candidate code in a subprocess using the privileges of the local user.

It is not a security sandbox and must not be represented as one.

## 6. Deployment and Repository Verification

The application was deployed through Streamlit Community Cloud.

The project repository includes:

- Application source code.
- Automated tests.
- GitHub Actions workflow.
- Project documentation.
- Application screenshots.
- README instructions and live application link.

The live application was tested with successful provider comparisons.

## 7. Known Limitations

The v1.0 evaluation results should be interpreted within the scope of the implementation.

- The benchmark suite contains 11 authored tasks.
- Results are based on a limited number of attempts.
- Free model availability and provider behavior can change.
- Provider fallback means the actual model may differ from the originally requested model.
- Optional AI judge results are opinions generated by another model, not objective ground truth.
- The local candidate-code verification utility is not sandboxed.
- Passing automated tests does not establish scientific validity or guarantee the absence of defects.

## 8. Engineering Lessons

The development process highlighted several important engineering practices:

1. Verify interpreter architecture and dependency compatibility before diagnosing package installation failures.
2. Understand environment-variable precedence when applications combine local configuration files and inherited environment variables.
3. Test authentication failures as well as successful API requests.
4. Record actual provider and model behavior rather than assuming requested configurations were honored.
5. Keep automated tests separate from manual integration and feature testing.
6. Reconcile version-control histories carefully and verify repository synchronization after pushing changes.
7. Document security boundaries accurately, particularly when code execution is involved.

---

**Project:** AI ModelBench v1.0
**Repository:** https://github.com/inayasf01-glitch/ai-modelbench
**Application:** https://ai-modelbench-beeampxiram6p6zxjqgyuf.streamlit.app/
