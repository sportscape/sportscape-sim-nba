"""Core NBA season simulator (Tier 1: team-level outcomes).

The engine takes per-team strength ratings as input and simulates a full
season — regular season → playoff seeding → bracket → champion. It does
not fetch any data; callers compute strengths however they like.

Deterministic: same `seed` → same result.
"""

from __future__ import annotations

import random
from collections import defaultdict

from .models import PlayoffSeries, SeasonResult, SimDistribution, StandingsEntry
from .teams import ALL_TEAMS, CONFERENCES

# Calibration constants
HCA_STRENGTH_POINTS = 3.0       # NBA home-court advantage ≈ 3 points
SPREAD_WIN_PROB_SLOPE = 0.034   # 1 point of spread ≈ 3.4% win prob shift


def win_probability(home_strength: float, away_strength: float,
                    hca: float = HCA_STRENGTH_POINTS) -> float:
    """P(home team wins) from strength differential. Linear in spread, clamped."""
    spread = (home_strength - away_strength) + hca
    return max(0.001, min(0.999, 0.5 + spread * SPREAD_WIN_PROB_SLOPE))


def generate_synthetic_schedule(teams: list[str] | None = None,
                                meetings_per_pair: int = 3,
                                rng: random.Random | None = None) -> list[tuple[str, str]]:
    """Stand-in schedule: each pair plays N games, ~split home/away.

    Real NBA schedule is non-uniform (4 vs division, 2-4 vs conference, 2 vs other conference).
    For Tier 1 sim purposes the uniform approximation is fine — replace with a real
    schedule loader if calibration matters.
    """
    rng = rng or random.Random()
    teams = teams or ALL_TEAMS
    schedule: list[tuple[str, str]] = []
    for i, a in enumerate(teams):
        for b in teams[i + 1:]:
            home_for_a = meetings_per_pair // 2 + (meetings_per_pair % 2)
            home_for_b = meetings_per_pair - home_for_a
            schedule.extend([(a, b)] * home_for_a)
            schedule.extend([(b, a)] * home_for_b)
    rng.shuffle(schedule)
    return schedule


def sim_game(home: str, away: str, strengths: dict[str, float],
             rng: random.Random) -> str:
    """Sim one game, return winner abbreviation."""
    return home if rng.random() < win_probability(strengths[home], strengths[away]) else away


def sim_series_bo7(higher_seed: str, lower_seed: str,
                   strengths: dict[str, float],
                   rng: random.Random) -> PlayoffSeries:
    """Best-of-7. Higher seed has home court in games 1, 2, 5, 7."""
    home_pattern = [higher_seed, higher_seed, lower_seed, lower_seed,
                    higher_seed, lower_seed, higher_seed]
    wins = {higher_seed: 0, lower_seed: 0}
    games: list[str] = []
    for i in range(7):
        home = home_pattern[i]
        away = lower_seed if home == higher_seed else higher_seed
        winner = sim_game(home, away, strengths, rng)
        games.append(winner)
        wins[winner] += 1
        if wins[winner] == 4:
            break
    winner = higher_seed if wins[higher_seed] == 4 else lower_seed
    return PlayoffSeries(higher_seed=higher_seed, lower_seed=lower_seed,
                         games=games, winner=winner)


