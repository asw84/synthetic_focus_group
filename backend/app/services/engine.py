"""SwarmEngine — core simulation engine with round-based agent discussion.

Phase 1: AsyncioEngine (asyncio.gather for parallel LLM calls)
Phase 2: OpenClawEngine (migration to OpenClaw framework)
"""

import asyncio
import json
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.llm import call_cheap


@dataclass
class AgentProfile:
    id: str
    name: str
    role: str
    personality: str
    background: str
    communication_style: str
    initial_stance: str
    decision_model: str
    is_llm_driven: bool


@dataclass
class AgentAction:
    agent_id: str
    agent_name: str
    round_num: int
    action_type: str  # post/reply/repost/like/observe
    content: str
    target_agent_id: str | None = None
    sentiment: str = "neutral"
    tokens_used: int = 0


@dataclass
class SimConfig:
    max_agents: int = 30
    max_rounds: int = 10
    silent_ratio: float = 0.3
    agent_temperature: float = 0.8
    early_stop_rounds: int = 3


@dataclass
class SimulationResult:
    actions: list[AgentAction] = field(default_factory=list)
    total_rounds: int = 0
    total_tokens: int = 0
    early_stopped: bool = False


AGENT_SYSTEM_PROMPT = """You are {name}, a {role}.
Personality: {personality}
Background: {background}
Communication style: {communication_style}
Your initial stance on the topic: {initial_stance}
Decision-making process: {decision_model}

You are participating in a discussion about a document/announcement.
React authentically as this person would. Be specific and realistic.
DO NOT break character. DO NOT mention you are AI.

Your response must be a JSON object:
{{
  "action_type": "post" or "reply" or "repost" or "like",
  "content": "Your actual message/reaction (1-3 sentences)",
  "target": null or "name of person you're replying to",
  "sentiment": "positive" or "negative" or "neutral"
}}
"""

ROUND_1_PROMPT = """Here is the document being discussed:

{document_text}

This is Round 1 — first reactions. Share your initial reaction to this document.
You can: post your opinion, stay neutral, or express concerns.

Respond with JSON only."""

ROUND_N_PROMPT = """Here is the document being discussed:

{document_text}

=== Discussion so far (Round {prev_round}) ===
{feed_summary}
===

This is Round {round_num}. You've seen what others said.
React: agree, argue, add new perspective, reply to someone, or repost.
You may change your mind if convinced.

Respond with JSON only."""

INJECTION_PROMPT = """Here is the document being discussed:

{document_text}

=== Discussion so far ===
{feed_summary}
===

⚡ NEW INPUT FROM MODERATOR/CLIENT:
"{injection_message}"

This is Round {round_num}. The moderator just introduced new information or a question.
React to this new input in the context of the ongoing discussion.
You can: respond directly to the moderator's point, change your opinion, raise concerns, or build on it.

Respond with JSON only."""


class SwarmEngine(ABC):
    """Abstract base class for swarm engines. Phase 2: OpenClawEngine."""

    @abstractmethod
    async def run(
        self,
        profiles: list[AgentProfile],
        document_text: str,
        config: SimConfig,
        on_round_complete: callable = None,
    ) -> SimulationResult:
        ...


