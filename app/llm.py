import logging
import os
import time

from openai import OpenAI, APIStatusError, APIConnectionError, APITimeoutError

logger = logging.getLogger("documind")

DEFAULT_SYSTEM_PROMPT = "You are DocuMind, a helpful assistant."
PRIMARY_MODEL = "gemini-3.8-flash"
RETRYABLE_STATUS = (429, 500, 502, 503, 504)


class LLMTimeout(Exception):
    """Sab models ne time par jawab nahi diya. status_code 504 hone se main.py ise 503 "busy" message bana deta hai."""
    status_code = 504


def get_gemini_client():
    client = OpenAI(
        api_key=os.getenv("GEMINI_API_KEY"),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        timeout=30.0,      # kabhi infinite loading nahi: 30s mein jawab na aaye to error
        max_retries=0,     # retry hum khud karte hain (models ke beech + main.py mein)
    )
    return client


def _models():
    """Primary model, phir .env ke GEMINI_FALLBACK_MODELS (comma separated) jinhe busy hone par try kiya jaata hai."""
    models = [os.getenv("GEMINI_MODEL", PRIMARY_MODEL).strip()]
    for name in os.getenv("GEMINI_FALLBACK_MODELS", "").split(","):
        name = name.strip()
        if name and name not in models:
            models.append(name)
    return models


def _ask_gemini(prompt, system_prompt):
    client = get_gemini_client()
    last_error = None

    for model_name in _models():
        try:
            options = {}
            # Optional: thinking models dheeme hote hain. .env mein GEMINI_REASONING_EFFORT=low (ya none) se tez ho sakte hain.
            effort = os.getenv("GEMINI_REASONING_EFFORT", "").strip()
            if effort:
                options["reasoning_effort"] = effort

            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0,
                **options,
            )
            return response.choices[0].message.content or ""
        except APIStatusError as error:
            last_error = error
            # Busy ya model-not-found: agla model try karo. Baaki errors (jaise galat key) seedha upar.
            if error.status_code in RETRYABLE_STATUS or error.status_code == 404:
                logger.warning("Model %s failed with %s, trying next model", model_name, error.status_code)
                continue
            raise
        except (APITimeoutError, APIConnectionError) as error:
            last_error = error
            logger.warning("Connection problem with model %s, trying next model", model_name)
            time.sleep(1)
            continue

    if isinstance(last_error, (APITimeoutError, APIConnectionError)):
        raise LLMTimeout("The AI service did not respond in time.") from last_error
    raise last_error


def ask_llm(provider_name, prompt, system_prompt=DEFAULT_SYSTEM_PROMPT):
    if provider_name == "gemini":
        return _ask_gemini(prompt, system_prompt)
    else:
        raise ValueError("Unknown LLM provider: " + provider_name)