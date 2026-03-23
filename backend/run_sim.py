"""Launch simulation for SFG Self-Test with enriched audience config."""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.config import get_settings
from app.models import Project, Simulation, SimulationStatus
from app.tasks import run_simulation

settings = get_settings()

async def main():
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as db:
        # Find SFG Self-Test Enriched
        result = await db.execute(
            select(Project).order_by(Project.created_at.desc())
        )
        projects = result.scalars().all()
        project = None
        for p in projects:
            if "Self-Test Enriched" in (p.title or ""):
                project = p
                break

        if not project:
            print("Project not found!")
            return

        print(f"Project: {project.title}")
        print(f"Document: {len(project.document_text or '')} chars")

        # Create simulation with audience config
        sim = Simulation(
            project_id=project.id,
            config={
                "max_agents": 10,
                "max_rounds": 5,
                "silent_ratio": 0.2,
                "agent_temperature": 0.85,
                "audience": {
                    "region": "Москва",
                    "age_min": 25,
                    "age_max": 40,
                    "income_level": "high",
                    "language": "ru",
                    "custom_context": "стартап-фаундеры, продакт-менеджеры, tech early adopters, люди из IT и маркетинга",
                },
            },
        )
        db.add(sim)
        await db.commit()
        await db.refresh(sim)
        print(f"Simulation ID: {sim.id}")
        print(f"Config: {sim.config}")
        print(f"\nLaunching Celery task...")

        # Launch
        run_simulation.delay(sim.id)
        print("Task sent! Monitoring...")

        # Poll status
        for i in range(60):
            await asyncio.sleep(5)
            await db.refresh(sim)
            print(f"  [{i*5:3d}s] Status: {sim.status}")
            if sim.status in ("completed", "failed"):
                break

        if sim.status == "completed":
            print(f"\n=== RESULTS ===")
            print(f"  Rounds: {sim.total_rounds}")
            print(f"  Early stopped: {sim.early_stopped}")
            print(f"  Tokens: {sim.token_usage}")
            print(f"  Cost: ${sim.cost_usd:.4f}")

            # Get agents
            from app.models import Agent, Report
            agents_result = await db.execute(
                select(Agent).where(Agent.simulation_id == sim.id)
            )
            agents = agents_result.scalars().all()
            print(f"\n=== AGENTS ({len(agents)}) ===")
            for a in agents:
                print(f"  [{a.initial_stance:8s}] {a.name} — {a.role}")
                print(f"             BG: {(a.background or '')[:100]}")

            # Get report
            report_result = await db.execute(
                select(Report).where(Report.simulation_id == sim.id)
            )
            report = report_result.scalar_one_or_none()
            if report:
                print(f"\n=== REPORT METRICS ===")
                print(f"  Risk Score:    {report.risk_score}")
                print(f"  Sentiment:     {report.sentiment_avg}")
                print(f"  Virality:      {report.virality_score}")
                print(f"  Controversy:   {report.controversy_score}")
                print(f"\n=== KEY FINDINGS ===")
                for f in (report.key_findings or []):
                    print(f"  • {f}")
                print(f"\n=== RECOMMENDATIONS ===")
                for r in (report.recommendations or []):
                    print(f"  → {r}")
                print(f"\n=== FULL REPORT (first 2000 chars) ===")
                print(report.markdown[:2000])
        elif sim.status == "failed":
            print(f"\n❌ FAILED: {sim.error_message}")

asyncio.run(main())
