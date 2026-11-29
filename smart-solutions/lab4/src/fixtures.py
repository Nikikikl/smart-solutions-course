"""Synthetic fixtures. Their records and measurements are only for Lab 4 tests."""

from time import monotonic

from .record import utc_text
from .workflow import PROFILE

from src.cameras import MockCamera


class SyntheticCycles:
    def __init__(self, outbox):
        self.outbox = outbox
        self.camera = MockCamera("tool")

    def prepare(self, workflow):
        pulse = next(step["ms"] for step in workflow["steps"] if step["action"] == "dispense")
        timestamp = utc_text()
        started = monotonic()
        cycle = self.outbox.reserve(timestamp, 8192)

        def finished(_scene, _workflow):
            self.finish(cycle, timestamp, pulse, workflow["version"], monotonic() - started)

        return finished

    def finish(self, cycle, timestamp, pulse, version, duration):
        team, station = self.outbox.team, self.outbox.station
        curve = f"curves/{team}/{station}/{cycle}.csv"
        image = f"images/{team}/{station}/{cycle}.jpg"
        files = {
            curve: b"t_ms,adc,p_kpa\n0,1024,-30\n5,1024,-30\n",
            image: self.camera.capture_frame(self.camera)[0],
        }
        blocked = cycle % 10 == 0
        self.outbox.accept_atom(dict(event_id=f"fixture-boot-{cycle}", team=team,
                                     station_id=station, cycle=cycle, boot_id="fixture-boot",
                                     operation_id=str(cycle), result="completed", source_kind="synthetic"))
        self.outbox.finish(dict(
            cycle=cycle, team=team, t=timestamp, tip=0.6, pressure_kpa=-30, pulse_ms=pulse,
            drop_area_mm2=0 if blocked else 2, drop_target_mm2=2,
            label="blocked" if blocked else "normal", label_source="human", syringe_g=None,
            curve=curve, image=image, schema_version="proposed-v1", station_id=station,
            run_id="synthetic", run_cycle=cycle, series="verification", mode="recipe",
            pressure_setpoint_kpa=-30, measurement_status="no_drop" if blocked else "measured",
            label_ref="synthetic-fixture-control", cad_config_id=PROFILE["cad_config_id"],
            workflow_version=version, cycle_status="completed",
            duration_s=duration, note="SYNTHETIC Lab 4 fixture.",
        ), files)
