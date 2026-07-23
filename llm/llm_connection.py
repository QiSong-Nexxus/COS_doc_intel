"""
LLM connection — Google Gemini/Gemma via google-genai SDK.

Model is selected via the GEMINI_MODEL env var (defaults to gemini-2.5-flash).
All calls use ThinkingLevel.MINIMAL by default to minimise latency and cost.

Available text-generation models (pass exact string to GEMINI_MODEL or model=):

  Gemini 3.x (latest)
    gemini-3.1-flash-lite     — frontier-class, fraction of the cost

  Gemma 4 (open weights, served via Google AI Studio)
    gemma-4-31b-it            — 31B dense model
    gemma-4-26b-a4b-it        — 26B mixture-of-experts (4B active)

Reference: https://ai.google.dev/gemini-api/docs/models
"""

import os
import mimetypes

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_MODEL = "gemma-4-31b-it"
DEFAULT_VISION_MODEL = "gemini-2.5-flash"

_THINKING_MINIMAL = types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL)


def get_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)


def _resolve_model(model: str | None) -> str:
    return model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL


def _resolve_vision_model(model: str | None) -> str:
    return (
        model
        or os.environ.get("GEMINI_VISION_MODEL")
        or os.environ.get("GEMINI_MODEL")
        or DEFAULT_VISION_MODEL
    )


def _image_part(path: str) -> types.Part:
    mime_type = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as handle:
        return types.Part.from_bytes(data=handle.read(), mime_type=mime_type)


def _image_contents(prompt: str, image_paths: list[str]):
    return [
        types.Part.from_text(text=prompt),
        *[_image_part(path) for path in image_paths],
    ]


def generate(prompt: str, model: str | None = None) -> str:
    """
    Send a prompt to Gemini and return the text response.

    Model priority:
      1. `model` argument (explicit call-site override)
      2. GEMINI_MODEL env var
      3. DEFAULT_MODEL (gemini-2.5-flash)
    """
    client = get_client()
    response = client.models.generate_content(
        model=_resolve_model(model),
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=_THINKING_MINIMAL,
        ),
    )
    if response.text is None:
        raise ValueError(f"Gemini ({_resolve_model(model)}) returned an empty response")
    return response.text


def generate_json(prompt: str, schema: dict, model: str | None = None) -> str:
    """
    Send a prompt and return a JSON string guaranteed to match `schema`.

    Uses response_mime_type="application/json" + response_schema to force
    the model to output valid structured JSON — no code-fence stripping needed.
    Returns the raw JSON string; call json.loads() to get a dict.
    """
    client = get_client()
    response = client.models.generate_content(
        model=_resolve_model(model),
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=_THINKING_MINIMAL,
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    if response.text is None:
        raise ValueError(f"Gemini ({_resolve_model(model)}) returned an empty response")
    return response.text


def generate_with_images(
    prompt: str,
    image_paths: list[str],
    model: str | None = None,
) -> str:
    """Send a multimodal prompt with local image files and return text."""
    client = get_client()
    resolved_model = _resolve_vision_model(model)
    response = client.models.generate_content(
        model=resolved_model,
        contents=_image_contents(prompt, image_paths),
        config=types.GenerateContentConfig(
            thinking_config=_THINKING_MINIMAL,
        ),
    )
    if response.text is None:
        raise ValueError(f"Gemini ({resolved_model}) returned an empty response")
    return response.text


def generate_json_with_images(
    prompt: str,
    schema: dict,
    image_paths: list[str],
    model: str | None = None,
) -> str:
    """Send a multimodal prompt and return schema-constrained JSON text."""
    client = get_client()
    resolved_model = _resolve_vision_model(model)
    response = client.models.generate_content(
        model=resolved_model,
        contents=_image_contents(prompt, image_paths),
        config=types.GenerateContentConfig(
            thinking_config=_THINKING_MINIMAL,
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    if response.text is None:
        raise ValueError(f"Gemini ({resolved_model}) returned an empty response")
    return response.text


if __name__ == "__main__":
    resolved = os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
    print(f"Testing connection with model: {resolved}")
    result = generate("Hello, which model are you and what is today's date?")
    print(f"Response: {result}")
