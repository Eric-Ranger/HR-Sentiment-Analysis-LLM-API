import json
import os
import tempfile
from typing import Any, Dict

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from openai import AzureOpenAI, APIError, RateLimitError, APITimeoutError

from .config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_API_VERSION,
)

# Single shared client
client = AzureOpenAI(
    api_key=AZURE_OPENAI_API_KEY,
    api_version=AZURE_OPENAI_API_VERSION,
    azure_endpoint=AZURE_OPENAI_ENDPOINT,
)

def is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (RateLimitError, APITimeoutError)):
        return True
    if isinstance(exc, APIError):
        return getattr(exc, "status_code", None) in (500, 502, 503, 504)
    return False

def safe_load_json(content: str) -> Dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{"); end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = content[start:end+1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
        fd, path = tempfile.mkstemp(prefix="model_output_", suffix=".txt")
        os.close(fd)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        raise ValueError(f"Model returned non-JSON and quick repair failed. Saved raw output to: {path}")

# Decorator you can reuse everywhere
retry_llm = retry(
    retry=retry_if_exception(is_retryable),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    stop=stop_after_attempt(5),
)