def sim_season(team_strengths: dict[str, float],
               schedule: list[tuple[str, str]] | None = None,
               seed: int | None = None) -> SeasonResult:
    """Simulate one NBA season end-to-end (regular season + playoffs)."""
    rng = random.Random(seed)
    if schedule is None:
        schedule = generate_synthetic_schedule(list(team_strengths.keys()), rng=rng)

    # Regular season ---------------------------------------------------------
    standings = {team: StandingsEntry(team=team) for team in team_strengths}
    for home, away in schedule:
        winner = sim_game(home, away, team_strengths, rng)
        loser = away if winner == home else home
        standings[winner].wins += 1
        standings[loser].losses += 1

    # Playoff seeding (top 8 per conference) ---------------------------------
    seeds: dict[str, list[str]] = {}
    for conf, teams in CONFERENCES.items():
        # Filter to teams the caller actually provided strengths for
        present = [t for t in teams if t in standings]
        ranked = sorted(
            [standings[t] for t in present],
            key=lambda e: (-e.win_pct, -e.wins, rng.random()),  # tiebreak random
        )
        seeds[conf] = [e.team for e in ranked[:8]]

    # Playoffs ---------------------------------------------------------------
    rounds: dict[str, list[PlayoffSeries]] = {
        "round_1": [], "round_2": [], "conference_finals": [], "finals": [],
    }
    conf_champions: dict[str, str] = {}
    for conf, seeded in seeds.items():
        if len(seeded) < 8:
            continue
        # Round 1: 1v8, 2v7, 3v6, 4v5
        r1 = [
            sim_series_bo7(seeded[0], seeded[7], team_strengths, rng),
            sim_series_bo7(seeded[1], seeded[6], team_strengths, rng),
            sim_series_bo7(seeded[2], seeded[5], team_strengths, rng),
            sim_series_bo7(seeded[3], seeded[4], team_strengths, rng),
        ]
        rounds["round_1"].extend(r1)
        # Round 2
        r2a = sim_series_bo7(r1[0].winner, r1[3].winner, team_strengths, rng)
        r2b = sim_series_bo7(r1[1].winner, r1[2].winner, team_strengths, rng)
        rounds["round_2"].extend([r2a, r2b])
        # Conference finals
        cf = sim_series_bo7(r2a.winner, r2b.winner, team_strengths, rng)
        rounds["conference_finals"].append(cf)
        conf_champions[conf] = cf.winner

    # NBA Finals -------------------------------------------------------------
    if len(conf_champions) == 2:
        east = conf_champions["EAST"]
        west = conf_champions["WEST"]
        finals_higher = east if standings[east].win_pct >= standings[west].win_pct else west
        finals_lower = west if finals_higher == east else east
        finals = sim_series_bo7(finals_higher, finals_lower, team_strengths, rng)
        rounds["finals"].append(finals)
        champion = finals.winner
    else:
        # Edge case: only one conference simmed (e.g. test with subset)
        champion = next(iter(conf_champions.values()), "")

    return SeasonResult(
        standings=sorted(standings.values(), key=lambda e: -e.win_pct),
        playoff_seeds=seeds,
        playoff_rounds=rounds,
        champion=champion,
    )


def sim_seasons_n(team_strengths: dict[str, float],
                  n: int = 1000,
                  schedule: list[tuple[str, str]] | None = None,
                  seed: int | None = None) -> SimDistribution:
    """Run N season sims and aggregate into a probability distribution."""
    rng = random.Random(seed)
    win_totals: dict[str, list[int]] = defaultdict(list)
    playoff_count: dict[str, int] = defaultdict(int)
    finals_count: dict[str, int] = defaultdict(int)
    championship_count: dict[str, int] = defaultdict(int)

    for _ in range(n):
        sub_seed = rng.randrange(2**31)
        result = sim_season(team_strengths, schedule=schedule, seed=sub_seed)
        for entry in result.standings:
            win_totals[entry.team].append(entry.wins)
        for conf_seeds in result.playoff_seeds.values():
            for team in conf_seeds:
                playoff_count[team] += 1
        for series in result.playoff_rounds.get("finals", []):
            finals_count[series.higher_seed] += 1
            finals_count[series.lower_seed] += 1
        if result.champion:
            championship_count[result.champion] += 1

    def percentile(values: list[int], pct: float) -> int:
        if not values:
            return 0
        idx = max(0, min(len(values) - 1, int(len(values) * pct)))
        return sorted(values)[idx]

    return SimDistribution(
        n=n,
        win_totals_p50={t: percentile(ws, 0.50) for t, ws in win_totals.items()},
        win_totals_p10={t: percentile(ws, 0.10) for t, ws in win_totals.items()},
        win_totals_p90={t: percentile(ws, 0.90) for t, ws in win_totals.items()},
        playoff_odds={t: playoff_count[t] / n for t in team_strengths},
        finals_odds={t: finals_count[t] / n for t in team_strengths},
        championship_odds={t: championship_count[t] / n for t in team_strengths},
    )
