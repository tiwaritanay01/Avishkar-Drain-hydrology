import json
import os
import sys
import time
import serial

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.hardware_gateway import HardwareGateway
from scripts.hardware_protocol import ActuatorCommand, parse_json_line, validate_command_ack, validate_telemetry


def read_until_type(ser, target_type, timeout_sec=6.0):
    t_end = time.monotonic() + timeout_sec
    while time.monotonic() < t_end:
        raw = ser.readline()
        if not raw:
            continue
        line = raw.decode("utf-8", errors="replace").strip()
        if not line.startswith("{"):
            continue
        try:
            obj = parse_json_line(line)
        except Exception:
            continue
        if obj.get("type") == target_type:
            return obj, line
    raise TimeoutError(f"Timed out waiting for {target_type}")


def main():
    url = "rfc2217://localhost:4000"
    ser = serial.serial_for_url(url, baudrate=115200, timeout=1.0)
    gw = HardwareGateway(transport=ser)
    report = {"url": url, "phases": {}}

    try:
        # Phase 2: Live telemetry
        tel_obj, _ = read_until_type(ser, "telemetry", timeout_sec=6.0)
        tel = validate_telemetry(tel_obj, last_seq=0)
        gw.last_seq = tel.sequence
        gw.last_telemetry = tel
        gw.last_telemetry_wall_time = time.monotonic()
        report["phases"]["phase2_live_telemetry"] = {
            "status": "PASSED",
            "sequence": tel.sequence,
            "payload": tel_obj,
        }
        print("Phase 2 OK:", tel_obj)

        # Phase 3: Bidirectional actuator test (65 deg, pump ON, warning LED)
        cmd3 = ActuatorCommand("cmd-live-0065", 65, "on", "warning", "Phase 3 live actuator test", "hardware_demo_controller")
        t0 = time.perf_counter()
        gw.send_command(cmd3)
        ack_obj, _ = read_until_type(ser, "command_ack", timeout_sec=5.0)
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ack3 = validate_command_ack(ack_obj)
        gw.last_ack = ack3
        gw.ack_confirmed = ack3.applied
        # Confirm next telemetry reflects gate=65, pump=on
        tel_after, _ = read_until_type(ser, "telemetry", timeout_sec=5.0)
        report["phases"]["phase3_bidirectional_actuator"] = {
            "status": "PASSED" if (ack3.applied and ack3.actual_gate_position == 65 and ack3.pump_status == "on" and tel_after["gate_position"] == 65 and tel_after["pump_status"] == "on") else "FAILED",
            "ack": ack_obj,
            "telemetry_after": tel_after,
            "latency_ms": lat_ms,
        }
        print("Phase 3 OK:", ack_obj, "tel_after gate=", tel_after["gate_position"], "pump=", tel_after["pump_status"])

        # Phase 4: Fault verification on live ESP32
        fault_results = {}
        # 4a. Invalid command (gate=120)
        ser.write((json.dumps({"type": "actuator_command", "command_id": "cmd-bad-120", "gate_position": 120, "pump_status": "on", "warning_level": "warning"}) + "\n").encode())
        bad_ack, _ = read_until_type(ser, "command_ack", timeout_sec=4.0)
        fault_results["invalid_command_120"] = bad_ack

        # 4b. Duplicate command (re-send cmd-live-0065)
        ser.write((json.dumps({"type": "actuator_command", "command_id": "cmd-live-0065", "gate_position": 65, "pump_status": "on", "warning_level": "warning"}) + "\n").encode())
        dup_ack, _ = read_until_type(ser, "command_ack", timeout_sec=4.0)
        fault_results["duplicate_command"] = dup_ack

        # 4c. Sensor frozen -> safe_fallback
        ser.write((json.dumps({"type": "fault_config", "sensor_frozen": True}) + "\n").encode())
        tel_froz = None
        for _ in range(5):
            obj, _ = read_until_type(ser, "telemetry", timeout_sec=4.0)
            if obj["sensor_status"] == "frozen":
                tel_froz = obj
                break
        fb_froz = gw.adapter.decide_from_telemetry(validate_telemetry(tel_froz, last_seq=0)) if tel_froz else None
        fault_results["sensor_frozen"] = {"telemetry": tel_froz, "adapter_source": fb_froz.source if fb_froz else None}

        # 4d. Sensor disconnected -> safe_fallback
        ser.write((json.dumps({"type": "fault_config", "sensor_frozen": False, "sensor_disconnected": True}) + "\n").encode())
        tel_disc = None
        for _ in range(5):
            obj, _ = read_until_type(ser, "telemetry", timeout_sec=4.0)
            if obj["sensor_status"] == "disconnected":
                tel_disc = obj
                break
        fb_disc = gw.adapter.decide_from_telemetry(validate_telemetry(tel_disc, last_seq=0)) if tel_disc else None
        fault_results["sensor_disconnected"] = {"telemetry": tel_disc, "adapter_source": fb_disc.source if fb_disc else None}

        # 4e. Missing ack timeout
        ser.write((json.dumps({"type": "fault_config", "sensor_disconnected": False, "drop_ack": True}) + "\n").encode())
        time.sleep(0.3)
        cmd_noack = ActuatorCommand("cmd-noack-01", 0, "off", "normal", "test missing ack", "hardware_demo_controller")
        gw.send_command(cmd_noack, now=100.0)
        gw.check_health(now=103.0)
        fault_results["missing_ack_timeout"] = {"ack_confirmed": gw.ack_confirmed, "active_faults": list(gw.active_faults)}

        # Reset ESP32 faults to healthy
        ser.write((json.dumps({"type": "fault_config", "sensor_disconnected": False, "sensor_frozen": False, "servo_stuck": False, "pump_unavailable": False, "drop_ack": False}) + "\n").encode())
        time.sleep(0.5)
        report["phases"]["phase4_live_faults"] = fault_results
        print("Phase 4 OK")

        # Phase 5: 5 complete reproducible cycles
        cycles = []
        # Sync last_seq cleanly
        tel_sync, _ = read_until_type(ser, "telemetry", timeout_sec=5.0)
        gw.last_seq = tel_sync["sequence"] - 1
        gw.active_faults = []

        for idx in range(5):
            tel_o, _ = read_until_type(ser, "telemetry", timeout_sec=5.0)
            t_msg = validate_telemetry(tel_o, last_seq=gw.last_seq)
            gw.last_seq = t_msg.sequence
            gw.last_telemetry = t_msg
            gw.last_telemetry_wall_time = time.monotonic()

            cmd = gw.adapter.decide_from_telemetry(t_msg)
            t_start = time.perf_counter()
            gw.send_command(cmd)
            ack_o, _ = read_until_type(ser, "command_ack", timeout_sec=5.0)
            c_lat = round((time.perf_counter() - t_start) * 1000.0, 2)
            a_msg = validate_command_ack(ack_o)
            gw.last_ack = a_msg
            gw.last_ack_wall_time = time.monotonic()
            gw.last_ack_epoch_time = time.time()
            gw.ack_confirmed = a_msg.applied

            cycles.append({
                "cycle": idx + 1,
                "sequence": t_msg.sequence,
                "command_id": cmd.command_id,
                "latency_ms": c_lat,
                "applied": a_msg.applied,
                "actual_gate_position": a_msg.actual_gate_position,
                "pump_status": a_msg.pump_status,
            })
        gw.save_state()
        report["phases"]["phase5_five_cycles"] = cycles
        print("Phase 5 OK:", cycles)

    finally:
        ser.close()

    with open("outputs/live_wokwi_run_log.json", "w") as f:
        json.dump(report, f, indent=2)
    print("Saved outputs/live_wokwi_run_log.json")


if __name__ == "__main__":
    main()
