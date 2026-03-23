"""Report Generator — transforms analysis + actions into Markdown report."""

from app.llm import call_smart

REPORT_PROMPT = """Generate a comprehensive focus group report in Markdown format.

ORIGINAL DOCUMENT (excerpt):
{document_excerpt}

ANALYSIS METRICS:
{analysis_json}

DISCUSSION HIGHLIGHTS (most notable actions):
{highlights}

Generate a professional report with these sections:

# 📊 Отчёт синтетической фокус-группы

## Параметры симуляции
(agents count, rounds, early stop info)

## Ключевые метрики
(risk score, sentiment, virality, controversy — as visual indicators)

## Ключевые находки
(3-5 findings with supporting quotes from agents)

## Топ рисков
(2-3 risks with agent quotes and severity)

## Хронология обсуждения
(brief timeline of how sentiment evolved round by round)

## Рекомендации
(3-5 actionable recommendations based on findings)

## Приложение: участники
(table of agents with their roles and final stances)

Write in Russian. Use emoji for visual appeal. Include actual quotes from agents.
Make it look professional and actionable for a PR/marketing director."""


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
        ),
        system="You are a professional research report writer. Write in Russian. Create visually appealing Markdown reports with emoji, tables, and clear structure.",
        temperature=0.4,
    )

    # Append agent table if not already included
    if "## Приложение" not in response:
        response += f"\n\n## Приложение: участники\n\n{agent_table}"

    return response, tokens


def _select_highlights(actions: list[dict], max_count: int = 20) -> str:
    """Select most notable actions for the report."""
    # Prioritize: negative sentiment, replies, early and late rounds
    scored = []
    for a in actions:
        score = 0
        if a.get("sentiment") == "negative":
            score += 3
        if a.get("sentiment") == "positive":
            score += 1
        if a.get("action_type") == "reply":
            score += 2
        if a.get("content") and len(a["content"]) > 50:
            score += 1
        scored.append((score, a))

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
    """Format agent summary as Markdown table."""
    lines = ["| Имя | Роль | Позиция | Активность |", "|-----|------|---------|------------|"]

    for ag in agents:
        agent_actions = [a for a in actions if a.get("agent_id") == ag.get("id") and a.get("action_type") != "observe"]
        activity = len(agent_actions)
        stance = ag.get("initial_stance", "neutral")
        lines.append(f"| {ag.get('name', '?')} | {ag.get('role', '?')} | {stance} | {activity} сообщ. |")

    return "\n".join(lines)
