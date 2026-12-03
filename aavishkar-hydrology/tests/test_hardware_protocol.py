import unittest
from scripts.hardware_protocol import (
    MAX_MSG_BYTES,
    ActuatorCommand,
    ProtocolError,
    format_command_line,
    parse_json_line,
    validate_command_ack,
    validate_telemetry,
)


class TestHardwareProtocol(unittest.TestCase):
    def test_valid_telemetry_and_sequence(self):
        raw = '{"type":"telemetry","device_id":"sion-node-01","sequence":1,"timestamp_ms":1000,"water_level_cm":82.5,"rainfall_mm_h":65.0,"sensor_status":"healthy","gate_position":0,"pump_status":"off"}'
        tel = validate_telemetry(parse_json_line(raw), last_seq=0)
        self.assertEqual(tel.sequence, 1)
        self.assertAlmostEqual(tel.water_level_cm, 82.5)

    def test_rejects_malformed_oversized_duplicate_and_out_of_range(self):
        with self.assertRaises(ProtocolError):
            parse_json_line("{bad_json")
        with self.assertRaises(ProtocolError):
            parse_json_line("x" * (MAX_MSG_BYTES + 10))
        dup = {"type": "telemetry", "device_id": "sion-node-01", "sequence": 2, "timestamp_ms": 2000,
               "water_level_cm": 50.0, "rainfall_mm_h": 10.0, "sensor_status": "healthy", "gate_position": 0, "pump_status": "off"}
        with self.assertRaises(ProtocolError):
            validate_telemetry(dup, last_seq=2)
        bad_wl = dict(dup, sequence=3, water_level_cm=999.0)
        with self.assertRaises(ProtocolError):
            validate_telemetry(bad_wl, last_seq=2)

    def test_command_format_and_ack_validation(self):
        cmd = ActuatorCommand("cmd-0001", 65, "on", "high" if False else "warning", "Rising water", "hardware_demo_controller")
        line = format_command_line(cmd)
        self.assertTrue(line.endswith("\n"))
        ack = validate_command_ack({"type": "command_ack", "command_id": "cmd-0001", "applied": True, "actual_gate_position": 65, "pump_status": "on"})
        self.assertTrue(ack.applied)


if __name__ == "__main__":
    unittest.main()
