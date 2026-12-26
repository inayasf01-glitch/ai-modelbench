"""Small defensive helpers."""
import re

MAX_PROMPT_CHARS = 4000


def validate_prompt(prompt):
    """Return an error message, or an empty string if the prompt is acceptable."""
    if not prompt or not prompt.strip():
        return "Please enter a task."
    if len(prompt) > MAX_PROMPT_CHARS:
        return f"Task is too long (maximum {MAX_PROMPT_CHARS} characters)."
    return ""


def safe_markdown(text):
    """Remove remote images so model output cannot make the browser call other sites."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "[image removed]", text)
    text = re.sub(r"!\[[^\]]*\]\[[^\]]*\]", "[image removed]", text)
    return re.sub(r"<img\b[^>]*>", "[image removed]", text, flags=re.IGNORECASE)


def safe_csv_cell(value):
    """Stop spreadsheet apps treating model output as a formula."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value
