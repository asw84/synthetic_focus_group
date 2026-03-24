"""Report Generator — transforms analysis + actions into Markdown report."""

from app.llm import call_smart

REPORT_SYSTEM = """Ты — профессиональный аналитик маркетинговых исследований.
Твоя задача — писать структурированные аналитические отчёты на русском языке.
Используй Markdown-форматирование, эмодзи и таблицы для наглядности.
НИКОГДА не пиши свои мысли, рассуждения или план работы.
СРАЗУ начинай с заголовка отчёта. Не используй вводных фраз вроде "Давайте создадим" или "Вот отчёт".
Пиши ТОЛЬКО на русском языке."""

REPORT_PROMPT = """Напиши профессиональный аналитический отчёт фокус-группы в формате Markdown.

ИСХОДНЫЙ ДОКУМЕНТ (фрагмент):
{document_excerpt}

МЕТРИКИ АНАЛИЗА:
{analysis_json}

КЛЮЧЕВЫЕ ВЫСКАЗЫВАНИЯ УЧАСТНИКОВ:
{highlights}

УЧАСТНИКИ (всего {total_agents}, раундов: {total_rounds}, ранняя остановка: {early_stopped}):
{agents_table}

Структура отчёта (СТРОГО следуй этой структуре):

# 📊 Отчёт синтетической фокус-группы

## 🎯 Параметры симуляции
Таблица: количество агентов, раунды, early stop.

## 📈 Ключевые метрики
Risk Score, Sentiment, Virality, Controversy — с визуальными индикаторами 🔴🟡🟢.
Таблица распределения тональности (позитив / негатив / нейтрал).

## 🔍 Ключевые находки
3-5 находок с прямыми цитатами участников (выделяй цитаты через > блоки).

## ⚠️ Топ рисков
2-3 риска с цитатами участников и оценкой серьёзности.

## 📅 Хронология обсуждения
Краткое описание эволюции мнений по раундам. Кто менял позицию и почему.

## ✅ Рекомендации
3-5 конкретных actionable рекомендаций с обоснованием.

## 📋 Приложение: участники
Таблица всех активных участников с их ролями, начальной и финальной позицией.

ВАЖНО:
- Пиши ТОЛЬКО на русском языке
- Используй реальные имена участников из данных (НЕ "Person 1", а настоящие имена)
- Цитируй конкретные высказывания участников
- Начинай СРАЗУ с заголовка "# 📊 Отчёт синтетической фокус-группы"
- НЕ пиши вступление, план или рассуждения"""


async def generate_report(
    document_text: str,
    analysis: dict,
    actions: list[dict],
    agents: list[dict],
    total_rounds: int,
    early_stopped: bool,
) -> tuple[str, int]:
    """Generate Markdown report from analysis and actions.
    
    Returns (markdown_text, tokens_used).
    """
    import json

    # Select most impactful actions for highlights
    non_observe = [a for a in actions if a.get("action_type") != "observe"]
    highlights = _select_highlights(non_observe)

    # Agent summary for appendix
    agent_table = _format_agent_table(agents, actions)

    response, tokens = await call_smart(
        prompt=REPORT_PROMPT.format(
            document_excerpt=document_text[:2000],
            analysis_json=json.dumps(analysis, ensure_ascii=False, indent=2),
            highlights=highlights,
            agents_table=agent_table,
            total_agents=len(agents),
            total_rounds=total_rounds,
            early_stopped="Да" if early_stopped else "Нет",
        ),
        system=REPORT_SYSTEM,
        temperature=0.4,
    )

    # Clean up any chain-of-thought leakage
    response = _clean_report(response)

    # Append agent table if not already included
    if "## Приложение" not in response and "## 📋" not in response:
        response += f"\n\n## 📋 Приложение: участники\n\n{agent_table}"

    return response, tokens


def _clean_report(text: str) -> str:
    """Remove chain-of-thought and meta-commentary from LLM output."""
    lines = text.split("\n")
    cleaned = []
    started = False
    
    for line in lines:
        # Skip everything before the first heading
        if not started:
            if line.strip().startswith("#"):
                started = True
                cleaned.append(line)
            continue
        cleaned.append(line)
    
    result = "\n".join(cleaned) if cleaned else text
    
    # Remove common LLM preambles
    preambles = [
        "Вот отчёт", "Давайте создадим", "Я создам", "Подготовлю",
        "Here is", "Let me", "I'll create", "Based on the",
        "The user wants", "I will generate",
    ]
    for p in preambles:
        if result.strip().startswith(p):
            # Find first heading
            idx = result.find("#")
            if idx > 0:
                result = result[idx:]
            break
    
    return result.strip()


def _select_highlights(actions: list[dict], max_count: int = 20) -> str:
    """Select most notable actions for the report."""
    # Prompt-leak patterns to filter out
    LEAK_PATTERNS = [
        "мне нужно отреагировать как",
        "мне нужно ответить как",
        "я должен ответить как",
        "я должна ответить как",
        "как [имя]",
        "мне нужно реагировать",
        "в роли ",
        "я играю роль",
    ]

    scored = []
    for a in actions:
        content = a.get("content", "")
        # Skip prompt leaks
        content_lower = content.lower()
        if any(p in content_lower for p in LEAK_PATTERNS):
            # Try to salvage content after the leak
            for p in LEAK_PATTERNS:
                idx = content_lower.find(p)
                if idx >= 0:
                    # Find end of leaked part (usually ends with period or newline)
                    rest = content[idx:]
                    dot_idx = rest.find(".")
                    if dot_idx > 0 and dot_idx < len(rest) - 1:
                        content = content[:idx] + rest[dot_idx + 1:].strip()
                    else:
                        content = content[:idx].strip()
                    break
            if len(content) < 10:
                continue

        score = 0
        if a.get("sentiment") == "negative":
            score += 3
        if a.get("sentiment") == "positive":
            score += 1
        if a.get("action_type") == "reply":
            score += 2
        if content and len(content) > 50:
            score += 1
        scored.append((score, {**a, "content": content}))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [a for _, a in scored[:max_count]]

    lines = []
    for a in top:
        name = a.get("agent_name", "Unknown")
        sentim = a.get("sentiment", "?")
        content = a.get("content", "")[:200]
        rnd = a.get("round_num", 0)
        lines.append(f"[R{rnd}] {name} ({sentim}): {content}")

    return "\n".join(lines)


def _format_agent_table(agents: list[dict], actions: list[dict]) -> str:
    """Format agent summary as Markdown table. Exclude silent observers with 0 messages."""
    lines = ["| Имя | Роль | Нач. позиция | Сообщений |", "|-----|------|-------------|-----------|"]

    for ag in agents:
        agent_actions = [a for a in actions if a.get("agent_id") == ag.get("id") and a.get("action_type") not in ("observe", None)]
        activity = len(agent_actions)
        # Skip silent observers with 0 messages
        if activity == 0:
            continue
        stance = ag.get("initial_stance", "neutral")
        stance_emoji = {"positive": "🟢", "negative": "🔴", "neutral": "⚪", "curious": "🟡"}.get(stance, "⚪")
        lines.append(f"| {ag.get('name', '?')} | {ag.get('role', '?')} | {stance_emoji} {stance} | {activity} |")

    return "\n".join(lines)
