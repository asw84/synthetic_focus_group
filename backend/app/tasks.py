"""Celery tasks — background simulation pipeline."""

import asyncio
import json
from datetime import datetime, timezone

from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.models import Simulation, Agent, Action, Report, SimulationStatus
from app.services.ingestion import extract_entities
from app.services.personas import generate_personas
from app.services.engine import AsyncioEngine, AgentProfile, SimConfig, AgentAction
from app.services.analysis import analyze_discussion, format_actions_for_analysis
from app.services.report import generate_report

settings = get_settings()

celery_app = Celery("sfg", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
)


def _run_async(coro):
    """Run async function in sync Celery context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _get_async_session():
    engine = create_async_engine(settings.database_url, echo=False)
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@celery_app.task(bind=True, max_retries=1)
def run_simulation(self, simulation_id: str):
    """Full simulation pipeline: extract → personas → simulate → analyze → report."""
    _run_async(_run_pipeline(simulation_id))


async def _run_pipeline(simulation_id: str):
    Session = _get_async_session()

    async with Session() as db:
        # Load simulation
        sim = await db.get(Simulation, simulation_id)
        if not sim:
            return

        try:
            config_data = sim.config or {}
            config = SimConfig(
                max_agents=config_data.get("max_agents", settings.max_agents),
                max_rounds=config_data.get("max_rounds", settings.max_rounds),
                silent_ratio=config_data.get("silent_ratio", settings.silent_ratio),
                agent_temperature=config_data.get("agent_temperature", settings.agent_temperature),
            )

            # Load project
            from app.models import Project
            project = await db.get(Project, sim.project_id)
            if not project or not project.document_text:
                raise ValueError("No document text in project")

            total_tokens = 0

            # Step 1: Extract entities (if not already done)
            sim.status = SimulationStatus.EXTRACTING
            await db.commit()

            if not project.entities_json:
                entities, tok = await extract_entities(project.document_text)
                project.entities_json = entities
                total_tokens += tok
                await db.commit()

            # Step 2: Generate personas
            sim.status = SimulationStatus.GENERATING_PERSONAS
            await db.commit()

            profiles_data, tok = await generate_personas(
                entities_json=project.entities_json,
                document_text=project.document_text,
                count=config.max_agents,
                silent_ratio=config.silent_ratio,
                audience_config=config_data.get("audience"),
            )
            total_tokens += tok

            # Save agents to DB
            agent_profiles = []
            for p in profiles_data:
                agent = Agent(
                    simulation_id=simulation_id,
                    name=p["name"],
                    role=p["role"],
                    personality=p.get("personality", ""),
                    background=p.get("background", ""),
                    communication_style=p.get("communication_style", ""),
                    initial_stance=p.get("initial_stance", "neutral"),
                    decision_model=p.get("decision_model", ""),
                    is_llm_driven=p.get("is_llm_driven", True),
                )
                db.add(agent)
                await db.flush()

                agent_profiles.append(AgentProfile(
                    id=agent.id,
                    name=agent.name,
                    role=agent.role,
                    personality=agent.personality or "",
                    background=agent.background or "",
                    communication_style=agent.communication_style or "",
                    initial_stance=agent.initial_stance or "",
                    decision_model=agent.decision_model or "",
                    is_llm_driven=agent.is_llm_driven,
                ))
            await db.commit()

            # Step 3: Run simulation
            sim.status = SimulationStatus.SIMULATING
            await db.commit()

            engine = AsyncioEngine()
            result = await engine.run(
                profiles=agent_profiles,
                document_text=project.document_text,
                config=config,
            )
            total_tokens += result.total_tokens

            # Save actions to DB
            for action in result.actions:
                db_action = Action(
                    simulation_id=simulation_id,
                    agent_id=action.agent_id,
                    round_num=action.round_num,
                    action_type=action.action_type,
                    content=action.content,
                    target_agent_id=action.target_agent_id,
                    sentiment=action.sentiment,
                    tokens_used=action.tokens_used,
                )
                db.add(db_action)
            await db.commit()

            sim.total_rounds = result.total_rounds
            sim.early_stopped = result.early_stopped

            # Step 4: Analyze
            sim.status = SimulationStatus.ANALYZING
            await db.commit()

            actions_data = [
                {
                    "agent_id": a.agent_id,
                    "agent_name": a.agent_name,
                    "round_num": a.round_num,
                    "action_type": a.action_type,
                    "content": a.content,
                    "sentiment": a.sentiment,
                }
                for a in result.actions
            ]

            analysis, tok = await analyze_discussion(
                actions=actions_data,
                total_agents=len(agent_profiles),
                total_rounds=result.total_rounds,
                early_stopped=result.early_stopped,
            )
            total_tokens += tok

            # Step 5: Generate report
            sim.status = SimulationStatus.GENERATING_REPORT
            await db.commit()

            agents_data = [
                {"id": p.id, "name": p.name, "role": p.role, "initial_stance": p.initial_stance}
                for p in agent_profiles
            ]

            report_md, tok = await generate_report(
                document_text=project.document_text,
                analysis=analysis,
                actions=actions_data,
                agents=agents_data,
                total_rounds=result.total_rounds,
                early_stopped=result.early_stopped,
            )
            total_tokens += tok

            # Save report
            report = Report(
                simulation_id=simulation_id,
                markdown=report_md,
                risk_score=analysis.get("risk_score"),
                sentiment_avg=analysis.get("sentiment_avg"),
                virality_score=analysis.get("virality_score"),
                controversy_score=analysis.get("controversy_score"),
                key_findings=analysis.get("key_findings"),
                recommendations=analysis.get("recommendations"),
                tokens_used=tok,
            )
            db.add(report)

            # Final update
            sim.status = SimulationStatus.COMPLETED
            sim.token_usage = total_tokens
            sim.cost_usd = total_tokens * 0.3 / 1_000_000  # approximate MiniMax pricing
            sim.completed_at = datetime.now(timezone.utc)
            await db.commit()

        except Exception as e:
            sim.status = SimulationStatus.FAILED
            sim.error_message = str(e)[:1000]
            await db.commit()
            raise
