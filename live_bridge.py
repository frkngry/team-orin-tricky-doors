"""Synchronous Steam observation / decision / transition loop."""
import argparse
import importlib
import json
import time
import uuid
from copy import deepcopy
from pathlib import Path

from perception.screen import (LayoutConfig, InventoryReader, fingerprint,
                               candidate_points, change_ratio)


def reserved(x, y):
    return (x >= 1450 and y < 120) or (1250 <= x <= 1430 and y >= 775)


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


def probe(obs, bgr):
    return {"id": obs["id"], "op": "wait"}


def run(game, guard, policies, steps, episode, split, log, delay=.7):
    layout = LayoutConfig(inventory_bar=(465,800,670,80), inventory_slots=7)
    inventory = InventoryReader(layout)
    session = uuid.uuid4().hex

    def emit(**event):
        print(json.dumps(event, allow_nan=False), file=log, flush=True)

    def read():
        guard()
        frame = game.screenshot()
        guard()
        if frame.shape != (900, 1600, 3) or frame.std() < 1:
            raise RuntimeError("Invalid or blank game frame")
        return frame

    frame = read()
    previous = None
    for i in range(steps + 1):
        obs = dict(version=1, id=f"{session}/{i}", episode=episode, split=split,
                   timestamp=time.time(), size=[1600, 900], previous=previous,
                   scene=[hex(int(h)) for h in fingerprint(frame, layout)],
                   candidates=[[int(x), int(y)] for x, y in candidate_points(frame, layout)
                               if not reserved(x, y)],
                   inventory=[dict(slot=int(s), xy=list(map(int, p)), item=inventory.item_id(h))
                              for s, p, h in inventory.read(frame)])
        emit(observation=obs)
        print(i, len(obs["candidates"]), "candidates", previous)
        if i == steps:
            break
        for name, policy in policies:
            action = deepcopy(policy(deepcopy(obs), frame.copy()))
            if action is not None:
                break
        else:
            name, action = "abstain", {"id": obs["id"], "op": "stop"}
        op, args = validate(action, obs["id"])
        emit(decision=action, policy=name)
        if op == "stop":
            break
        if op in ("tap", "drag"):
            if change_ratio(frame, read()) > .20:
                raise RuntimeError("Scene changed during inference")
            guard()
            getattr(game, op)(*args)
        time.sleep(delay)
        after = read()
        previous = dict(policy=name, action=action, change=float(change_ratio(frame, after)))
        frame = after


def main():
    from interface.windows_game import WindowsGame, user32
    import subprocess
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", action="append", default=[])
    parser.add_argument("--steps", type=int, default=1)
    parser.add_argument("--episode", type=int, choices=range(1, 26))
    parser.add_argument("--split", choices=["probe", "train", "eval"], default="probe")
    parser.add_argument("--out", type=Path, default=Path("data/live"))
    a = parser.parse_args()
    if a.steps < 1 or (a.split != "probe" and a.episode is None):
        parser.error("Positive steps required. train/eval require --episode")
    policies = []
    for spec in a.policy:
        module, func = spec.split(":")
        policies.append((spec, getattr(importlib.import_module(module), func)))
    game = WindowsGame(launch=False)
    try:
        hwnd = int(subprocess.check_output(["powershell.exe", "-NoProfile", "-Command",
                                            "(Get-Process TrickyDoors).MainWindowHandle"]))
        if not hwnd:
            raise RuntimeError("Open Tricky Doors first")
        game.hwnd = hwnd
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)
        game.focus()
        time.sleep(.4)
        rect = game._client_rect()

        def guard():
            if (user32.GetForegroundWindow() != hwnd or user32.IsIconic(hwnd)
                    or min(rect[2:]) < 50 or game._client_rect() != rect):
                raise RuntimeError("Game lost focus or window geometry changed")

        a.out.mkdir(parents=True, exist_ok=True)
        if a.split != "probe":
            tag = a.out / f"episode-{a.episode}.split"
            try:
                with tag.open("x") as f:
                    f.write(a.split)
            except FileExistsError:
                if tag.read_text() != a.split:
                    raise ValueError("Episode already assigned to another split")
        path = a.out / (uuid.uuid4().hex + ".jsonl")
        print(path, rect)
        with path.open("x", encoding="utf-8") as log:
            run(game, guard, policies or [("probe", probe)], a.steps, a.episode, a.split, log)
    finally:
        game.sct.close()


if __name__ == "__main__":
    main()


