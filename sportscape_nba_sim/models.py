"""Pydantic models — the public API surface for both library and HTTP consumers."""

from __future__ import annotations

from pydantic import BaseModel, Field


class StandingsEntry(BaseModel):
    team: str
    wins: int = 0
    losses: int = 0

    @property
    def games_played(self) -> int:
        return self.wins + self.losses

    @property
    def win_pct(self) -> float:
        return self.wins / max(1, self.games_played)


class PlayoffSeries(BaseModel):
    higher_seed: str
    lower_seed: str
    games: list[str] = Field(default_factory=list, description="Winner of each game in order")
    winner: str


class SeasonResult(BaseModel):
    standings: list[StandingsEntry]
    playoff_seeds: dict[str, list[str]] = Field(description="Conference → top-8 team list")
    playoff_rounds: dict[str, list[PlayoffSeries]] = Field(
        description="round_1 | round_2 | conference_finals | finals"
    )
    champion: str


class SimDistribution(BaseModel):
    n: int = Field(description="Number of simulated seasons aggregated")
    win_totals_p50: dict[str, int] = Field(description="Median wins per team")
    win_totals_p10: dict[str, int] = Field(description="10th percentile (downside)")
    win_totals_p90: dict[str, int] = Field(description="90th percentile (upside)")
    playoff_odds: dict[str, float] = Field(description="P(make playoffs) per team")
    finals_odds: dict[str, float] = Field(description="P(reach NBA Finals) per team")
    championship_odds: dict[str, float] = Field(description="P(win championship) per team")


# Request models for the HTTP API ---------------------------------------------

class SimRequest(BaseModel):
    team_strengths: dict[str, float] = Field(
        description="Team abbreviation → strength rating (SRS-like, ~points above average)"
    )
    seed: int | None = Field(default=None, description="RNG seed for determinism")


class SimDistributionRequest(SimRequest):
    n: int = Field(default=1000, ge=1, le=10_000, description="Number of season sims to run")
