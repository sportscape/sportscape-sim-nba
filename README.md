# sportscape-sim-nba

NBA season simulator. Part of [Sportscape](https://github.com/sportscape).

A Python library + HTTP service that simulates NBA seasons — final standings, playoff brackets, championship odds — given per-team strength ratings. Designed for trade-impact analysis, what-if scenarios, and any product that needs to answer *"what would happen if...?"*

## Install

```bash
pip install sportscape-sim-nba
```

## Use as a library

```python
from sportscape_sim_nba import sim_season, sim_seasons_n

# One season
result = sim_season({
    "BOS": 5.2, "DEN": 4.8, "MIL": 3.7,  # ... 30 teams
}, seed=42)

print(result.champion)              # e.g. "BOS"
print(result.standings[0])          # top team

# Probability distributions over many sims
dist = sim_seasons_n(team_strengths, n=1000, seed=42)
print(dist.championship_odds["BOS"])    # e.g. 0.18
print(dist.win_totals_p50["BOS"])       # median wins
```

## Use as a service

```bash
pip install "sportscape-sim-nba[server]"
uvicorn sportscape_sim_nba.api:app
```

Then:
```bash
curl -X POST localhost:8000/sim/season \
  -H "Content-Type: application/json" \
  -d '{"team_strengths": {"BOS": 5.2, ...}, "seed": 42}'
```

## Architecture

```
sportscape_sim_nba/
├── engine.py      # core sim (pure Python, deterministic with seed)
├── models.py      # Pydantic schemas for the public API
├── api.py         # FastAPI HTTP wrapper
└── teams.py       # NBA team metadata (conferences, divisions)
```

The engine is **decoupled from data sources** — callers provide team strengths however they compute them (from salaries, real Win Shares, projections, or hand-rolled estimates). The engine doesn't fetch anything.

## SDKs in other languages

The Python package *is* the engine. For other languages, hit the HTTP API:
- **TypeScript/JavaScript**: `fetch()` the deployed service (or wait for `@sportscape/sim-nba-client`)
- **R, Go, Ruby**: HTTP wrappers — contributions welcome

The HTTP API is the contract. All language SDKs are thin wrappers around it.

## Tier roadmap

| Tier | Status | What |
|---|---|---|
| 1 | **v1 (today)** | Team-level outcomes — standings, playoff bracket, champion |
| 2 | Coming | Player-level box scores — stat leaders, MVP races |
| 3 | Later | Possession-by-possession — momentum, fatigue, foul trouble |
| 4 | Future | Multi-season — injuries, FA, draft, GM career mode |

## License

MIT.
