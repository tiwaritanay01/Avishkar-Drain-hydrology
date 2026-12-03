import os
import tempfile
import unittest
from scripts.hardware_gateway import HardwareGateway


class BrokenTransport:
    def readline(self):
        raise OSError("Serial port disconnected")

    def write(self, data):
        raise OSError("Serial port disconnected")

    def close(self):
        pass


class TestHardwareFaults(unittest.TestCase):
    def test_connection_loss_and_malformed_and_rejected_ack(self):
        with tempfile.TemporaryDirectory() as td:
            gw = HardwareGateway(BrokenTransport(), state_path=os.path.join(td, "hil.json"))
            gw.step_cycle()
            self.assertFalse(gw.connected)
            self.assertIn("connection_lost", gw.active_faults)

            # Malformed telemetry rejection
            res = gw.process_incoming_line("{not valid json")
            self.assertIsNone(res)
            self.assertIn("malformed_telemetry", gw.active_faults)

            # Actuator rejection reported
            gw.process_incoming_line('{"type":"telemetry","device_id":"sion-node-01","sequence":1,"timestamp_ms":1000,"water_level_cm":160.0,"rainfall_mm_h":90.0,"sensor_status":"healthy","gate_position":0,"pump_status":"off"}')
            from scripts.hardware_protocol import ActuatorCommand
            gw.last_command = ActuatorCommand("cmd-0001", 85, "on", "critical", "test", "hardware_demo_controller")
            gw.process_incoming_line('{"type":"command_ack","command_id":"cmd-0001","applied":false,"actual_gate_position":0,"pump_status":"off","error":"actuator_fault_active"}')
            self.assertFalse(gw.ack_confirmed)
            self.assertIn("actuator_rejected:actuator_fault_active", gw.active_faults)


if __name__ == "__main__":
    unittest.main()
