# Roadmap

Synthetic Focus Group is an early-stage open-source project. The roadmap focuses
on making synthetic pre-research workflows more transparent, reproducible, and
useful for small teams.

## Near Term

- Add reproducible sample projects and input documents.
- Add deterministic tests for persona schema validation.
- Add report snapshot tests for common research scenarios.
- Improve provider-agnostic LLM configuration.
- Add Docker health checks for backend, worker, Postgres, and Redis.
- Improve README screenshots and demo assets.

## Research Quality

- Add audience presets for common product categories.
- Add confidence labels to report findings.
- Separate direct persona quotes from model-generated synthesis.
- Add contradiction detection across rounds.
- Add stronger "what to validate with real users" sections in reports.
- Add explicit "synthetic insight vs real validation needed" labels.
- Add interview-guide generation from the strongest objections.

## Product Experience

- Add report comparison across multiple simulations.
- Add export options for Markdown, DOCX, and PDF.
- Improve moderator injection UX.
- Add project templates for landing pages, ads, B2B offers, and investor decks.
- Add an "AI product red team" mode focused on adversarial critique.
- Add a "first look" summary that separates useful objections from unsupported
  speculation.

## Operations

- Add Alembic migrations.
- Add CI for linting, tests, and Docker build validation.
- Add dependency scanning.
- Add deployment notes for a hardened public environment.

## Community

- Label good first issues.
- Add example workflows from real product research use cases.
- Document contribution areas for LLM providers, evaluation, UI, and security.
- Document positioning guidelines so contributors do not overclaim that the tool
  replaces real users.
