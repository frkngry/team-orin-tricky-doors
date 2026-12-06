import json
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name("layout.json").read_text("utf-8"))


def normalized(xy):
    return [float(xy[0])/1599, float(xy[1])/899]


def pixels(u, v):
    if not (0 <= u <= 1 and 0 <= v <= 1):
        raise ValueError("Expected normalized coordinates")
    return [int(round(u * 1599)), int(round(v * 899))]


def reserved(x, y):
    return any(a <= x <= b and c <= y <= d
               for a,c,b,d in CONFIG["reserved"])


def validate(action, obs_id):
    if not isinstance(action, dict) or action.get("id") != obs_id:
        raise ValueError("Missing or stale observation id")
    op = action.get("op")
    fields = {"tap": ["xy"], "drag": ["xy", "to"], "wait": [], "stop": []}
    if op not in fields or set(action) != {"op", "id", *fields[op]}:
        raise ValueError("Invalid action schema")
    args = []
    for field in fields[op]:
        p = action[field]
        if not isinstance(p, (list, tuple)) or len(p) != 2 or any(
                type(v) is not int or not 0 <= v < limit
                for v, limit in zip(p, (1600, 900))):
            raise ValueError("Expected integer logical pixels")
        if reserved(*p):
            raise ValueError("Reserved hint area")
        args.extend(p)
    return op, args
