# Contributing

Thanks for considering a contribution to Synthetic Focus Group.

This project is still early, so the most valuable contributions are the ones
that make the system easier to run, test, inspect, and adapt.

## Development Setup

```bash
git clone https://github.com/asw84/synthetic_focus_group.git
cd synthetic_focus_group
cp .env.example .env
docker compose up -d --build
```

Open:

```text
http://localhost:8010
```

## Useful Checks

From the repository root:

```bash
docker compose config
```

From `backend/` with dependencies installed:

```bash
pytest
```

If you cannot run the full stack, include that in your pull request notes.

## Pull Request Guidelines

- Keep changes focused and explain the user-facing impact.
- Add or update documentation when behavior changes.
- Avoid committing `.env`, API keys, generated data, or local database files.
- Include screenshots for UI changes when possible.
- Prefer small, reviewable pull requests over large rewrites.

## Good First Issues

- Add provider adapters for other OpenAI-compatible APIs.
- Add deterministic fixtures for persona generation.
- Improve report export formatting.
- Add sample input documents and expected report snapshots.
- Improve Docker health checks.

## Maintainer Notes

The project goal is to stay useful for builders who need affordable qualitative
pre-research before they talk to real users. Features should make the simulation
more transparent, repeatable, and auditable.

Avoid positioning changes that imply Synthetic Focus Group proves demand or
replaces real customer discovery. The intended product promise is narrower and
more trustworthy: find objections, blind spots, and better validation questions
before spending real money.
