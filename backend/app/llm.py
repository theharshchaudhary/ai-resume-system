"""The one place that talks to an AI model.

Every agent calls `chat(messages)`. Which model answers depends on AI_PROVIDER in
backend/.env (chosen on the /setup page):

- "ollama": a local model on this computer. Private: resumes never leave the machine.
- a cloud API (OpenAI, Groq, Gemini, xAI Grok, OpenRouter, Claude, or any other
  OpenAI-compatible API). Works on laptops that can't run a local model, but the
  resume text is sent to that company, so the app is no longer fully private.

If the AI can't be reached, `chat` raises LLMUnavailable and each agent falls back to
its rule-based result, so an analysis still finishes (with simpler wording).
"""
import time

from app.config import settings
from app.constants import LLM_MAX_RETRIES, LLM_RETRY_DELAY
from app.utils.logger import log_error

# kind: how we talk to it. model: default when AI_MODEL is empty.
PROVIDERS = {
    "ollama": {
        "label": "Ollama (local, private, free)",
        "kind": "ollama",
        "model": "llama3.2",
    },
    "groq": {
        "label": "Groq (free tier, fast)",
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "key_url": "https://console.groq.com/keys",
    },
    "gemini": {
        "label": "Google Gemini (free tier)",
        "kind": "openai",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.5-flash",
        "key_url": "https://aistudio.google.com/apikey",
    },
    "openai": {
        "label": "OpenAI (GPT)",
        "kind": "openai",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4.1-mini",
        "key_url": "https://platform.openai.com/api-keys",
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "kind": "anthropic",
        "model": "claude-opus-5-5",
        "key_url": "https://platform.claude.com/settings/keys",
    },
    "xai": {
        "label": "xAI (Grok)",
        "kind": "openai",
        "base_url": "https://api.x.ai/v1",
        "model": "grok-3-mini",
        "key_url": "https://console.x.ai",
    },
    "openrouter": {
        "label": "OpenRouter (many models, one key)",
        "kind": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.3-70b-instruct",
        "key_url": "https://openrouter.ai/keys",
    },
    "custom": {
        "label": "Other OpenAI-compatible API",
        "kind": "openai",
        "base_url": "",
        "model": "",
    },
}

# Claude models that support the server-side refusal fallback.
_CLAUDE_FALLBACK_MODELS = {
    "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5",
    "claude-fable-5-1", "claude-fable-5-2",
}


class LLMUnavailable(Exception):
    """The configured AI could not answer. Callers fall back to rule-based output."""


def provider() -> dict:
    return PROVIDERS.get(settings.AI_PROVIDER, PROVIDERS["ollama"])


def model_name() -> str:
    return settings.AI_MODEL.strip() or provider()["model"]


def is_local() -> bool:
    return provider()["kind"] == "ollama"


def describe() -> dict:
    """Public, key-free summary for the UI (banner, setup page)."""
    p = provider()
    return {
        "provider": settings.AI_PROVIDER if settings.AI_PROVIDER in PROVIDERS else "ollama",
        "label": p["label"],
        "model": model_name(),
        "local": is_local(),
    }


# ─── Providers ────────────────────────────────────────────────────────────────

def _chat_ollama(messages: list, model: str) -> str:
    from ollama import Client

    client = Client(host=settings.OLLAMA_BASE_URL)
    last_error = None
    for attempt in range(LLM_MAX_RETRIES):
        try:
            response = client.chat(model=model, messages=messages)
            return response["message"]["content"].strip()
        except Exception as e:  # connection refused, model missing, ...
            last_error = e
            if attempt < LLM_MAX_RETRIES - 1:
                time.sleep(LLM_RETRY_DELAY)
    raise LLMUnavailable(f"Ollama: {last_error}")


def _chat_openai_compatible(messages: list, model: str, max_tokens: int) -> str:
    import openai

    base_url = provider().get("base_url") or settings.AI_BASE_URL
    if not base_url:
        raise LLMUnavailable("No API URL set for the custom provider")
    client = openai.OpenAI(api_key=settings.AI_API_KEY or "none", base_url=base_url,
                           timeout=120, max_retries=2)
    try:
        response = client.chat.completions.create(model=model, messages=messages,
                                                  max_tokens=max_tokens)
    except openai.AuthenticationError as e:
        raise LLMUnavailable("The API key was rejected") from e
    except openai.NotFoundError as e:
        raise LLMUnavailable(f"Model '{model}' was not found at this provider") from e
    except openai.RateLimitError as e:
        raise LLMUnavailable("Rate limit or quota reached, try again later") from e
    except openai.APIConnectionError as e:
        raise LLMUnavailable("Could not connect to the API (check internet)") from e
    except openai.APIStatusError as e:
        raise LLMUnavailable(f"API error {e.status_code}") from e
    return (response.choices[0].message.content or "").strip()


