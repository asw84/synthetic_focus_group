"""LiteLLM wrapper — unified LLM interface."""

import litellm
from app.config import get_settings

settings = get_settings()

# Suppress litellm logging noise
litellm.suppress_debug_info = True


async def call_llm(
    prompt: str,
    system: str = "",
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 1000,
) -> tuple[str, int]:
    """Call LLM via LiteLLM. Returns (response_text, total_tokens)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    model = model or settings.agent_llm

    response = await litellm.acompletion(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    text = response.choices[0].message.content or ""
    tokens = response.usage.total_tokens if response.usage else 0
    return text, tokens


async def call_cheap(prompt: str, system: str = "", temperature: float | None = None) -> tuple[str, int]:
    """Cheap model for agents — MiniMax M2.5."""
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
