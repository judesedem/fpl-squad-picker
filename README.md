# FPL Squad Picker

Picks a Fantasy Premier League squad and captain within budget using mixed-integer linear programming.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python3 pick_squad.py        # or: python3 pick_squad.py 17
```

With no gameweek given, the next one is used.

## Model

predicted = form x minutes share x fixture factor x chance of playing

Form and minutes come from the previous five gameweeks. The fixture factor uses the
official difficulty rating, with a hand-picked weight of 0.15 per step.

## Limitations

- A ranking aid, not an accurate points forecast.
- Builds a fresh squad: your current team and transfer limits are ignored.
- Data comes from the public but undocumented FPL API.
