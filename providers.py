"""Calls to Gemini and OpenRouter, with visible fallback when a model fails."""
import time
from dataclasses import dataclass, field

import requests
from google import genai
from google.genai import errors, types

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]
OPENROUTER_ROUTER = "openrouter/free"
OPENROUTER_URL = "https://openrouter.ai/api/v1"
TIMEOUT_SECONDS = 60
MAX_OUTPUT_TOKENS = 4096


class ProviderError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


@dataclass
class ModelResult:
    provider: str
    requested_model: str
    actual_model: str = ""
    text: str = ""
    latency_s: float = 0.0
    error: str = ""
    fallback_used: bool = False
    attempts: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.error


def redact(message, secrets):
    """Remove API keys from any text before it is shown or saved."""
    for secret in secrets:
        if secret:
            message = message.replace(secret, "[REDACTED]")
    return message[:300]


def _call_gemini(model, prompt, system, api_key):
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000),
    )
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=MAX_OUTPUT_TOKENS,
            ),
        )
    except errors.APIError as exc:
        raise ProviderError(f"Gemini error {exc.code}: {exc.message}", exc.code)
    text = response.text
    if not text:
        raise ProviderError("Gemini returned an empty answer (blocked or cut off).")
    return text, model


def _call_openrouter(model, prompt, system, api_key):
    response = requests.post(
        f"{OPENROUTER_URL}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": MAX_OUTPUT_TOKENS,
        },
        timeout=TIMEOUT_SECONDS,
    )
    try:
        data = response.json()
    except ValueError:
        raise ProviderError("OpenRouter sent a non-JSON reply.", response.status_code)
    if response.status_code != 200 or "error" in data:
        error = data.get("error") or {}
        code = error.get("code") or response.status_code
        raise ProviderError(f"OpenRouter error {code}: {error.get('message', 'unknown')}", code)
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("OpenRouter reply had an unexpected shape.")
    if not text:
        raise ProviderError("OpenRouter returned an empty answer.")
    return text, data.get("model", model)


def fallback_chain(provider, model):
    """The requested model first, then backups from the SAME provider."""
    if provider == "Gemini":
        return [model] + [m for m in GEMINI_MODELS if m != model]
    return [model] if model == OPENROUTER_ROUTER else [model, OPENROUTER_ROUTER]


def call_model(provider, model, prompt, system, keys):
    result = ModelResult(provider=provider, requested_model=model)
    api_key = keys.get(provider, "")
    if not api_key:
        result.error = f"No API key configured for {provider}."
        return result

    caller = _call_gemini if provider == "Gemini" else _call_openrouter
    for candidate in fallback_chain(provider, model):
        start = time.perf_counter()
        try:
            text, actual = caller(candidate, prompt, system, api_key)
        except ProviderError as exc:
            result.attempts.append(f"{candidate}: {redact(str(exc), keys.values())}")
            if exc.status in (401, 403):  # bad key: another model will not help
                break
            continue
        except Exception as exc:  # network errors, timeouts
            result.attempts.append(f"{candidate}: {redact(type(exc).__name__, keys.values())}")
            continue
        result.text = text
        result.actual_model = actual
        result.latency_s = round(time.perf_counter() - start, 2)
        result.fallback_used = candidate != model
        return result

    result.error = " | ".join(result.attempts)
    return result


def list_openrouter_free_models():
    """Live list of free models, so the app does not depend on stale model names."""
    try:
        data = requests.get(f"{OPENROUTER_URL}/models", timeout=15).json()["data"]
        free = sorted(m["id"] for m in data if m["id"].endswith(":free"))
    except Exception:
        free = []
    return [OPENROUTER_ROUTER] + free