def _chat_anthropic(messages: list, model: str, max_tokens: int) -> str:
    import anthropic

    # Claude takes the system prompt separately from the conversation.
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    convo = [{"role": m["role"], "content": m["content"]}
             for m in messages if m["role"] in ("user", "assistant")]

    client = anthropic.Anthropic(api_key=settings.AI_API_KEY or None, timeout=120, max_retries=2)
    params = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": convo,
        "output_config": {"effort": "medium"},
    }
    if system:
        params["system"] = system
    try:
        if model in _CLAUDE_FALLBACK_MODELS:
            # If a safety filter declines (it can misfire on resume text), the API
            # retries on a fallback model inside the same call.
            response = client.beta.messages.create(
                **params, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        else:
            response = client.messages.create(**params)
    except anthropic.AuthenticationError as e:
        raise LLMUnavailable("The API key was rejected") from e
    except anthropic.NotFoundError as e:
        raise LLMUnavailable(f"Model '{model}' was not found") from e
    except anthropic.RateLimitError as e:
        raise LLMUnavailable("Rate limit or quota reached, try again later") from e
    except anthropic.APIStatusError as e:
        raise LLMUnavailable(f"API error {e.status_code}") from e
    except anthropic.APIConnectionError as e:
        raise LLMUnavailable("Could not connect to the API (check internet)") from e

    if response.stop_reason == "refusal":
        raise LLMUnavailable("The model declined this request")
    return "".join(b.text for b in response.content if b.type == "text").strip()


# ─── Public API ───────────────────────────────────────────────────────────────

def chat(messages: list, *, tag: str = "LLM", max_tokens: int = 4000) -> str:
    """Send a chat (list of {"role", "content"}) and return the reply text.
    Raises LLMUnavailable if the configured AI can't answer."""
    kind = provider()["kind"]
    model = model_name()
    try:
        if kind == "ollama":
            return _chat_ollama(messages, model)
        if kind == "anthropic":
            # Claude's adaptive thinking shares max_tokens with the answer: leave room.
            return _chat_anthropic(messages, model, max(max_tokens, 16000))
        return _chat_openai_compatible(messages, model, max_tokens)
    except LLMUnavailable as e:
        log_error(f"[{tag}] AI unavailable ({settings.AI_PROVIDER}/{model})", e)
        raise


def test_connection() -> dict:
    """Used by the setup page's "Test connection" button."""
    started = time.time()
    try:
        reply = chat([{"role": "user", "content": "Reply with the single word: OK"}],
                     tag="Setup", max_tokens=20)
        return {"ok": True, "message": f"Connected. The model replied: {reply[:60]!r}",
                "seconds": round(time.time() - started, 1)}
    except LLMUnavailable as e:
        return {"ok": False, "message": str(e), "seconds": round(time.time() - started, 1)}


def crewai_llm():
    """The same provider, in the form CrewAI expects (used by app/crew.py)."""
    from crewai import LLM

    kind = provider()["kind"]
    model = model_name()
    if kind == "ollama":
        return LLM(model=f"ollama/{model}", base_url=settings.OLLAMA_BASE_URL)
    if kind == "anthropic":
        return LLM(model=f"anthropic/{model}", api_key=settings.AI_API_KEY, max_tokens=16000)
    base_url = provider().get("base_url") or settings.AI_BASE_URL
    # CrewAI's LLM() only routes known OpenAI model names to its OpenAI client
    # (anything else needs litellm), so build that client directly: it speaks
    # to any OpenAI-compatible API (Groq, Gemini, Grok, OpenRouter...).
    from crewai.llms.providers.openai.completion import OpenAICompletion
    return OpenAICompletion(model=model, provider="openai", base_url=base_url or None,
                            api_key=settings.AI_API_KEY or "none")


def crewai_llm_safe():
    """crewai_llm(), but never fails: a bad setting must not stop the app from
    starting (the /setup page is how you fix it). Falls back to the Ollama form."""
    try:
        return crewai_llm()
    except Exception as e:
        log_error("CrewAI could not use the configured AI; using the Ollama form", e)
        from crewai import LLM
        return LLM(model="ollama/llama3.2", base_url=settings.OLLAMA_BASE_URL)
