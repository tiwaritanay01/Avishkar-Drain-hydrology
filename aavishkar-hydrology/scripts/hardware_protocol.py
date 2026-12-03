import json
import math
from dataclasses import dataclass
from typing import Any, Dict, Optional

MAX_MSG_BYTES = 2048


class ProtocolError(ValueError):
    """Raised when a serial JSON-line message fails schema, bounds, or sequence checks."""


@dataclass(frozen=True)
class TelemetryMsg:
    device_id: str
    sequence: int
    timestamp_ms: int
    water_level_cm: float
    rainfall_mm_h: float
    sensor_status: str
    gate_position: int
    pump_status: str


@dataclass(frozen=True)
class ActuatorCommand:
    command_id: str
    gate_position: int
    pump_status: str
    warning_level: str
    reason: str
    source: str


@dataclass(frozen=True)
class CommandAck:
    command_id: str
    applied: bool
    actual_gate_position: int
    pump_status: str
    error: Optional[str] = None


def parse_json_line(raw_line: str) -> Dict[str, Any]:
    if not isinstance(raw_line, str):
        raise ProtocolError("Message must be string.")
    if len(raw_line.encode("utf-8", errors="ignore")) > MAX_MSG_BYTES:
        raise ProtocolError(f"Message exceeds {MAX_MSG_BYTES} byte limit.")
    stripped = raw_line.strip()
    if not stripped:
        raise ProtocolError("Empty message line.")
    try:
        obj = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise ProtocolError(f"Malformed JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ProtocolError("JSON payload must be an object.")
    return obj


def validate_telemetry(obj: Dict[str, Any], last_seq: int = 0) -> TelemetryMsg:
    if obj.get("type") != "telemetry":
        raise ProtocolError(f"Expected type='telemetry', got {obj.get('type')}.")
    dev = obj.get("device_id")
    if not isinstance(dev, str) or not dev:
        raise ProtocolError("Invalid or missing device_id.")

    seq = obj.get("sequence")
    ts = obj.get("timestamp_ms")
    if not isinstance(seq, int) or seq <= 0:
        raise ProtocolError(f"Invalid sequence: {seq}")
    if seq <= last_seq:
        raise ProtocolError(f"Duplicate or out-of-order sequence {seq} <= {last_seq}.")
    if not isinstance(ts, int) or ts < 0:
        raise ProtocolError(f"Invalid timestamp_ms: {ts}")

    wl = obj.get("water_level_cm")
    rf = obj.get("rainfall_mm_h")
    if not isinstance(wl, (int, float)) or not math.isfinite(wl) or wl < -1.0 or wl > 300.0:
        raise ProtocolError(f"Out-of-range water_level_cm: {wl}")
    if not isinstance(rf, (int, float)) or not math.isfinite(rf) or rf < 0.0 or rf > 300.0:
        raise ProtocolError(f"Out-of-range rainfall_mm_h: {rf}")

    s_status = obj.get("sensor_status")
    if s_status not in ("healthy", "disconnected", "frozen", "drift", "noisy"):
        raise ProtocolError(f"Invalid sensor_status: {s_status}")

    gate = obj.get("gate_position")
    if not isinstance(gate, int) or gate < 0 or gate > 90:
        raise ProtocolError(f"Invalid gate_position: {gate}")

    pump = obj.get("pump_status")
    if pump not in ("on", "off"):
        raise ProtocolError(f"Invalid pump_status: {pump}")

    return TelemetryMsg(
        device_id=dev,
        sequence=seq,
        timestamp_ms=ts,
        water_level_cm=float(wl),
        rainfall_mm_h=float(rf),
        sensor_status=s_status,
        gate_position=gate,
        pump_status=pump,
    )


def validate_command_ack(obj: Dict[str, Any]) -> CommandAck:
    if obj.get("type") != "command_ack":
        raise ProtocolError(f"Expected type='command_ack', got {obj.get('type')}.")
    cmd_id = obj.get("command_id", "")
    if not isinstance(cmd_id, str) or not cmd_id:
        raise ProtocolError("Missing command_id in command_ack.")
    applied = obj.get("applied")
    if not isinstance(applied, bool):
        raise ProtocolError("applied must be boolean.")
    gate = obj.get("actual_gate_position")
    if not isinstance(gate, int) or gate < 0 or gate > 90:
        raise ProtocolError(f"Invalid actual_gate_position: {gate}")
    pump = obj.get("pump_status")
    if pump not in ("on", "off"):
        raise ProtocolError(f"Invalid pump_status in ack: {pump}")
    return CommandAck(
        command_id=cmd_id,
        applied=applied,
        actual_gate_position=gate,
        pump_status=pump,
        error=obj.get("error"),
    )


def format_command_line(cmd: ActuatorCommand) -> str:
    if not (0 <= cmd.gate_position <= 90):
        raise ProtocolError(f"gate_position {cmd.gate_position} outside [0, 90].")
    if cmd.pump_status not in ("on", "off"):
        raise ProtocolError(f"Invalid pump_status: {cmd.pump_status}")
    if cmd.warning_level not in ("normal", "warning", "critical"):
        raise ProtocolError(f"Invalid warning_level: {cmd.warning_level}")
    payload = {
        "type": "actuator_command",
        "command_id": cmd.command_id,
        "gate_position": cmd.gate_position,
        "pump_status": cmd.pump_status,
        "warning_level": cmd.warning_level,
        "reason": cmd.reason,
        "source": cmd.source,
    }
    return json.dumps(payload) + "\n"
