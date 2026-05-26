"""Smoke tests for the sim engine. Must stay deterministic — no network, no clocks."""

from __future__ import annotations

from sportscape_sim_nba import sim_season, sim_seasons_n
from sportscape_sim_nba.teams import ALL_TEAMS


def default_strengths() -> dict[str, float]:
    return {team: 0.0 for team in ALL_TEAMS}


def test_sim_season_returns_all_30_standings() -> None:
    result = sim_season(default_strengths(), seed=42)
    assert len(result.standings) == 30
    assert sum(e.games_played for e in result.standings) > 0


def test_sim_season_produces_a_champion() -> None:
    result = sim_season(default_strengths(), seed=42)
    assert result.champion in ALL_TEAMS


def test_sim_season_is_deterministic_with_seed() -> None:
    r1 = sim_season(default_strengths(), seed=42)
    r2 = sim_season(default_strengths(), seed=42)
    assert r1.champion == r2.champion
    assert [e.team for e in r1.standings] == [e.team for e in r2.standings]
    assert [e.wins for e in r1.standings] == [e.wins for e in r2.standings]


def test_dominant_team_wins_more_championships() -> None:
    strengths = default_strengths()
    strengths["BOS"] = 12.0  # heavy favorite (~12 pts better than average)
    dist = sim_seasons_n(strengths, n=200, seed=42)
    # Should win >> 1/30 = 3.3% of the time
    assert dist.championship_odds["BOS"] > 0.4


def test_distribution_championship_odds_sum_to_one() -> None:
    dist = sim_seasons_n(default_strengths(), n=100, seed=42)
    total = sum(dist.championship_odds.values())
    assert abs(total - 1.0) < 0.01


def test_distribution_win_totals_within_bounds() -> None:
    dist = sim_seasons_n(default_strengths(), n=100, seed=42)
    for team in ALL_TEAMS:
        p10 = dist.win_totals_p10[team]
        p50 = dist.win_totals_p50[team]
        p90 = dist.win_totals_p90[team]
        assert 0 <= p10 <= p50 <= p90
        assert p90 <= 100  # synthetic schedule has ~87 games; no team wins more
