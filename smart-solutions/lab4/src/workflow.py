"""Deterministic, hardware-free workflow validation and execution."""

from dataclasses import dataclass, field
import json
import math
from pathlib import Path

from .record import finite, identifier, positive_int, strict_json

PROFILE = {
    "frame_id": "sim-frame", "layout_ref": "sim-five-glasses",
    "cad_config_id": "sim-only", "calibration_id": "sim-cal-1",
}
HOME = (60.0, 0.0, 50.0, 0.0)
FIELDS = {"name", "version", "speed_pct", "poses", "steps", *PROFILE}
TIMED = {"dispense": ("ms", 500), "cure": ("s", 3), "wait": ("ms", 1000)}
ACTIONS = {"move", "suction_on", "suction_off", "blow", *TIMED}
DEMO = Path(__file__).resolve().parents[1] / "workflows" / "sim-transfer-v1.json"


def pose(value):
    if type(value) is not list or len(value) != 4:
        raise ValueError("Poos vajab nelja arvu.")
    result = tuple(map(finite, value))
    x, y, z, r = result
    # A virtual two-link arm with an excluded base and a bounded work volume.
    radius = math.hypot(x, y)
    joint_cosine = (radius**2 - 2 * 80**2) / (2 * 80**2)
    if not (40 <= x <= 120 and abs(y) <= 40 and 20 <= z <= 70 and abs(r) <= 90
            and -0.9 <= joint_cosine <= 0.9):
        raise ValueError("Poos on väljaspool virtuaalse jaama piire.")
    return result


def route(start, stop):
    # The rectangular test workspace lies wholly inside the admitted radial
    # range of the simulated arm. The lower band forbids lateral transfer.
    if (start[:2] != stop[:2] or start[3] != stop[3]) and min(start[2], stop[2]) < 45:
        raise ValueError("Enne külgliikumist tõsta virtuaalne tööriist.")


def validate_workflow(value, start=HOME):
    if type(value) is not dict or set(value) != FIELDS or any(
            value[key] != expected for key, expected in PROFILE.items()):
        raise ValueError("Töövoog ei vasta virtuaalse jaama profiilile.")
    identifier(value["name"])
    identifier(value["version"])
    identifier(f'{value["name"]}-v{value["version"]}.json')
    if positive_int(value["speed_pct"]) > 20:
        raise ValueError("Simulatsiooni kiiruspiir on 20%.")
    poses, steps = value["poses"], value["steps"]
    if type(poses) is not dict or not 0 < len(poses) <= 32 or type(steps) is not list or not 0 < len(steps) <= 64:
        raise ValueError("Vigane pooside või sammude arv.")
    positions = {identifier(name): pose(coords) for name, coords in poses.items()}
    total = 0
    for step in steps:
        if type(step) is not dict or type(step.get("action")) is not str or step["action"] not in ACTIONS:
            raise ValueError("Tundmatu tegevus.")
        action = step["action"]
        arg = "pose" if action == "move" else TIMED.get(action, (None, None))[0]
        if set(step) != ({"action", arg} if arg else {"action"}):
            raise ValueError("Tegevuse argumendid ei klapi.")
        if action == "move":
            target = positions.get(identifier(step["pose"]))
            if target is None:
                raise ValueError("Poos puudub.")
            route(start, target)
            start = target
        elif action in TIMED:
            duration = positive_int(step[arg])
            if duration > TIMED[action][1]:
                raise ValueError("Tegevuse aeg ületab simulatsiooni piiri.")
            total += duration / (1000 if arg == "ms" else 1)
    if total > 15:
        raise ValueError("Töövoo virtuaalne kestus ületab 15 s.")
    return positions


@dataclass
class Scene:
    position: tuple = HOME
    holders: list = field(default_factory=lambda: [list(range(1, 6)), []])
    source: int = 0
    held: int | None = None
    suction: bool = False
    trace: list = field(default_factory=list)

    def apply(self, step, positions):
        action = step["action"]
        if action == "move":
            target = positions[step["pose"]]
            route(self.position, target)
            self.position = target
        elif action == "suction_on":
            side = 0 if self.position[0] == 60 else 1 if self.position[0] == 100 else None
            if (side != self.source or self.position[1:3] != (0, 25)
                    or self.held is not None or not self.holders[side]):
                raise ValueError("Virtuaalset klaasi ei saa sellest poosist võtta.")
            self.held = self.holders[side].pop(0)
            self.suction = True
        elif action in {"suction_off", "blow"}:
            if self.held is not None:
                destination = 1 - self.source
                if self.position[:3] != (60 + destination * 40, 0, 25):
                    raise ValueError("Virtuaalse klaasi vabastamiseks kasuta väljundpoosi.")
                self.holders[destination].append(self.held)
                self.held = None
                if not self.holders[self.source]:
                    self.source = destination
            self.suction = False
        elif action in {"dispense", "cure"} and self.position[:3] != (80, 0, 50):
            raise ValueError("Vali virtuaalne katselaud.")
        self.trace.append(action)

    def snapshot(self):
        return dict(position=list(self.position), holders=[list(items) for items in self.holders],
                    source=self.source, held=self.held, suction=self.suction, trace=list(self.trace))

    def preflight(self, workflow):
        from copy import deepcopy

        positions = validate_workflow(workflow, self.position)
        preview = deepcopy(self)
        for step in workflow["steps"]:
            preview.apply(step, positions)
        return positions


def demo():
    return strict_json(DEMO.read_bytes())


def direction(workflow, source):
    """Mirror the teaching fixture for the second half of a simulation run."""
    value = json.loads(json.dumps(workflow))
    if source == 1:
        for coords in value["poses"].values():
            coords[0] = 160 - coords[0]
    return value
