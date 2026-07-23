"""
LLM connection — Google Gemini via google-genai SDK with Google Search grounding.

Model is selected via the GEMINI_SEARCH_MODEL or GEMINI_MODEL env var
(defaults to gemini-2.5-flash).
Plain calls use ThinkingLevel.MINIMAL by default to minimise latency and cost.

Available text-generation models (pass exact string to GEMINI_MODEL or model=):

  Gemini models with Google Search grounding
    gemini-3.1-flash-lite          — fast, inexpensive default
    gemini-3.5-flash-lite            — stronger, inexpensive
    gemini-3.6-flash          — best for search and grounding

Reference:
https://ai.google.dev/gemini-api/docs/generate-content/google-search?generate-content=true
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_MODEL = "gemini-3.1-flash-lite"

_THINKING_MINIMAL = types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL)


def get_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)


def _resolve_model(model: str | None) -> str:
    return (
        model
        or os.environ.get("GEMINI_SEARCH_MODEL")
        or os.environ.get("GEMINI_MODEL")
        or DEFAULT_MODEL
    )


def _google_search_tool() -> types.Tool:
    return types.Tool(google_search=types.GoogleSearch())


def _value(obj: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(obj, dict) and name in obj:
            return obj[name]
        if hasattr(obj, name):
            return getattr(obj, name)
    return default


def _grounding_metadata(response: Any) -> Any:
    candidates = _value(response, "candidates", default=[]) or []
    candidate = candidates[0] if candidates else None
    return _value(candidate, "grounding_metadata", "groundingMetadata")


def _web_search_queries(metadata: Any) -> list[str]:
    return list(
        _value(metadata, "web_search_queries", "webSearchQueries", default=[]) or []
    )


def _grounding_chunks(metadata: Any) -> list[Any]:
    return _value(metadata, "grounding_chunks", "groundingChunks", default=[]) or []


def _chunk_web(chunk: Any) -> Any:
    return _value(chunk, "web", default={}) or {}


def generate(
    prompt: str,
    model: str | None = None,
    enable_google_search: bool = False,
) -> str:
    """
    Send a prompt to Gemini and return the text response.

    Model priority:
      1. `model` argument (explicit call-site override)
      2. GEMINI_SEARCH_MODEL env var
      3. GEMINI_MODEL env var
      4. DEFAULT_MODEL (gemini-3.1-flash-lite)
    """
    client = get_client()
    config = types.GenerateContentConfig(
        thinking_config=_THINKING_MINIMAL,
    )
    if enable_google_search:
        config = types.GenerateContentConfig(
            tools=[_google_search_tool()],
        )
    response = client.models.generate_content(
        model=_resolve_model(model),
        contents=prompt,
        config=config,
    )
    if response.text is None:
        raise ValueError(f"Gemini ({_resolve_model(model)}) returned an empty response")
    return response.text


def generate_with_google_search(prompt: str, model: str | None = None) -> Any:
    """
    Send a prompt with the Google Search grounding tool enabled.

    The model decides when to search. If it does, grounding metadata can include
    web search queries, grounding chunks, and citation supports.
    """
    client = get_client()
    response = client.models.generate_content(
        model=_resolve_model(model),
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[_google_search_tool()],
        ),
    )
    if response.text is None:
        raise ValueError(f"Gemini ({_resolve_model(model)}) returned an empty response")
    return response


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


if __name__ == "__main__":
    resolved = _resolve_model(None)
    print(f"Testing Google Search grounding with model: {resolved}")
    result = generate_with_google_search(
        "Use Google Search to answer: what is today's date and one current top AI news headline?"
    )
    print(f"Response: {result.text}")

    metadata = _grounding_metadata(result)
    queries = _web_search_queries(metadata)
    if queries:
        print("\nSearch queries:")
        for query in queries:
            print(f"- {query}")

    chunks = _grounding_chunks(metadata)
    if chunks:
        print("\nSources:")
        for index, chunk in enumerate(chunks, start=1):
            web = _chunk_web(chunk)
            title = _value(web, "title", default="Untitled source")
            uri = _value(web, "uri", default="")
            print(f"{index}. {title}: {uri}")
