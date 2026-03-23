"""Analysis Engine — LLM zero-shot sentiment, risk, and topic analysis."""

import json
from app.llm import call_smart

ANALYSIS_PROMPT = """Analyze this focus group discussion log and provide quantitative metrics.

DISCUSSION LOG:
{actions_log}

Total agents: {total_agents}
Total rounds: {total_rounds}
Early stopped: {early_stopped}

Analyze and return a JSON object:
{{
  "risk_score": 0.0 to 1.0 (how risky is this content based on reactions),
  "sentiment_avg": -1.0 to 1.0 (average sentiment, -1=very negative, 1=very positive),
  "virality_score": 0.0 to 1.0 (likelihood of being shared/discussed widely),
  "controversy_score": 0.0 to 1.0 (how polarizing the reactions are),
  "key_findings": [
    "Finding 1 with supporting evidence",
    "Finding 2",
    "Finding 3"
  ],
  "recommendations": [
    "Actionable recommendation 1",
    "Recommendation 2",
    "Recommendation 3"
  ],
  "top_risks": [
    "Risk 1 with quote",
    "Risk 2"
  ],
  "sentiment_breakdown": {{
    "positive_pct": 0.0 to 100.0,
    "negative_pct": 0.0 to 100.0,
    "neutral_pct": 0.0 to 100.0
  }},
  "topic_clusters": ["topic 1", "topic 2", "topic 3"]
}}

Return ONLY valid JSON."""


def format_actions_for_analysis(actions: list[dict]) -> str:
    """Format actions into readable text for LLM analysis."""
    lines = []
    for a in actions:
        if a.get("action_type") == "observe":
            continue
        line = f"[Round {a['round_num']}] {a.get('agent_name', 'Unknown')} ({a.get('sentiment', '?')})"
        if a.get("action_type") == "reply":
            line += f" → replied: {a.get('content', '')}"
        elif a.get("action_type") == "repost":
            line += f" ♻️ reposted: {a.get('content', '')}"
        else:
            line += f": {a.get('content', '')}"
        lines.append(line)
    return "\n".join(lines)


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
            early_stopped=early_stopped,
        ),
        system="You are a market research analyst. Provide precise quantitative analysis. Respond with valid JSON only.",
    )

    cleaned = response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1])

    try:
        analysis = json.loads(cleaned)
    except json.JSONDecodeError:
        analysis = {
            "risk_score": 0.5,
            "sentiment_avg": 0.0,
            "virality_score": 0.5,
            "controversy_score": 0.5,
            "key_findings": ["Analysis parsing failed — see raw actions"],
            "recommendations": ["Review the raw discussion log"],
            "top_risks": [],
            "sentiment_breakdown": {"positive_pct": 33, "negative_pct": 33, "neutral_pct": 34},
            "topic_clusters": [],
        }

    return analysis, tokens
