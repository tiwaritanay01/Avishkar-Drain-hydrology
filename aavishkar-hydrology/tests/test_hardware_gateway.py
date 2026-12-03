import os
import tempfile
import unittest
from scripts.hardware_gateway import HardwareGateway
from scripts.hardware_protocol import ActuatorCommand


class DummyTransport:
    def __init__(self, lines, ack_on_write=None):
        self.lines = list(lines)
        self.ack_on_write = ack_on_write
        self.written = []

    def readline(self):
        if self.lines:
            return self.lines.pop(0).encode("utf-8")
        return b""

    def write(self, data):
        self.written.append(data.decode("utf-8"))
        if self.ack_on_write:
            self.lines.append(self.ack_on_write)
        return len(data)

    def close(self):
        pass


class TestHardwareGateway(unittest.TestCase):
    def test_telemetry_command_ack_and_stale_detection(self):
        tel = '{"type":"telemetry","device_id":"sion-node-01","sequence":1,"timestamp_ms":1000,"water_level_cm":160.0,"rainfall_mm_h":90.0,"sensor_status":"healthy","gate_position":0,"pump_status":"off"}\n'
        ack = '{"type":"command_ack","command_id":"cmd-0001","applied":true,"actual_gate_position":85,"pump_status":"on"}\n'
        with tempfile.TemporaryDirectory() as td:
            gw = HardwareGateway(DummyTransport([tel], ack_on_write=ack), state_path=os.path.join(td, "hil.json"), ack_timeout_sec=1.0, telemetry_stale_sec=2.0)
            gw.step_cycle()
            self.assertTrue(gw.ack_confirmed)
            self.assertEqual(gw.last_ack.actual_gate_position, 85)
            # Simulate stale telemetry timeout
            gw.check_health(now=gw.last_telemetry_wall_time + 5.0)
            self.assertIn("stale_telemetry", gw.active_faults)

    def test_missing_ack_timeout_detected(self):
        with tempfile.TemporaryDirectory() as td:
            gw = HardwareGateway(DummyTransport([]), state_path=os.path.join(td, "hil.json"), ack_timeout_sec=0.5)
            gw.send_command(ActuatorCommand("cmd-0001", 45, "off", "warning", "test", "hardware_demo_controller"), now=10.0)
            gw.check_health(now=11.0)
            self.assertFalse(gw.ack_confirmed)
            self.assertIn("ack_timeout", gw.active_faults)


if __name__ == "__main__":
    unittest.main()
