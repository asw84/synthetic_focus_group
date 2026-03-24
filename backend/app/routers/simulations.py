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
    """Download report as styled HTML file (printable as PDF via browser)."""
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
    filename = f"SFG_Report_{safe_title}.html"

    # Convert markdown to styled HTML
    html = _markdown_to_html_doc(report.markdown, title, report)

    return Response(
        content=html.encode("utf-8"),
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


def _markdown_to_html_doc(markdown: str, title: str, report) -> str:
    """Convert markdown report to a beautiful standalone HTML document."""
    import re

    # Basic markdown → HTML conversion
    html_body = markdown

    # Headings
    html_body = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html_body, flags=re.MULTILINE)
    html_body = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html_body, flags=re.MULTILINE)
    html_body = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html_body, flags=re.MULTILINE)

    # Bold and italic
    html_body = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html_body)
    html_body = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html_body)

    # Blockquotes
    html_body = re.sub(r'^> (.+)$', r'<blockquote>\1</blockquote>', html_body, flags=re.MULTILINE)

    # Tables
    def convert_table(match):
        rows = match.group(0).strip().split('\n')
        html_rows = []
        for i, row in enumerate(rows):
            cells = [c.strip() for c in row.split('|') if c.strip()]
            if all(set(c) <= set('-: ') for c in cells):
                continue  # skip separator
            tag = 'th' if i == 0 else 'td'
            html_rows.append('<tr>' + ''.join(f'<{tag}>{c}</{tag}>' for c in cells) + '</tr>')
        return '<table>' + ''.join(html_rows) + '</table>'

    html_body = re.sub(r'(\|.+\|[\n]?)+', convert_table, html_body)

    # Lists
    html_body = re.sub(r'^- (.+)$', r'<li>\1</li>', html_body, flags=re.MULTILINE)
    html_body = re.sub(r'(<li>.*</li>\n?)+', r'<ul>\g<0></ul>', html_body)

    # Horizontal rules
    html_body = re.sub(r'^---+$', '<hr>', html_body, flags=re.MULTILINE)

    # Line breaks
    html_body = html_body.replace('\n\n', '</p><p>')
    html_body = html_body.replace('\n', '<br>')
    html_body = f'<p>{html_body}</p>'

    # Metrics summary
    metrics_html = ""
    if report:
        risk = report.risk_score or 0
        sent = report.sentiment_avg or 0
        vir = report.virality_score or 0
        contr = report.controversy_score or 0
        metrics_html = f"""
        <div class="metrics">
            <div class="metric"><div class="metric-val">{risk:.2f}</div><div class="metric-lbl">Risk Score</div></div>
            <div class="metric"><div class="metric-val">{sent:.2f}</div><div class="metric-lbl">Sentiment</div></div>
            <div class="metric"><div class="metric-val">{vir:.2f}</div><div class="metric-lbl">Virality</div></div>
            <div class="metric"><div class="metric-val">{contr:.2f}</div><div class="metric-lbl">Controversy</div></div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SFG Report — {title}</title>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: 'Inter', sans-serif; background: #0f0f1a; color: #e0e0e8; padding: 40px; line-height: 1.7; max-width: 900px; margin: 0 auto; }}
    h1 {{ font-size: 1.8em; margin: 30px 0 16px; color: #fff; border-bottom: 2px solid #6c5ce7; padding-bottom: 8px; }}
    h2 {{ font-size: 1.4em; margin: 28px 0 12px; color: #a29bfe; }}
    h3 {{ font-size: 1.15em; margin: 20px 0 8px; color: #ddd; }}
    p {{ margin: 8px 0; }}
    strong {{ color: #fff; }}
    blockquote {{ border-left: 3px solid #6c5ce7; padding: 10px 16px; margin: 12px 0; background: rgba(108,92,231,0.1); border-radius: 0 8px 8px 0; font-style: italic; }}
    table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
    th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #2d2d44; }}
    th {{ background: #1a1a2e; color: #a29bfe; font-weight: 600; font-size: 0.85em; text-transform: uppercase; }}
    tr:hover {{ background: rgba(108,92,231,0.05); }}
    ul {{ padding-left: 24px; margin: 8px 0; }}
    li {{ margin: 4px 0; }}
    hr {{ border: none; border-top: 1px solid #2d2d44; margin: 30px 0; }}
    .metrics {{ display: flex; gap: 16px; margin: 24px 0; }}
    .metric {{ flex: 1; background: #1a1a2e; border-radius: 12px; padding: 20px; text-align: center; border: 1px solid #2d2d44; }}
    .metric-val {{ font-size: 1.8em; font-weight: 700; color: #6c5ce7; }}
    .metric-lbl {{ font-size: 0.75em; text-transform: uppercase; color: #888; margin-top: 4px; letter-spacing: 1px; }}
    .footer {{ text-align: center; margin-top: 40px; padding: 20px; color: #555; font-size: 0.8em; border-top: 1px solid #2d2d44; }}
    @media print {{
        body {{ background: #fff; color: #333; padding: 20px; }}
        h1 {{ color: #333; border-bottom-color: #6c5ce7; }}
        h2 {{ color: #6c5ce7; }}
        h3 {{ color: #444; }}
        blockquote {{ background: #f5f3ff; }}
        th {{ background: #f0f0f5; color: #6c5ce7; }}
        .metric {{ background: #f5f3ff; border-color: #ddd; }}
        .metric-val {{ color: #6c5ce7; }}
        strong {{ color: #333; }}
        tr:hover {{ background: none; }}
    }}
</style>
</head>
<body>
{metrics_html}
{html_body}
<div class="footer">
    Отчёт сгенерирован платформой <strong>Synthetic Focus Group (SFG)</strong><br>
    Данные локализованы · Соответствие 152-ФЗ
</div>
</body>
</html>"""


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