class AsyncioEngine(SwarmEngine):
    """Phase 1 engine: asyncio.gather for parallel agent LLM calls."""

    def __init__(self, max_concurrent: int = 10):
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def run(
        self,
        profiles: list[AgentProfile],
        document_text: str,
        config: SimConfig,
        on_round_complete: callable = None,
    ) -> SimulationResult:
        result = SimulationResult()
        shared_feed: list[AgentAction] = []

        # Truncate document for agent context
        doc_excerpt = document_text[:2000]

        for round_num in range(1, config.max_rounds + 1):
            # Split agents: active (LLM) and silent (rule-based)
            active = [p for p in profiles if p.is_llm_driven]
            silent = [p for p in profiles if not p.is_llm_driven]

            # Some active agents may skip a round (randomness)
            if round_num > 1:
                participate_count = max(3, int(len(active) * random.uniform(0.5, 0.9)))
                active = random.sample(active, min(participate_count, len(active)))

            # Parallel LLM calls for active agents
            tasks = [
                self._agent_act(agent, doc_excerpt, shared_feed, round_num)
                for agent in active
            ]
            round_actions = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            for action in round_actions:
                if isinstance(action, Exception):
                    continue  # skip failed agents
                shared_feed.append(action)
                result.actions.append(action)
                result.total_tokens += action.tokens_used

            # Silent observers — 0 tokens
            for agent in silent:
                obs = AgentAction(
                    agent_id=agent.id,
                    agent_name=agent.name,
                    round_num=round_num,
                    action_type="observe",
                    content="",
                    sentiment="neutral",
                    tokens_used=0,
                )
                result.actions.append(obs)

            result.total_rounds = round_num

            # Callback for progress updates
            if on_round_complete:
                await on_round_complete(round_num, config.max_rounds)

            # Early stop: check sentiment stability
            if round_num >= config.early_stop_rounds:
                if self._is_sentiment_stable(shared_feed, last_n=config.early_stop_rounds):
                    result.early_stopped = True
                    break

        return result

    async def continue_with_injection(
        self,
        profiles: list[AgentProfile],
        document_text: str,
        existing_actions: list[AgentAction],
        injection_message: str,
        additional_rounds: int = 3,
    ) -> SimulationResult:
        """Continue simulation with an injected user message.

        Rebuilds shared_feed from existing actions, adds the injection,
        then runs additional rounds where agents react to the new input.
        """
        result = SimulationResult()

        # Rebuild shared_feed from existing actions
        shared_feed: list[AgentAction] = [
            a for a in existing_actions if a.action_type != "observe"
        ]

        # Determine starting round
        start_round = max((a.round_num for a in existing_actions), default=0) + 1

        # Inject the user message as a special system entry in the feed
        injection_entry = AgentAction(
            agent_id="__moderator__",
            agent_name="💡 Модератор",
            round_num=start_round,
            action_type="injection",
            content=injection_message,
            sentiment="neutral",
            tokens_used=0,
        )
        shared_feed.append(injection_entry)
        result.actions.append(injection_entry)

        doc_excerpt = document_text[:2000]

        for round_offset in range(additional_rounds):
            round_num = start_round + round_offset

            # All LLM-driven agents participate in injection rounds
            active = [p for p in profiles if p.is_llm_driven]

            # After the first injection round, some may skip
            if round_offset > 0:
                participate_count = max(3, int(len(active) * random.uniform(0.5, 0.9)))
                active = random.sample(active, min(participate_count, len(active)))

            tasks = [
                self._agent_act_injection(
                    agent, doc_excerpt, shared_feed, round_num,
                    injection_message if round_offset == 0 else None,
                )
                for agent in active
            ]
            round_actions = await asyncio.gather(*tasks, return_exceptions=True)

            for action in round_actions:
                if isinstance(action, Exception):
                    continue
                shared_feed.append(action)
                result.actions.append(action)
                result.total_tokens += action.tokens_used

            result.total_rounds = round_offset + 1

        return result

    async def _agent_act_injection(
        self,
        agent: AgentProfile,
        document_text: str,
        shared_feed: list[AgentAction],
        round_num: int,
        injection_message: str | None = None,
    ) -> AgentAction:
        """Agent action for injection rounds — uses INJECTION_PROMPT for the first round."""
        system = AGENT_SYSTEM_PROMPT.format(
            name=agent.name,
            role=agent.role,
            personality=agent.personality,
            background=agent.background,
            communication_style=agent.communication_style,
            initial_stance=agent.initial_stance,
            decision_model=agent.decision_model,
        )

        feed_summary = self._format_feed(shared_feed, last_n=15)

        if injection_message:
            prompt = INJECTION_PROMPT.format(
                document_text=document_text,
                feed_summary=feed_summary,
                injection_message=injection_message,
                round_num=round_num,
            )
        else:
            prompt = ROUND_N_PROMPT.format(
                document_text=document_text,
                prev_round=round_num - 1,
                feed_summary=feed_summary,
                round_num=round_num,
            )

        async with self._semaphore:
            response, tokens = await call_cheap(prompt=prompt, system=system)

        action_data = self._parse_agent_response(response)

        target_id = None
        if action_data.get("target"):
            for a in shared_feed:
                if a.agent_name.lower() in action_data["target"].lower():
                    target_id = a.agent_id
                    break

        return AgentAction(
            agent_id=agent.id,
            agent_name=agent.name,
            round_num=round_num,
            action_type=action_data.get("action_type", "post"),
            content=action_data.get("content", response[:200]),
            target_agent_id=target_id,
            sentiment=action_data.get("sentiment", "neutral"),
            tokens_used=tokens,
        )

    async def _agent_act(
        self,
        agent: AgentProfile,
        document_text: str,
        shared_feed: list[AgentAction],
        round_num: int,
    ) -> AgentAction:
        """Single agent action in a round (with semaphore rate limiting)."""
        system = AGENT_SYSTEM_PROMPT.format(
            name=agent.name,
            role=agent.role,
            personality=agent.personality,
            background=agent.background,
            communication_style=agent.communication_style,
            initial_stance=agent.initial_stance,
            decision_model=agent.decision_model,
        )

        if round_num == 1:
            prompt = ROUND_1_PROMPT.format(document_text=document_text)
        else:
            feed_summary = self._format_feed(shared_feed, last_n=10)
            prompt = ROUND_N_PROMPT.format(
                document_text=document_text,
                prev_round=round_num - 1,
                feed_summary=feed_summary,
                round_num=round_num,
            )

        async with self._semaphore:
            response, tokens = await call_cheap(prompt=prompt, system=system)

        # Parse agent response
        action_data = self._parse_agent_response(response)

        # Resolve target agent
        target_id = None
        if action_data.get("target"):
            for a in shared_feed:
                if a.agent_name.lower() in action_data["target"].lower():
                    target_id = a.agent_id
                    break

        return AgentAction(
            agent_id=agent.id,
            agent_name=agent.name,
            round_num=round_num,
            action_type=action_data.get("action_type", "post"),
            content=action_data.get("content", response[:200]),
            target_agent_id=target_id,
            sentiment=action_data.get("sentiment", "neutral"),
            tokens_used=tokens,
        )

    def _parse_agent_response(self, response: str) -> dict:
        """Parse JSON from agent LLM response."""
        cleaned = response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1])

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback: treat raw text as a post
            sentim = "neutral"
            lower = response.lower()
            if any(w in lower for w in ["отлично", "хорошо", "поддерживаю", "great", "good", "agree"]):
                sentim = "positive"
            elif any(w in lower for w in ["плохо", "против", "ужасно", "bad", "disagree", "terrible"]):
                sentim = "negative"

            return {
                "action_type": "post",
                "content": response[:300],
                "target": None,
                "sentiment": sentim,
            }

    def _format_feed(self, feed: list[AgentAction], last_n: int = 15) -> str:
        """Format recent actions as readable text for agent context."""
        recent = [a for a in feed if a.action_type != "observe"][-last_n:]
        lines = []
        for a in recent:
            prefix = f"[R{a.round_num}] {a.agent_name} ({a.sentiment})"
            if a.action_type == "reply" and a.target_agent_id:
                lines.append(f"{prefix} replied: {a.content}")
            elif a.action_type == "repost":
                lines.append(f"{prefix} reposted: {a.content}")
            else:
                lines.append(f"{prefix}: {a.content}")
        return "\n".join(lines) if lines else "No discussion yet."

    def _is_sentiment_stable(self, feed: list[AgentAction], last_n: int = 3) -> bool:
        """Check if sentiment distribution has stabilized over last N rounds."""
        if not feed:
            return False

        max_round = max(a.round_num for a in feed)
        if max_round < last_n:
            return False

        def sentiment_ratio(round_num: int) -> dict:
            actions = [a for a in feed if a.round_num == round_num and a.action_type != "observe"]
            if not actions:
                return {"positive": 0, "negative": 0, "neutral": 0}
            total = len(actions)
            return {
                "positive": sum(1 for a in actions if a.sentiment == "positive") / total,
                "negative": sum(1 for a in actions if a.sentiment == "negative") / total,
                "neutral": sum(1 for a in actions if a.sentiment == "neutral") / total,
            }

        # Compare last N rounds — if variance is small, stable
        ratios = [sentiment_ratio(max_round - i) for i in range(last_n)]
        for key in ["positive", "negative"]:
            values = [r[key] for r in ratios]
            if max(values) - min(values) > 0.15:  # >15% swing = not stable
                return False

        return True
