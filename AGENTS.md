# AGENTS.md

Shared project guide for coding agents (Claude Code, Codex, etc.). Agent-specific overrides live in `CLAUDE.md`.

## Project Overview

`sportscape-sim-nba` is the Sportscape NBA season simulator. Python library + FastAPI HTTP service. The engine simulates NBA seasons from per-team strength ratings → returns standings, playoff brackets, championship odds.

Part of the **Sportscape** brand — sports data viz + games built on free/community sports data. Companion repos:
- [`frontoffice`](https://github.com/sportscape/frontoffice) — the consumer GM workbench (the primary client of this sim)
- [`frontoffice-scraper-nba`](https://github.com/sportscape/frontoffice-scraper-nba) — NBA salary data

## Why this exists as its own repo

Sim engines have broader value than any one app. Naming this under the `sportscape-` prefix (vs. `frontoffice-`) signals it's a standalone library / service, intended for:
- Frontoffice's trade-impact UI (primary consumer)
- Future Sportscape apps (what-if simulator, daily puzzles)
- External users: analysts writing Twitter threads, journalists writing "what if" articles, devs building competing tools

## Architecture

```
sportscape-sim-nba/
├── sportscape_sim_nba/
│   ├── engine.py          # core sim — pure Python, deterministic with seed
│   ├── models.py          # Pydantic schemas (public API surface)
│   ├── api.py             # FastAPI HTTP wrapper
│   └── teams.py           # NBA team metadata
├── tests/
├── pyproject.toml
└── .github/workflows/ci.yml
```

### Design rules

1. **Engine is decoupled from data sources.** It accepts structured input (team strengths, schedules), never fetches anything. Easier to test, reuse, and reason about.
2. **Deterministic with a seed.** Every sim function takes `seed: int | None`. Same seed = same result. This is non-negotiable — debuggability and reproducibility depend on it.
3. **Public API surface = Pydantic models.** Internal types can be whatever; what crosses the API boundary is Pydantic.
4. **HTTP API is the source of truth for non-Python consumers.** TS, R, Go, etc. SDKs are thin wrappers around the HTTP API, not separate implementations.

## Tier roadmap

| Tier | Status | What it does |
|---|---|---|
| **1** | **v1** | Team-level: team_strengths → final standings, playoff bracket, champion |
| **2** | next | Player-level box scores: realistic per-game stat lines, stat leaders, MVP races |
| **3** | later | Possession-level: play-by-play with fatigue, foul trouble, momentum |
| **4** | future | Multi-season: injuries, FA, draft, GM career arc |

Each tier extends the API without breaking the previous one. Tier 1 functions keep working in Tier 2.

## Getting Started

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run tests
pytest -v

# Run the HTTP service locally
uvicorn sportscape_sim_nba.api:app --reload
# → http://localhost:8000/docs
```

## Calibration

The Tier 1 model uses an empirical mapping from strength differential to game-win probability (~3.4% per point of spread, NBA league average). Home-court is worth ~3 points of strength. These are reasonable defaults but not deeply tuned — when more data is available, calibrate against historical seasons.

## Conventions

- Python 3.11+, type hints everywhere
- Ruff for lint, pytest for tests
- Commit messages: `feat:`, `fix:`, `chore:`, `perf:`, etc. (conventional commits)
- Public functions get docstrings; internal helpers get them only when non-obvious
- No fetching from inside the engine. Tests must not require network.

## Git Workflow

Single branch (`main`) with feature branches for non-trivial changes. CI runs on every PR (lint + tests).

## Deployment

Target host for the HTTP service: **Fly.io free tier**. Build a Dockerfile and `fly.toml` when ready to deploy. Until then, the service runs locally only.

## Rules for AI agents

- **Never `git push` without explicit user permission in the current turn.** Local commits and edits are fine; pushing affects shared state and downstream consumers. Same rule for PRs, merges, force-pushes, branch deletions.
- **Sims must stay deterministic.** Don't introduce non-deterministic behavior (real-time clocks, unseeded RNG, etc.) into engine code. If you must, gate it behind an explicit `nondeterministic=True` flag.
- **Don't couple the engine to a data source.** If you want the engine to "fetch the latest stats," it doesn't — write a separate loader, pass results into the engine.
