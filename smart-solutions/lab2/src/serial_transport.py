"""Reconnectable newline-delimited JSON transport for one Atom USB owner."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Iterable
from typing import BinaryIO, TYPE_CHECKING

if TYPE_CHECKING:
    from .station_adapter import StationAdapter


def process_lines(
    lines: Iterable[str | bytes],
    adapter: "StationAdapter",
    *,
    emit: Callable[[str], None],
    log: Callable[[str], None] = print,
    on_actuator: Callable[[dict], None] | None = None,
) -> None:
    """Process independent lines; one malformed line cannot stop the stream."""
    for raw in lines:
        text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
        text = text.strip()
        if not text:
            continue
        if text.startswith("# "):
            log("[atom-log] " + text[2:])
            continue
        try:
            event = json.loads(text)
        except ValueError:
            event = None
        if isinstance(event, dict) and ("ev" in event or {"adc", "seq", "valve"} <= event.keys()):
            if (on_actuator is not None and event.get("ev") in ("alarm", "actuator_state")
                    and type(event.get("alarm")) is bool and type(event.get("ready")) is bool):
                on_actuator(event)
                if (event["ev"] == "alarm" and event["alarm"]
                        and type(event.get("boot")) is int and 0 <= event["boot"] <= 0xffffffff
                        and type(event.get("alarm_id")) is int and 0 < event["alarm_id"] <= 0xffffffff):
                    emit(json.dumps({"cmd": "alarm_ack", "boot": event["boot"],
                                     "alarm_id": event["alarm_id"]}, separators=(",", ":")))
            continue
        # Receipt first, so the Atom stops resending while a job executes.
        ack = adapter.ack_line(text)
        if ack is not None:
            emit(ack)
        try:
            result = adapter.handle_line(text)
        except Exception as exc:
            log("[station] line processing failed: " + type(exc).__name__)
            continue
        # Keep transport writes outside the parsing guard: a lost serial port
        # must escape to run_serial_forever so it can close and reconnect.
        emit(result)


def _open_serial(port: str, baud: int) -> BinaryIO:
    import serial

    stream = serial.serial_for_url(port, baud, timeout=0.2, write_timeout=1,
                                   do_not_open=True, exclusive=True)
    stream.dtr = False
    stream.rts = False
    stream.open()
    if os.name == "posix" and "://" not in port:
        # Ask the device driver to deny further opens in addition to
        # pyserial's advisory lock shared with the DA3 measurement scripts.
        import fcntl
        import termios

        try:
            fcntl.ioctl(stream.fileno(), termios.TIOCEXCL)
        except OSError as error:
            stream.close()
            raise serial.SerialException(f"cannot hold exclusive USB access: {error}") from error
    return stream


def run_serial_forever(
    port: str,
    baud: int,
    adapter: "StationAdapter",
    *,
    log: Callable[[str], None] = print,
    reconnect_delay: float = 1.0,
    on_actuator: Callable[[dict], None] | None = None,
    stop=None,
) -> None:
    """Own one serial port, reconnect after loss, and emit result JSON lines."""
    import serial

    def reconnect():
        if stop is None:
            time.sleep(reconnect_delay)
        else:
            stop.wait(reconnect_delay)

    while stop is None or not stop.is_set():
        try:
            stream = _open_serial(port, baud)
        except serial.SerialException as exc:
            log(f"[usb] {port} unavailable ({exc}); retrying")
            reconnect()
            continue
        log(f"[usb] {port} open at {baud} baud")

        def lines():
            while stop is None or not stop.is_set():
                yield stream.readline()

        def emit(result: str) -> None:
            stream.write((result + "\n").encode("utf-8"))
            stream.flush()

        try:
            process_lines(lines(), adapter, emit=emit, log=log, on_actuator=on_actuator)
        except serial.SerialException as exc:
            log(f"[usb] port lost ({exc}); reconnecting")
        finally:
            stream.close()
        reconnect()
