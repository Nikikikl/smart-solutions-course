"""The proposed Andmehõive record, shared by station and receiver."""

from datetime import datetime, timezone
import hashlib
import json
import math
import re

FIELDS = tuple("""
cycle team t tip pressure_kpa pulse_ms drop_area_mm2 drop_target_mm2 label label_source
syringe_g curve image schema_version station_id run_id run_cycle series mode
pressure_setpoint_kpa measurement_status label_ref cad_config_id workflow_version
cycle_status duration_s note
""".split())
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
SHA256 = re.compile(r"[0-9a-f]{64}")
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z")
MAX_FILE = 4 * 1024 * 1024
MAX_JSON = 64 * 1024
ENUMS = {
    "label": {"normal", "blocked", "empty"},
    "label_source": {"human", "image", "scale"},
    "series": {"pilot", "dataset", "comparison", "recovery", "verification"},
    "mode": {"recipe", "feedback", "model_feedback"},
    "measurement_status": {"measured", "no_drop", "not_measured"},
    "cycle_status": {"completed", "aborted"},
}


def strict_json(raw):
    def pairs(items):
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("Korduv JSON-võti.")
        return result

    def constant(_):
        raise ValueError("Arv peab olema lõplik.")

    def real(text):
        value = float(text)
        if not math.isfinite(value):
            return constant(text)
        return value

    if len(raw) > MAX_JSON:
        raise ValueError("JSON on liiga suur.")
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=real)
    except (RecursionError, UnicodeError) as error:
        raise ValueError("Vigane JSON.") from error


def identifier(value):
    if type(value) is not str or not IDENTIFIER.fullmatch(value):
        raise ValueError("Vigane tunnus.")
    return value


def positive_int(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError("Oodatud on positiivne täisarv.")
    return value


def finite(value):
    if type(value) not in (int, float) or abs(value) > 1e100 or not math.isfinite(value):
        raise ValueError("Oodatud on lõplik arv.")
    return float(value) if value else 0.0


def parse_utc(value):
    if type(value) is not str or not UTC.fullmatch(value):
        raise ValueError("Aeg peab olema ISO 8601 UTC (Z).")
    return datetime.fromisoformat(value)


def utc_text(value=None):
    return (value or datetime.now(timezone.utc)).isoformat(timespec="microseconds").replace("+00:00", "Z")


def key(record):
    return identifier(record["team"]), identifier(record["station_id"]), positive_int(record["cycle"])


def topic(team, station, suffix):
    return f"lab4/{identifier(team)}/{identifier(station)}/{suffix}"


def valid_file_path(path, team, station, cycle=None):
    if type(path) is not str:
        raise ValueError("Vigane failitee.")
    team, station = identifier(team), identifier(station)
    match = re.fullmatch(r"(curves|images)/([^/]+)/([^/]+)/([1-9][0-9]{0,18})\.(csv|jpg|json)", path)
    if (not match or match.group(2, 3) != (team, station)
            or (match[1] == "curves") != (match[5] == "csv")
            or (cycle is not None and int(match[4]) != cycle)):
        raise ValueError("Failitee ei kuulu tsüklile.")
    positive_int(int(match[4]))
    return path


def validate(record):
    if type(record) is not dict or set(record) != set(FIELDS):
        raise ValueError("Kirjel peab olema täpselt 27 kokkulepitud välja.")
    row = {field: record[field] for field in FIELDS}
    team, station, cycle = key(row)
    row["t"] = utc_text(parse_utc(row["t"]))
    for name in ("schema_version", "run_id", "cad_config_id", "workflow_version"):
        identifier(row[name])
    positive_int(row["run_cycle"])
    for name, values in ENUMS.items():
        value = row[name]
        if value is None and name in {"mode", "label", "label_source"}:
            continue
        if type(value) is not str or value not in values:
            raise ValueError(f"Vigane {name}.")
    for name in ("note", "label_ref"):
        value = row[name]
        if value is not None:
            if type(value) is not str or not value.strip() or len(value.encode("utf-8", "replace")) > 2048:
                raise ValueError(f"Vigane {name}.")
    if (row["label"] is None) != (row["label_source"] is None) or (row["label"] and not row["label_ref"]):
        raise ValueError("Märgend vajab allikat ja tõendit.")
    for name in ("tip", "pressure_kpa", "drop_area_mm2", "drop_target_mm2",
                 "syringe_g", "pressure_setpoint_kpa", "duration_s"):
        value = row[name]
        optional = name in {"syringe_g", "drop_area_mm2", "pressure_kpa"} or (
            name == "duration_s" and row["cycle_status"] == "aborted"
        )
        if value is None and optional:
            continue
        row[name] = finite(value)
        if name not in {"pressure_kpa", "pressure_setpoint_kpa"} and (
            row[name] < 0 or name in {"tip", "drop_target_mm2"} and row[name] == 0
        ):
            raise ValueError(f"Vigane {name}.")
    if row["pulse_ms"] is not None or row["cycle_status"] != "aborted":
        positive_int(row["pulse_ms"])
    area = row["drop_area_mm2"]
    status = row["measurement_status"]
    if ((status == "measured" and (area is None or area <= 0))
            or (status == "no_drop" and area != 0)
            or (status == "not_measured" and area is not None)):
        raise ValueError("Pindala ei vasta mõõteseisule.")
    if (status == "not_measured" or row["cycle_status"] == "aborted") and not row["note"]:
        raise ValueError("Märgi mõõtmata jätmise või katkestuse põhjus.")
    for name, directory in (("curve", "curves/"), ("image", "images/")):
        path = row[name]
        if path is None and (row["cycle_status"] == "aborted" or
                             name == "image" and status == "not_measured"):
            continue
        if not valid_file_path(path, team, station, cycle).startswith(directory):
            raise ValueError(f"Vigane {name}.")
        if name == "image" and not path.endswith(".jpg"):
            raise ValueError("Kodune katseprofiil kasutab ühe kaadri JPEG-faili.")
    return row


def canonical(record):
    return json.dumps(validate(record), ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest_for(files):
    return {path: {"size": len(data), "sha256": digest(data)} for path, data in files.items()}


def validate_manifest(record, manifest):
    required = {record[name] for name in ("curve", "image") if record[name] is not None}
    if type(manifest) is not dict or set(manifest) != required:
        raise ValueError("Failide loend ei vasta kirjele.")
    for meta in manifest.values():
        if (type(meta) is not dict or set(meta) != {"size", "sha256"}
                or type(meta["size"]) is not int or not 0 < meta["size"] <= MAX_FILE
                or type(meta["sha256"]) is not str or not SHA256.fullmatch(meta["sha256"])):
            raise ValueError("Faili pikkus või kontrollsumma on vigane.")
