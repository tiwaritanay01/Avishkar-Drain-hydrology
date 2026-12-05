import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Protocol

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.hardware_controller_adapter import HardwareControllerAdapter
from scripts.hardware_protocol import (
    ActuatorCommand,
    CommandAck,
    ProtocolError,
    TelemetryMsg,
    format_command_line,
    parse_json_line,
    validate_command_ack,
    validate_telemetry,
)


class SerialTransport(Protocol):
    def readline(self) -> bytes: ...
    def write(self, data: bytes) -> int: ...
    def close(self) -> None: ...


class HardwareGateway:
    """
    Bidirectional HIL gateway between ESP32 (RFC2217 serial or mocked transport)
    and the Sion-Chunabhatti flood-management controller & dashboard.
    """

    def __init__(
        self,
        transport: SerialTransport,
        adapter: Optional[HardwareControllerAdapter] = None,
        state_path: str = "outputs/hil_state.json",
        ack_timeout_sec: float = 2.0,
        telemetry_stale_sec: float = 5.0,
    ):
        self.transport = transport
        self.adapter = adapter or HardwareControllerAdapter("hardware_demo_controller")
        self.state_path = state_path
        self.ack_timeout_sec = ack_timeout_sec
        self.telemetry_stale_sec = telemetry_stale_sec

        self.connected = True
        self.last_seq = 0
        self.last_telemetry: Optional[TelemetryMsg] = None
        self.last_telemetry_wall_time: Optional[float] = None
        self.last_command: Optional[ActuatorCommand] = None
        self.last_ack: Optional[CommandAck] = None
        self.last_ack_wall_time: Optional[float] = None
        self.last_ack_epoch_time: Optional[float] = None
        self.ack_confirmed = False
        self.pending_cmd_sent_time: Optional[float] = None
        self.active_faults: List[str] = []
        self.timeline: List[Dict[str, Any]] = []
        self.message_log: List[Dict[str, Any]] = []

    def _log(self, direction: str, payload: str) -> None:
        self.message_log.append({
            "wall_utc": datetime.now(timezone.utc).isoformat(),
            "direction": direction,
            "payload": payload.strip(),
        })
        if len(self.message_log) > 200:
            self.message_log = self.message_log[-200:]

    def _record_event(self, stage: str, detail: str) -> None:
        self.timeline.append({
            "wall_utc": datetime.now(timezone.utc).isoformat(),
            "stage": stage,
            "detail": detail,
        })
        if len(self.timeline) > 50:
            self.timeline = self.timeline[-50:]

    def save_state(self) -> None:
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        state = {
            "source_label": "simulated_hardware_hil",
            "connected": self.connected,
            "device_id": self.last_telemetry.device_id if self.last_telemetry else "unknown",
            "controller_mode": self.adapter.mode,
            "latest_telemetry": vars(self.last_telemetry) if self.last_telemetry else None,
            "requested_command": vars(self.last_command) if self.last_command else None,
            "acknowledged_state": vars(self.last_ack) if self.last_ack else None,
            "ack_confirmed": self.ack_confirmed,
            "last_ack_utc": (
                datetime.fromtimestamp(self.last_ack_epoch_time, timezone.utc).isoformat()
                if self.last_ack_epoch_time else None
            ),
            "active_faults": list(self.active_faults),
            "timeline": self.timeline[-12:],
        }
        with open(self.state_path, "w") as f:
            json.dump(state, f, indent=2)

    def check_health(self, now: Optional[float] = None) -> None:
        t_now = now if now is not None else time.monotonic()
        if self.last_telemetry_wall_time is not None and (t_now - self.last_telemetry_wall_time) > self.telemetry_stale_sec:
            if "stale_telemetry" not in self.active_faults:
                self.active_faults.append("stale_telemetry")
        if self.last_command and not self.ack_confirmed and self.pending_cmd_sent_time is not None:
            if (t_now - self.pending_cmd_sent_time) > self.ack_timeout_sec:
                if "ack_timeout" not in self.active_faults:
                    self.active_faults.append("ack_timeout")

    def process_incoming_line(self, raw_line: str, now: Optional[float] = None) -> Optional[str]:
        t_now = now if now is not None else time.monotonic()
        self._log("rx", raw_line)
        try:
            obj = parse_json_line(raw_line)
            mtype = obj.get("type")
            if mtype == "telemetry":
                tel = validate_telemetry(obj, last_seq=self.last_seq)
                self.last_seq = tel.sequence
                self.last_telemetry = tel
                self.last_telemetry_wall_time = t_now
                self.active_faults = [f for f in self.active_faults if f not in ("stale_telemetry", "malformed_telemetry")]
                if tel.sensor_status != "healthy" or tel.water_level_cm < 0:
                    f_tag = f"sensor_{tel.sensor_status}"
                    if f_tag not in self.active_faults:
                        self.active_faults.append(f_tag)
                self._record_event("Telemetry received", f"seq={tel.sequence}, wl={tel.water_level_cm}cm, rf={tel.rainfall_mm_h}mm/h, status={tel.sensor_status}")
                return "telemetry"
            elif mtype == "command_ack":
                ack = validate_command_ack(obj)
                if self.last_command and ack.command_id == self.last_command.command_id:
                    self.last_ack = ack
                    self.last_ack_wall_time = t_now
                    self.last_ack_epoch_time = time.time()
                    self.ack_confirmed = ack.applied
                    self.active_faults = [f for f in self.active_faults if f != "ack_timeout"]
                    if not ack.applied:
                        self.active_faults.append(f"actuator_rejected:{ack.error or 'unknown'}")
                    self._record_event("Acknowledgement received", f"id={ack.command_id}, applied={ack.applied}, gate={ack.actual_gate_position}deg, pump={ack.pump_status}")
                return "command_ack"
            else:
                raise ProtocolError(f"Unknown message type: {mtype}")
        except ProtocolError as exc:
            if "malformed_telemetry" not in self.active_faults:
                self.active_faults.append("malformed_telemetry")
            self._record_event("Protocol error", str(exc))
            return None

    def send_command(self, cmd: ActuatorCommand, now: Optional[float] = None) -> None:
        t_now = now if now is not None else time.monotonic()
        line = format_command_line(cmd)
        self.last_command = cmd
        self.ack_confirmed = False
        self.pending_cmd_sent_time = t_now
        self._log("tx", line)
        self.transport.write(line.encode("utf-8"))
        self._record_event("Command sent", f"{cmd.command_id} [{cmd.source}]: gate={cmd.gate_position}deg, pump={cmd.pump_status}")

    def step_cycle(self, max_reads: int = 4) -> None:
        """Read available lines, run controller adapter on latest telemetry, send command, read ack."""
        try:
            for _ in range(max_reads):
                raw = self.transport.readline()
                if not raw:
                    break
                self.process_incoming_line(raw.decode("utf-8", errors="replace"))
        except Exception as exc:
            self.connected = False
            if "connection_lost" not in self.active_faults:
                self.active_faults.append("connection_lost")
            self._record_event("Transport error", str(exc))
            self.save_state()
            return

        self.check_health()
        if self.last_telemetry is not None:
            stale = "stale_telemetry" if "stale_telemetry" in self.active_faults else None
            cmd = self.adapter.decide_from_telemetry(self.last_telemetry, stale_or_fault=stale)
            self._record_event("Controller decision", f"{cmd.source}: {cmd.reason}")
            self.send_command(cmd)
            # Read acknowledgement
            for _ in range(max_reads):
                raw = self.transport.readline()
                if not raw:
                    break
                kind = self.process_incoming_line(raw.decode("utf-8", errors="replace"))
                if kind == "command_ack":
                    break
            self.check_health()
        self.save_state()


def main():
    parser = argparse.ArgumentParser(description="Wokwi RFC2217 HIL Gateway")
    parser.add_argument("--url", default="rfc2217://localhost:4000", help="PySerial URL (e.g. rfc2217://localhost:4000)")
    parser.add_argument("--cycles", type=int, default=20, help="Number of polling cycles (0 = run forever)")
    args = parser.parse_args()

    import serial
    ser = serial.serial_for_url(args.url, baudrate=115200, timeout=1.0)
    gw = HardwareGateway(transport=ser)
    print(f"Connected to {args.url}. Writing state to {gw.state_path}")
    i = 0
    try:
        while args.cycles == 0 or i < args.cycles:
            gw.step_cycle()
            time.sleep(0.5)
            i += 1
    finally:
        ser.close()


if __name__ == "__main__":
    main()
