# Synthetic Focus Group

Synthetic Focus Group is an open-source first-pass research simulator for
stress-testing product ideas before real customer discovery.

It creates a panel of synthetic personas, lets them challenge an idea in a
multi-round discussion, and turns the resulting objections into a practical
validation plan.

The product is intentionally framed as pre-research, not as a replacement for
real users. It helps founders, marketers, product teams, and researchers get a
fast first look at unclear messaging, hidden risks, adoption blockers, emotional
reactions, and questions worth asking real people next.

## Why This Exists

Early product decisions are often made with too little feedback. Traditional
focus groups are expensive, slow, and hard to run repeatedly. Synthetic Focus
Group gives builders a local, inspectable, and hackable reference implementation
for rapid qualitative pre-research workflows.

The project came from a simple experience: a panel of AI critics can be brutally
useful before a builder falls too deeply in love with an idea. Synthetic Focus
Group packages that "product red team" workflow into a repeatable tool.

This project does not prove demand. It helps you ask better questions before you
test demand.

## Positioning

Synthetic Focus Group sits between a private brainstorm and real customer
research.

Use it when you need:

- a first-pass read on an idea, offer, pitch, landing page, or document;
- likely objections from different audience segments;
- an adversarial review before building or buying traffic;
- better interview, survey, and experiment questions;
- a fast way to find confusing claims and weak assumptions.

Do not use it as:

- proof that customers will buy;
- a statistically valid survey;
- a substitute for interviews, usability tests, sales calls, or production data.

The simplest promise:

```text
Stress-test your idea with a synthetic audience before spending money on real research.
```

See [POSITIONING.md](POSITIONING.md) for the detailed product framing and
messaging principles.

## Highlights

- Multi-agent audience simulation with up to 30 personas.
- Round-based discussion where personas can react to each other.
- Moderator injection for follow-up questions during a simulation.
- Document ingestion for PDF, DOCX, and text inputs.
- Adversarial product review that surfaces objections, blind spots, and unclear
  messaging.
- Report sections that help turn synthetic reactions into real-world validation
  questions.
- Async processing with Celery and Redis.
- FastAPI backend with JWT authentication.
- PostgreSQL persistence for projects, personas, simulations, and reports.
- Local-first Docker Compose setup.
- Markdown report generation with risk, sentiment, virality, and key findings.

## Architecture

```text
Frontend SPA
  HTML, CSS, JavaScript, Chart.js
        |
FastAPI backend
  Auth, projects, simulations, reports
        |
Celery worker
  Extract -> Personas -> Simulate -> Analyze -> Report
        |
PostgreSQL + Redis + LLM provider
```

The backend uses an OpenAI-compatible LLM API configuration. The default examples
use MiniMax models, but the provider layer is intentionally small so maintainers
can adapt it to other compatible APIs.

## Quick Start

### Requirements

- Docker and Docker Compose
- An LLM API key compatible with the configured provider

### Run Locally

```bash
git clone https://github.com/asw84/synthetic_focus_group.git
cd synthetic_focus_group
cp .env.example .env
```

Edit `.env` and set at least:

```env
MINIMAX_API_KEY=your-api-key
JWT_SECRET=replace-with-a-long-random-string
```

Start the stack:

```bash
docker compose up -d --build
```

Open the app:

```text
http://localhost:8010
```

API documentation is available at:

```text
http://localhost:8010/docs
```

## API Overview

Base URL:

```text
http://localhost:8010/api
```

Core endpoints:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Create an account |
| `POST` | `/api/auth/login` | Get a JWT token |
| `POST` | `/api/projects` | Create a project |
| `GET` | `/api/projects` | List projects |
| `POST` | `/api/projects/{id}/upload` | Upload PDF, DOCX, or text |
| `POST` | `/api/projects/{id}/simulate` | Start a simulation |
| `GET` | `/api/simulations/{id}/status` | Check simulation status |
| `GET` | `/api/simulations/{id}/report` | Fetch the generated report |
| `POST` | `/api/simulations/{id}/inject` | Add a moderator question |

## Example Workflow

```bash
export SFG_DEMO_EMAIL="demo@example.com"
export SFG_DEMO_PASSWORD="<choose-a-local-demo-password>"

curl -X POST http://localhost:8010/api/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\": \"$SFG_DEMO_EMAIL\", \"password\": \"$SFG_DEMO_PASSWORD\"}"

TOKEN=$(curl -s -X POST http://localhost:8010/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\": \"$SFG_DEMO_EMAIL\", \"password\": \"$SFG_DEMO_PASSWORD\"}" \
  | jq -r '.access_token')

PROJECT_ID=$(curl -s -X POST http://localhost:8010/api/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "New product offer test"}' \
  | jq -r '.id')

curl -X POST "http://localhost:8010/api/projects/$PROJECT_ID/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@offer.pdf"

curl -X POST "http://localhost:8010/api/projects/$PROJECT_ID/simulate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "max_agents": 12,
      "max_rounds": 4,
      "audience": {
        "region": "Minsk",
        "age_min": 25,
        "age_max": 45,
        "income_level": "middle"
      }
    }
  }'
```

## Repository Layout

```text
backend/
  app/
    routers/        API route modules
    services/       simulation, personas, analysis, reporting
    main.py         FastAPI application entry point
  static/           browser UI
  pyproject.toml    backend package metadata and dependencies
benchmarks/         experiment scripts and benchmark scenarios
docker-compose.yml  local development stack
```

## Limitations

Synthetic personas can reveal likely objections, useful hypotheses, and better
questions. They cannot prove market demand.

Treat every output as research preparation, not as a substitute for interviews,
user testing, sales calls, surveys, or real-world behavior.

Known limitations:

- Persona quality depends on the configured model and prompts.
- Reports may contain plausible but incorrect assumptions.
- Demographic enrichment is directional and should be audited before serious use.
- Synthetic consensus can be misleading if it is not followed by real validation.
- Production deployments should use managed secrets, TLS, migrations, and
  hardened CORS settings.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for planned work. The next priorities are better
evaluation fixtures, provider-agnostic LLM configuration, report export polish,
and security hardening for public deployments.

## Contributing

Contributions are welcome. Good first areas include:

- test fixtures for persona generation and report quality;
- additional LLM provider adapters;
- UI polish for report inspection;
- Docker and deployment improvements;
- documentation examples for real research workflows.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the project workflow.

## Security

Please do not open public issues for security-sensitive findings. See
[SECURITY.md](SECURITY.md) for responsible disclosure guidance.

## License

MIT. See [LICENSE](LICENSE).
