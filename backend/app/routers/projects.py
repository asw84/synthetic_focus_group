"""Projects API router."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import User, Project
from app.schemas import ProjectCreate, ProjectOut, SimulationStart, SimulationConfig
from app.services.ingestion import extract_text_from_file

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectOut)
async def create_project(
    data: ProjectCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = Project(user_id=user.id, title=data.title)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return _project_out(project)


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Project).where(Project.user_id == user.id).order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()
    return [_project_out(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await _get_user_project(project_id, user.id, db)
    return _project_out(project)


@router.post("/{project_id}/upload", response_model=ProjectOut)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await _get_user_project(project_id, user.id, db)

    content = await file.read()
    text = extract_text_from_file(content, file.filename or "document.txt")

    project.document_text = text
    project.document_filename = file.filename
    project.entities_json = None  # Reset — will be re-extracted during simulation
    await db.commit()
    await db.refresh(project)

    return _project_out(project)


@router.post("/{project_id}/simulate")
async def start_simulation(
    project_id: str,
    body: SimulationStart = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models import Simulation
    from app.tasks import run_simulation
    from app.schemas import SimulationStart as SS

    # Accept body or use defaults
    if body is None:
        body = SS()

    project = await _get_user_project(project_id, user.id, db)
    if not project.document_text:
        raise HTTPException(status_code=400, detail="Upload a document first")

    # Build config dict with audience settings
    cfg = body.config or SimulationConfig()
    config_dict = {
        "max_agents": cfg.max_agents,
        "max_rounds": cfg.max_rounds,
        "silent_ratio": cfg.silent_ratio,
        "agent_temperature": cfg.agent_temperature,
    }
    if cfg.audience:
        config_dict["audience"] = cfg.audience.model_dump()

    sim = Simulation(project_id=project.id, config=config_dict)
    db.add(sim)
    await db.commit()
    await db.refresh(sim)

    # Launch Celery task
    run_simulation.delay(sim.id)

    return {"simulation_id": sim.id, "status": "pending"}


@router.get("/{project_id}/simulations")
async def list_simulations(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models import Simulation

    project = await _get_user_project(project_id, user.id, db)
    result = await db.execute(
        select(Simulation)
        .where(Simulation.project_id == project.id)
        .order_by(Simulation.created_at.desc())
    )
    sims = result.scalars().all()
    return [
        {
            "id": s.id,
            "status": s.status,
            "total_rounds": s.total_rounds,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in sims
    ]


async def _get_user_project(project_id: str, user_id: str, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _project_out(p: Project) -> ProjectOut:
    return ProjectOut(
        id=p.id,
        title=p.title,
        document_filename=p.document_filename,
        has_document=bool(p.document_text),
        entities_json=p.entities_json,
        created_at=p.created_at,
    )
