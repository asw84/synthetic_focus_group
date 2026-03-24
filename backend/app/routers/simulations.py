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
    """Download report as DOCX file."""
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
    # Transliterate to ASCII for Content-Disposition header
    safe_title = _transliterate(title)
    filename = f"SFG_Report_{safe_title}.docx"

    # Generate DOCX
    docx_bytes = _markdown_to_docx(report.markdown, title, report)

    from urllib.parse import quote
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quote(f'SFG_Report_{title}.docx')}",
        },
    )


def _transliterate(text: str) -> str:
    """Transliterate Cyrillic to ASCII for safe filenames."""
    _map = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
        'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
        'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
        'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
        'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
    }
    result = []
    for c in text:
        low = c.lower()
        if low in _map:
            mapped = _map[low]
            result.append(mapped.upper() if c.isupper() else mapped)
        elif c.isascii() and (c.isalnum() or c in '._- '):
            result.append(c)
        else:
            result.append('_')
    return ''.join(result).strip() or 'report'


def _markdown_to_docx(markdown: str, title: str, report) -> bytes:
    """Convert markdown report to a styled DOCX document."""
    import io
    import re
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT

    doc = Document()

    # Page setup
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # Default font
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(6)

    # Heading styles
    for lvl in range(1, 4):
        h_style = doc.styles[f'Heading {lvl}']
        h_style.font.name = 'Calibri'
        h_style.font.color.rgb = RGBColor(0x4a, 0x3a, 0xc7)  # Purple

    # Add metrics table at top if available
    if report:
        metrics_data = [
            ("Risk Score", f"{report.risk_score or 0:.2f}"),
            ("Sentiment", f"{report.sentiment_avg or 0:.2f}"),
            ("Virality", f"{report.virality_score or 0:.2f}"),
            ("Controversy", f"{report.controversy_score or 0:.2f}"),
        ]
        table = doc.add_table(rows=2, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = 'Light Shading Accent 1'
        for i, (label, value) in enumerate(metrics_data):
            # Header row
            cell = table.rows[0].cells[i]
            cell.text = label
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(9)
                    run.font.bold = True
            # Value row
            cell = table.rows[1].cells[i]
            cell.text = value
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(16)
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(0x4a, 0x3a, 0xc7)
        doc.add_paragraph()  # spacer

    # Parse markdown line by line
    lines = markdown.split('\n')
    current_table_rows = []
    in_table = False

    for line in lines:
        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            if in_table and current_table_rows:
                _add_table_to_doc(doc, current_table_rows)
                current_table_rows = []
                in_table = False
            continue

        # Table rows
        if stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 3:
            cells = [c.strip() for c in stripped.split('|') if c.strip() != '']
            # Skip separator rows
            if all(set(c) <= set('-: ') for c in cells):
                continue
            current_table_rows.append(cells)
            in_table = True
            continue

        # Flush table if we were in one
        if in_table and current_table_rows:
            _add_table_to_doc(doc, current_table_rows)
            current_table_rows = []
            in_table = False

        try:
            # Headings
            if stripped.startswith('### '):
                doc.add_heading(stripped[4:], level=3)
            elif stripped.startswith('## '):
                doc.add_heading(stripped[3:], level=2)
            elif stripped.startswith('# '):
                doc.add_heading(stripped[2:], level=1)
            # Horizontal rules (─ or ═ or —  or ---)
            elif stripped.startswith('---') or stripped.startswith('───') or stripped.startswith('═══'):
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(12)
                run = p.add_run('─' * 60)
                run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
                run.font.size = Pt(8)
            # Blockquotes (> or │)
            elif stripped.startswith('>') or stripped.startswith('│'):
                text = stripped.lstrip('>│ ').strip()
                if text:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Cm(1)
                    run = p.add_run(f'│ {text}')
                    run.italic = True
                    run.font.color.rgb = RGBColor(0x66, 0x66, 0x88)
            # Numbered list items
            elif re.match(r'^\d+\.\s', stripped):
                text = re.sub(r'^\d+\.\s*', '', stripped)
                p = doc.add_paragraph(style='List Bullet')
                _add_formatted_text(p, text)
            # Bullet list items
            elif stripped.startswith('- '):
                text = stripped[2:]
                p = doc.add_paragraph(style='List Bullet')
                _add_formatted_text(p, text)
            # Regular paragraph
            else:
                p = doc.add_paragraph()
                _add_formatted_text(p, stripped)
        except Exception as e:
            # Don't let a single bad line crash the whole document
            p = doc.add_paragraph()
            p.add_run(stripped)

    # Flush remaining table
    if current_table_rows:
        _add_table_to_doc(doc, current_table_rows)

    # Footer
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('Отчёт сгенерирован платформой Synthetic Focus Group (SFG)')
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run('Данные локализованы · Соответствие 152-ФЗ')
    run2.font.size = Pt(8)
    run2.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    # Save to bytes
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _add_formatted_text(paragraph, text: str):
    """Add text with bold/italic markdown formatting to a paragraph."""
    import re
    parts = re.split(r'(\*\*.*?\*\*|\*.*?\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith('*') and part.endswith('*'):
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            paragraph.add_run(part)


def _add_table_to_doc(doc, rows: list[list[str]]):
    """Add a markdown table to the DOCX document."""
    from docx.shared import Pt, RGBColor
    from docx.enum.table import WD_TABLE_ALIGNMENT

    if not rows:
        return
    col_count = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Light Shading Accent 1'

    for i, row in enumerate(rows):
        for j, cell_text in enumerate(row):
            if j < col_count:
                cell = table.rows[i].cells[j]
                cell.text = cell_text
                for p in cell.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(9)
                        if i == 0:
                            run.font.bold = True
    doc.add_paragraph()  # spacer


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
