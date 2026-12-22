"""Tests for the squad rules. All data here is synthetic: no real players.

Each test tempts the solver to break one rule by making that pay off.
"""
from collections import Counter

import pytest

from pick_squad import pick

GK, DEF, MID, FWD = 1, 2, 3, 4
SQUAD = {GK: 2, DEF: 5, MID: 5, FWD: 3}


@pytest.fixture
def pool():
    """Ten clubs with three players per position, all costing 5.0."""
    slots = [(team, position) for team in range(1, 11)
             for position in SQUAD for _ in range(3)]
    return {i: {"team": team, "element_type": position, "now_cost": 50}
            for i, (team, position) in enumerate(slots, start=1)}


def favour(players, attribute, value):
    """Give 10 points to players with a matching attribute, 1 to the rest."""
    return {i: 10 if p[attribute] == value else 1 for i, p in players.items()}


def count_positions(players, chosen, roles=("captain", "start", "bench")):
    return Counter(players[i]["element_type"]
                   for i, role in chosen if role in roles)


def test_budget_is_respected(pool):
    for i, player in pool.items():
        player["now_cost"] = 100 if i % 2 else 40
    chosen = pick(pool, favour(pool, "now_cost", 100))
    assert sum(pool[i]["now_cost"] for i, _ in chosen) <= 1000


def test_impossible_budget_is_reported(pool):
    for player in pool.values():
        player["now_cost"] = 67  # 15 x 6.7 = 100.5
    with pytest.raises(SystemExit, match="No valid squad"):
        pick(pool, dict.fromkeys(pool, 1))


@pytest.mark.parametrize("favourite", SQUAD)
def test_squad_has_the_right_positions(pool, favourite):
    chosen = pick(pool, favour(pool, "element_type", favourite))
    assert count_positions(pool, chosen) == SQUAD


@pytest.mark.parametrize("unwanted", SQUAD)
@pytest.mark.parametrize("favourite", SQUAD)
def test_formation_is_legal(pool, favourite, unwanted):
    points = favour(pool, "element_type", favourite)
    points.update({i: 0 for i, p in pool.items()
                   if p["element_type"] == unwanted})
    starters = count_positions(pool, pick(pool, points), ("captain", "start"))
    assert sum(starters.values()) == 11
    assert starters[GK] == 1
    assert 3 <= starters[DEF] <= 5
    assert 2 <= starters[MID] <= 5
    assert 1 <= starters[FWD] <= 3


def test_no_more_than_three_players_per_club(pool):
    chosen = pick(pool, favour(pool, "team", 1))
    clubs = Counter(pool[i]["team"] for i, _ in chosen)
    assert clubs[1] == 3
    assert max(clubs.values()) <= 3


def test_one_captain_who_is_the_best_starter(pool):
    points = dict.fromkeys(pool, 1)
    best = next(i for i, p in pool.items() if p["element_type"] == MID)
    points[best] = 10
    captains = [i for i, role in pick(pool, points) if role == "captain"]
    assert captains == [best]


def test_captain_must_be_a_starter(pool):
    points = dict.fromkeys(pool, 1)
    points[1] = 100
    pool[1]["now_cost"] = 1001  # best player, but over budget alone
    chosen = dict(pick(pool, points))
    assert 1 not in chosen
    assert list(chosen.values()).count("captain") == 1
