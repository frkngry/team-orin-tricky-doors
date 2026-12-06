from copy import deepcopy
from live_bridge import validate
import team_lights, team_policy

def decide(obs, bgr):
    for model in (team_lights, team_policy):
        a = model.decide(deepcopy(obs), bgr.copy())
        print(model.__name__, a)
        if a is not None:
            validate(a, obs["id"])
            break
    return {"id": obs["id"], "op": "wait"}
