"""Pick a 15-player squad with mixed-integer linear programming.

Usage: python3 pick_squad.py [gameweek]
"""
import sys

import pulp

from fpl_model import Gameweek

BUDGET = 1000  # tenths of a million
BENCH_WEIGHT = 0.1
# element_type: (label, squad size, fewest starters, most starters)
POSITIONS = {1: ("GK", 2, 1, 1), 2: ("DEF", 5, 3, 5), 3: ("MID", 5, 2, 5), 4: ("FWD", 3, 1, 3)}


def pick(players, points):
    model = pulp.LpProblem("fpl", pulp.LpMaximize)
    squad = pulp.LpVariable.dicts("squad", players, cat="Binary")
    start = pulp.LpVariable.dicts("start", players, cat="Binary")
    captain = pulp.LpVariable.dicts("captain", players, cat="Binary")

    model += pulp.lpSum(points[i] * (start[i] + captain[i] + BENCH_WEIGHT * (squad[i] - start[i]))
                        for i in players)
    model += pulp.lpSum(players[i]["now_cost"] * squad[i] for i in players) <= BUDGET
    model += pulp.lpSum(start.values()) == 11
    model += pulp.lpSum(captain.values()) == 1
    for i in players:
        model += start[i] <= squad[i]
        model += captain[i] <= start[i]
    for position, (_, size, fewest, most) in POSITIONS.items():
        ids = [i for i in players if players[i]["element_type"] == position]
        model += pulp.lpSum(squad[i] for i in ids) == size
        model += pulp.lpSum(start[i] for i in ids) >= fewest
        model += pulp.lpSum(start[i] for i in ids) <= most
    for team in {p["team"] for p in players.values()}:
        model += pulp.lpSum(squad[i] for i in players if players[i]["team"] == team) <= 3

    model.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[model.status] != "Optimal":
        raise SystemExit("No valid squad found.")
    return [(i, "captain" if captain[i].value() > 0.5 else
             "start" if start[i].value() > 0.5 else "bench")
            for i in players if squad[i].value() > 0.5]


def main():
    gw = Gameweek(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    points = {i: gw.predict(i) for i in gw.players}
    chosen = pick(gw.players, points)

    print(f"Squad for gameweek {gw.number}")
    order = {"captain": 0, "start": 0, "bench": 1}
    for i, role in sorted(chosen, key=lambda c: (order[c[1]], gw.players[c[0]]["element_type"])):
        p = gw.players[i]
        print(f"{role:8} {POSITIONS[p['element_type']][0]:4} {p['web_name']:18} "
              f"{p['now_cost'] / 10:5.1f}  {points[i]:5.1f}")
    print("Total cost:", sum(gw.players[i]["now_cost"] for i, _ in chosen) / 10)


if __name__ == "__main__":
    main()
