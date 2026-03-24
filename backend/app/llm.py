"""Direct LLM calls via httpx — lightweight replacement for litellm."""

import logging
import httpx
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# MiniMax uses OpenAI-compatible API
LLM_ENDPOINTS = {
    "minimax": "https://api.minimaxi.chat/v1/chat/completions",
}


def _resolve_provider_model(model_str: str) -> tuple[str, str, str]:
    """Parse 'provider/model' string → (provider, model_name, base_url)."""
    if "/" in model_str:
        provider, model_name = model_str.split("/", 1)
    else:
        provider, model_name = "minimax", model_str

    base_url = LLM_ENDPOINTS.get(provider, LLM_ENDPOINTS["minimax"])
    return provider, model_name, base_url


def _get_api_key(provider: str) -> str:
    """Get API key for provider."""
    key_map = {
        "minimax": settings.minimax_api_key,
    }
    key = key_map.get(provider, settings.minimax_api_key)
    if not key:
        raise ValueError(f"No API key configured for provider: {provider}")
    return key


async def call_llm(
    prompt: str,
    system: str = "",
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 1000,
) -> tuple[str, int]:
    """Call LLM via direct HTTP. Returns (response_text, total_tokens)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    model_str = model or settings.agent_llm
    provider, model_name, base_url = _resolve_provider_model(model_str)
    api_key = _get_api_key(provider)

    payload = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            base_url,
            json=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )
        response.raise_for_status()
        data = response.json()

    text = data["choices"][0]["message"]["content"] or ""
    tokens = data.get("usage", {}).get("total_tokens", 0)
    return text, tokens


async def call_cheap(prompt: str, system: str = "", temperature: float | None = None) -> tuple[str, int]:
    """Cheap model for agents."""
    return await call_llm(
        prompt=prompt,
        system=system,
        model=settings.agent_llm,
        temperature=temperature or settings.agent_temperature,
        max_tokens=settings.agent_max_tokens,
    )


async def call_smart(prompt: str, system: str = "", temperature: float | None = None) -> tuple[str, int]:
    """Smart model for reports and analysis."""
    return await call_llm(
        prompt=prompt,
        system=system,
        model=settings.report_llm,
        temperature=temperature or settings.report_temperature,
        max_tokens=settings.report_max_tokens,
    )
