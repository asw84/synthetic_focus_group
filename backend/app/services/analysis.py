"""Analysis Engine — LLM zero-shot sentiment, risk, and topic analysis."""

import json
from app.llm import call_smart

ANALYSIS_SYSTEM = """Ты — аналитик маркетинговых исследований.
Анализируешь дискуссии фокус-групп и выдаёшь количественные метрики.
Отвечай ТОЛЬКО валидным JSON, без markdown, без комментариев, без ```."""

ANALYSIS_PROMPT = """Проанализируй лог дискуссии фокус-группы и выдай количественные метрики.

ЛОГ ДИСКУССИИ:
{actions_log}

Всего агентов: {total_agents}
Всего раундов: {total_rounds}
Ранняя остановка: {early_stopped}

Проанализируй и верни JSON-объект (ТОЛЬКО JSON, без пояснений):
{{
  "risk_score": число от 0.0 до 1.0 (насколько рискован контент по реакциям, 0=безопасно, 1=очень рискованно),
  "sentiment_avg": число от -1.0 до 1.0 (средний сентимент, -1=очень негативно, 1=очень позитивно),
  "virality_score": число от 0.0 до 1.0 (вероятность широкого обсуждения),
  "controversy_score": число от 0.0 до 1.0 (насколько поляризованы реакции),
  "key_findings": [
    "Находка 1 с доказательством из дискуссии",
    "Находка 2",
    "Находка 3"
  ],
  "recommendations": [
    "Конкретная рекомендация 1",
    "Рекомендация 2",
    "Рекомендация 3"
  ],
  "top_risks": [
    "Риск 1 с цитатой",
    "Риск 2"
  ],
  "sentiment_breakdown": {{
    "positive_pct": число от 0 до 100,
    "negative_pct": число от 0 до 100,
    "neutral_pct": число от 0 до 100
  }},
  "topic_clusters": ["тема 1", "тема 2", "тема 3"]
}}

ВАЖНО:
- Метрики должны отражать РЕАЛЬНОЕ содержание дискуссии, а не быть по умолчанию 0.5
- Посчитай sentiment_breakdown из реальных меток сентимента в логе
- risk_score оценивай по содержанию критики и рисков
- Верни ТОЛЬКО JSON"""


def format_actions_for_analysis(actions: list[dict]) -> str:
    """Format actions into readable text for LLM analysis."""
    lines = []
    for a in actions:
        if a.get("action_type") == "observe":
            continue
        name = a.get('agent_name', 'Unknown')
        sentiment = a.get('sentiment', '?')
        content = a.get('content', '')
        rnd = a.get('round_num', 0)
        atype = a.get('action_type', 'post')

        if atype == "reply":
            lines.append(f"[Раунд {rnd}] {name} ({sentiment}) → ответил: {content}")
        elif atype == "repost":
            lines.append(f"[Раунд {rnd}] {name} ({sentiment}) ♻️ репост: {content}")
        else:
            lines.append(f"[Раунд {rnd}] {name} ({sentiment}): {content}")
    return "\n".join(lines)


def _compute_sentiment_fallback(actions: list[dict]) -> dict:
    """Compute basic metrics from raw sentiment labels as fallback."""
    sentiments = [a.get("sentiment") for a in actions
                  if a.get("action_type") != "observe" and a.get("sentiment")]
    total = len(sentiments) or 1

    pos = sum(1 for s in sentiments if s == "positive")
    neg = sum(1 for s in sentiments if s == "negative")
    neu = total - pos - neg

    pos_pct = round(pos / total * 100)
    neg_pct = round(neg / total * 100)
    neu_pct = 100 - pos_pct - neg_pct

    # Compute numeric sentiment: pos=+1, neg=-1, neu=0
    sentiment_avg = round((pos - neg) / total, 2)

    # Risk: more negative = higher risk
    risk = round(neg / total, 2)

    # Controversy: high when opinions are split evenly
    # Max controversy when pos ≈ neg ≈ 33%
    max_split = min(pos_pct, neg_pct) / 50.0  # 0-1 range
    controversy = round(min(1.0, max_split), 2)

    # Virality: strong opinions (positive or negative) drive sharing
    virality = round((pos + neg) / total, 2)

    return {
        "risk_score": risk,
        "sentiment_avg": sentiment_avg,
        "virality_score": virality,
        "controversy_score": controversy,
        "key_findings": ["Автоматический расчёт из меток сентимента"],
        "recommendations": ["Перезапустите анализ для детального отчёта"],
        "top_risks": [],
        "sentiment_breakdown": {
            "positive_pct": pos_pct,
            "negative_pct": neg_pct,
            "neutral_pct": neu_pct,
        },
        "topic_clusters": [],
    }


async def analyze_discussion(
    actions: list[dict],
    total_agents: int,
    total_rounds: int,
    early_stopped: bool,
) -> tuple[dict, int]:
    """Run LLM zero-shot analysis on discussion log.

    Returns (analysis_dict, tokens_used).
    """
    actions_log = format_actions_for_analysis(actions)

    response, tokens = await call_smart(
        prompt=ANALYSIS_PROMPT.format(
            actions_log=actions_log,
            total_agents=total_agents,
            total_rounds=total_rounds,
            early_stopped="Да" if early_stopped else "Нет",
        ),
        system=ANALYSIS_SYSTEM,
    )

    # Robust JSON extraction
    analysis = _parse_json_response(response)

    # If LLM parsing failed, compute from raw data
    if analysis is None:
        print(f"[ANALYSIS] JSON parse failed, computing from raw data. Response: {response[:200]}")
        analysis = _compute_sentiment_fallback(actions)
        return analysis, tokens

    return analysis, tokens


def _parse_json_response(response: str) -> dict | None:
    """Robustly extract JSON from LLM response."""
    cleaned = response.strip()

    # Remove markdown code fences
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first and last line
        cleaned = "\n".join(lines[1:])
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]
        cleaned = cleaned.strip()

    # Try direct parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object in text
    start = cleaned.find('{')
    if start >= 0:
        # Find matching closing brace
        depth = 0
        for i, ch in enumerate(cleaned[start:], start):
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(cleaned[start:i + 1])
                    except json.JSONDecodeError:
                        break

    return None
