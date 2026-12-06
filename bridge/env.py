"""One observation/action loop for Steam and injected test devices."""
import time
import uuid
from copy import deepcopy

import cv2
from perception.screen import (LayoutConfig, InventoryReader, fingerprint,
                               candidate_points, change_ratio)
from .schema import CONFIG, normalized, reserved, validate


class TrickyDoorsEnv:
    def __init__(self, game, guard, episode=None, split="probe", delay=.7, popups=()):
        self.game, self.guard = game, guard
        self.episode, self.split = episode, split
        self.delay, self.popups = delay, popups
        self.layout = LayoutConfig(inventory_bar=tuple(CONFIG["inventory_bar"]),
                                   inventory_slots=CONFIG["inventory_slots"])
        self.active = False

    def read(self):
        self.guard()
        b = self.game.screenshot()
        self.guard()
        if b.shape != (900, 1600, 3) or b.std() < 1:
            raise RuntimeError("Invalid or blank frame")
        for name, template in self.popups:
            if cv2.matchTemplate(b, template, cv2.TM_CCOEFF_NORMED).max() >= .9:
                raise RuntimeError(f"Popup detected: {name}")
        return b

    def stable(self):
        b = self.read()
        if self.delay == 0:
            return b
        deadline = time.monotonic() + 5
        count = 0
        while time.monotonic() < deadline:
            time.sleep(.15)
            new = self.read()
            count = count + 1 if change_ratio(b, new) <= .02 else 0
            if count >= 2:
                return new
            b = new
        raise RuntimeError("Scene did not settle")

    def observe(self, previous=None):
        b = self.frame
        points = [[int(x), int(y)] for x,y in candidate_points(b, self.layout)
                  if not reserved(x,y)]
        self.obs = dict(version=1, id=f"{self.session}/{self.index}",
                        episode=self.episode, split=self.split, timestamp=time.time(),
                        size=[1600,900], previous=previous,
                        scene=[hex(int(h)) for h in fingerprint(b,self.layout)],
                        candidates=points, candidates_uv=[normalized(p) for p in points],
                        inventory=[dict(slot=int(s), xy=list(map(int,p)), uv=normalized(p),
                                        item=self.inventory.item_id(h))
                                   for s,p,h in self.inventory.read(b)])
        self.active = True
        return deepcopy(self.obs), b.copy()

    def reset(self):
        """Observe the current scene. Never restart the player's episode."""
        self.active = False
        self.session, self.index = uuid.uuid4().hex, 0
        self.inventory = InventoryReader(self.layout)
        self.frame = self.stable()
        return self.observe()

    def step(self, action, policy="external"):
        if not self.active:
            raise RuntimeError("Call reset() first")
        op, args = validate(action, self.obs["id"])
        self.active = False
        if op == "stop":
            return None
        if op in ("tap", "drag"):
            if change_ratio(self.frame, self.read()) > .20:
                raise RuntimeError("Scene changed during inference")
            self.guard()
            getattr(self.game, op)(*args)
        time.sleep(self.delay)
        after = self.stable()
        previous = dict(policy=policy, action=deepcopy(action),
                        change=float(change_ratio(self.frame, after)))
        self.frame = after
        self.index += 1
        return self.observe(previous)
