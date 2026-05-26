"""FastAPI HTTP wrapper for the sim engine.

Run locally:
    uvicorn sportscape_nba_sim.api:app --reload

Docs at /docs (Swagger) and /redoc.
"""

from __future__ import annotations

from fastapi import FastAPI

from . import __version__
from .engine import sim_season, sim_seasons_n
from .models import SeasonResult, SimDistribution, SimDistributionRequest, SimRequest

app = FastAPI(
    title="sportscape-nba-sim",
    version=__version__,
    description="NBA season simulator. Part of Sportscape.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/sim/season", response_model=SeasonResult)
def simulate_season(req: SimRequest) -> SeasonResult:
    """Simulate one NBA season. Returns standings, playoff bracket, champion."""
    return sim_season(req.team_strengths, seed=req.seed)


@app.post("/sim/season/distribution", response_model=SimDistribution)
def simulate_distribution(req: SimDistributionRequest) -> SimDistribution:
    """Run N season sims, return aggregated probability distribution."""
    return sim_seasons_n(req.team_strengths, n=req.n, seed=req.seed)
