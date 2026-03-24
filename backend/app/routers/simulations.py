"""Simulations API router."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import User, Simulation, Agent, Action, Report, Project
from app.schemas import SimulationOut, SimulationStatus, AgentOut, ActionOut, ReportOut, InjectRequest

router = APIRouter(prefix="/api/simulations", tags=["simulations"])


@router.get("/{sim_id}/status", response_model=SimulationStatus)
async def get_status(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sim = await _get_user_simulation(sim_id, user.id, db)

    messages = {
        "pending": "Ожидание запуска...",
        "extracting": "📄 Анализируем документ...",
        "generating_personas": "👥 Создаём участников...",
        "simulating": f"💬 Симуляция дискуссии... Раунд {sim.total_rounds}",
        "analyzing": "📊 Анализируем результаты...",
        "generating_report": "📝 Генерируем отчёт...",
        "completed": "✅ Готово!",
        "failed": f"❌ Ошибка: {sim.error_message or 'неизвестная'}",
    }

    return SimulationStatus(
        id=sim.id,
        status=sim.status,
        total_rounds=sim.total_rounds,
        progress_message=messages.get(sim.status, sim.status),
    )


@router.get("/{sim_id}", response_model=SimulationOut)
async def get_simulation(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sim = await _get_user_simulation(sim_id, user.id, db)
    return _sim_out(sim)


@router.get("/{sim_id}/agents", response_model=list[AgentOut])
async def get_agents(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_user_simulation(sim_id, user.id, db)
    result = await db.execute(select(Agent).where(Agent.simulation_id == sim_id))
    agents = result.scalars().all()
    return [
        AgentOut(
            id=a.id, name=a.name, role=a.role,
            personality=a.personality, background=a.background,
            communication_style=a.communication_style,
            initial_stance=a.initial_stance, is_llm_driven=a.is_llm_driven,
        )
        for a in agents
    ]


@router.get("/{sim_id}/actions", response_model=list[ActionOut])
async def get_actions(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_user_simulation(sim_id, user.id, db)
    result = await db.execute(
        select(Action).where(Action.simulation_id == sim_id).order_by(Action.round_num)
    )
    actions = result.scalars().all()

    # Load agent names
    agents_result = await db.execute(select(Agent).where(Agent.simulation_id == sim_id))
    agents_map = {a.id: a.name for a in agents_result.scalars().all()}

    return [
        ActionOut(
            id=a.id, agent_id=a.agent_id,
            agent_name="💡 Модератор" if a.action_type == "injection" else agents_map.get(a.agent_id, "?"),
            round_num=a.round_num, action_type=a.action_type, content=a.content,
            target_agent_id=a.target_agent_id, sentiment=a.sentiment,
        )
        for a in actions
        if a.action_type != "observe"
    ]


@router.get("/{sim_id}/report", response_model=ReportOut)
async def get_report(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_user_simulation(sim_id, user.id, db)
    result = await db.execute(select(Report).where(Report.simulation_id == sim_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready yet")

    return ReportOut(
        id=report.id, simulation_id=report.simulation_id,
        markdown=report.markdown, risk_score=report.risk_score,
        sentiment_avg=report.sentiment_avg, virality_score=report.virality_score,
        controversy_score=report.controversy_score,
        key_findings=report.key_findings, recommendations=report.recommendations,
        created_at=report.created_at,
    )


@router.get("/{sim_id}/report/download")
async def download_report(
    sim_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Download report as Markdown file."""
    from fastapi.responses import Response

    await _get_user_simulation(sim_id, user.id, db)
    result = await db.execute(select(Report).where(Report.simulation_id == sim_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready yet")

    # Get project title for filename
    sim = await db.get(Simulation, sim_id)
    project = await db.get(Project, sim.project_id) if sim else None
    title = project.title if project else "report"
    safe_title = "".join(c if c.isalnum() or c in "._- " else "_" for c in title).strip()
    filename = f"SFG_Report_{safe_title}.md"

    return Response(
        content=report.markdown.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.post("/{sim_id}/inject")
async def inject(
    sim_id: str,
    body: InjectRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Inject a user message into a completed simulation → runs additional rounds."""
    sim = await _get_user_simulation(sim_id, user.id, db)

    if sim.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Simulation must be completed to inject. Current status: {sim.status}",
        )

    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Dispatch Celery task
    from app.tasks import inject_message
    inject_message.delay(sim_id, body.message.strip(), body.additional_rounds)

    return {"status": "injection_started", "simulation_id": sim_id, "message": body.message}


async def _get_user_simulation(sim_id: str, user_id: str, db: AsyncSession) -> Simulation:
    result = await db.execute(
        select(Simulation)
        .join(Project, Simulation.project_id == Project.id)
        .where(Simulation.id == sim_id, Project.user_id == user_id)
    )
    sim = result.scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return sim


def _sim_out(s: Simulation) -> SimulationOut:
    return SimulationOut(
        id=s.id, project_id=s.project_id, status=s.status,
        config=s.config, total_rounds=s.total_rounds, early_stopped=s.early_stopped,
        token_usage=s.token_usage, cost_usd=s.cost_usd,
        error_message=s.error_message, created_at=s.created_at,
        completed_at=s.completed_at,
    )
