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

            async def update_progress(round_num, max_rounds):
                sim.total_rounds = round_num
                await db.commit()

            result = await engine.run(
                profiles=agent_profiles,
                document_text=project.document_text,
                config=config,
                on_round_complete=update_progress,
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


@celery_app.task(bind=True, max_retries=1)
def inject_message(self, simulation_id: str, message: str, additional_rounds: int = 3):
    """Inject a user message into a completed simulation and run additional rounds."""
    _run_async(_run_injection(simulation_id, message, additional_rounds))


async def _run_injection(simulation_id: str, message: str, additional_rounds: int):
    Session = _get_async_session()

    async with Session() as db:
        # Load simulation
        sim = await db.get(Simulation, simulation_id)
        if not sim or sim.status != SimulationStatus.COMPLETED:
            return

        try:
            sim.status = SimulationStatus.SIMULATING
            await db.commit()

            # Load project
            from app.models import Project
            project = await db.get(Project, sim.project_id)
            if not project or not project.document_text:
                raise ValueError("No document text in project")

            # Load agents from DB → AgentProfile
            agents_result = await db.execute(select(Agent).where(Agent.simulation_id == simulation_id))
            agents = agents_result.scalars().all()
            agent_profiles = [
                AgentProfile(
                    id=a.id, name=a.name, role=a.role,
                    personality=a.personality or "",
                    background=a.background or "",
                    communication_style=a.communication_style or "",
                    initial_stance=a.initial_stance or "",
                    decision_model=a.decision_model or "",
                    is_llm_driven=a.is_llm_driven,
                )
                for a in agents
            ]
            agents_map = {a.id: a.name for a in agents}

            # Load existing actions → AgentAction
            actions_result = await db.execute(
                select(Action).where(Action.simulation_id == simulation_id).order_by(Action.round_num)
            )
            db_actions = actions_result.scalars().all()
            existing_actions = [
                AgentAction(
                    agent_id=a.agent_id,
                    agent_name=agents_map.get(a.agent_id, "?"),
                    round_num=a.round_num,
                    action_type=a.action_type,
                    content=a.content or "",
                    target_agent_id=a.target_agent_id,
                    sentiment=a.sentiment or "neutral",
                    tokens_used=a.tokens_used or 0,
                )
                for a in db_actions
            ]

            # Run injection
            engine = AsyncioEngine()
            result = await engine.continue_with_injection(
                profiles=agent_profiles,
                document_text=project.document_text,
                existing_actions=existing_actions,
                injection_message=message,
                additional_rounds=additional_rounds,
            )

            # Save new actions to DB
            for action in result.actions:
                # Skip __moderator__ agent_id for FK constraint — save with a special approach
                if action.agent_id == "__moderator__":
                    # Store as a system action: use first agent's ID but mark as injection
                    db_action = Action(
                        simulation_id=simulation_id,
                        agent_id=agents[0].id,  # use first agent as placeholder
                        round_num=action.round_num,
                        action_type="injection",
                        content=action.content,
                        target_agent_id=None,
                        sentiment="neutral",
                        tokens_used=0,
                    )
                else:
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

            # Update round count
            sim.total_rounds = (sim.total_rounds or 0) + result.total_rounds

            # Re-run analysis on ALL actions (old + new)
            sim.status = SimulationStatus.ANALYZING
            await db.commit()

            all_actions_result = await db.execute(
                select(Action).where(Action.simulation_id == simulation_id).order_by(Action.round_num)
            )
            all_db_actions = all_actions_result.scalars().all()
            all_actions_data = [
                {
                    "agent_id": a.agent_id,
                    "agent_name": agents_map.get(a.agent_id, "💡 Модератор" if a.action_type == "injection" else "?"),
                    "round_num": a.round_num,
                    "action_type": a.action_type,
                    "content": a.content,
                    "sentiment": a.sentiment,
                }
                for a in all_db_actions
            ]

            analysis, tok = await analyze_discussion(
                actions=all_actions_data,
                total_agents=len(agent_profiles),
                total_rounds=sim.total_rounds,
                early_stopped=False,
            )

            # Re-generate report
            sim.status = SimulationStatus.GENERATING_REPORT
            await db.commit()

            agents_data = [
                {"id": p.id, "name": p.name, "role": p.role, "initial_stance": p.initial_stance}
                for p in agent_profiles
            ]

            report_md, tok2 = await generate_report(
                document_text=project.document_text,
                analysis=analysis,
                actions=all_actions_data,
                agents=agents_data,
                total_rounds=sim.total_rounds,
                early_stopped=False,
            )

            # Update or create report
            existing_report_result = await db.execute(
                select(Report).where(Report.simulation_id == simulation_id)
            )
            existing_report = existing_report_result.scalar_one_or_none()
            if existing_report:
                existing_report.markdown = report_md
                existing_report.risk_score = analysis.get("risk_score")
                existing_report.sentiment_avg = analysis.get("sentiment_avg")
                existing_report.virality_score = analysis.get("virality_score")
                existing_report.controversy_score = analysis.get("controversy_score")
                existing_report.key_findings = analysis.get("key_findings")
                existing_report.recommendations = analysis.get("recommendations")
            else:
                report = Report(
                    simulation_id=simulation_id,
                    markdown=report_md,
                    risk_score=analysis.get("risk_score"),
                    sentiment_avg=analysis.get("sentiment_avg"),
                    virality_score=analysis.get("virality_score"),
                    controversy_score=analysis.get("controversy_score"),
                    key_findings=analysis.get("key_findings"),
                    recommendations=analysis.get("recommendations"),
                    tokens_used=tok + tok2,
                )
                db.add(report)

            # Done
            sim.status = SimulationStatus.COMPLETED
            sim.token_usage = (sim.token_usage or 0) + result.total_tokens + tok + tok2
            await db.commit()

        except Exception as e:
            sim.status = SimulationStatus.COMPLETED  # Revert to completed, not failed
            sim.error_message = f"Injection error: {str(e)[:500]}"
            await db.commit()
            raise
