import json
import os
import unittest
from collections import deque
from scripts.hardware_controller_adapter import HardwareControllerAdapter
from scripts.hardware_gateway import HardwareGateway


class MockESP32Transport:
    """
    Deterministic in-memory ESP32 simulator mirroring hardware/wokwi/sketch.ino behavior.
    Clearly labeled as a mocked transport (not live Wokwi RFC2217).
    """

    def __init__(self):
        self.rx_queue = deque()
        self.seq = 0
        self.actual_gate = 0
        self.pump_status = "off"
        self.last_cmd_id = ""
        self.servo_stuck = False
        self.drop_ack = False

    def push_telemetry(self, wl_cm, rf_mm_h, sensor_status="healthy"):
        self.seq += 1
        msg = {
            "type": "telemetry",
            "device_id": "sion-node-01",
            "sequence": self.seq,
            "timestamp_ms": self.seq * 1000,
            "water_level_cm": wl_cm,
            "rainfall_mm_h": rf_mm_h,
            "sensor_status": sensor_status,
            "gate_position": self.actual_gate,
            "pump_status": self.pump_status,
        }
        self.rx_queue.append((json.dumps(msg) + "\n").encode("utf-8"))

    def readline(self):
        return self.rx_queue.popleft() if self.rx_queue else b""

    def write(self, data):
        cmd = json.loads(data.decode("utf-8"))
        if cmd.get("type") != "actuator_command":
            return len(data)
        cid = cmd.get("command_id", "")
        if cid == self.last_cmd_id:
            ack = {"type": "command_ack", "command_id": cid, "applied": False, "actual_gate_position": self.actual_gate, "pump_status": self.pump_status, "error": "duplicate_command"}
        else:
            self.last_cmd_id = cid
            if not self.servo_stuck:
                self.actual_gate = int(cmd["gate_position"])
            self.pump_status = cmd["pump_status"]
            ack = {"type": "command_ack", "command_id": cid, "applied": not self.servo_stuck, "actual_gate_position": self.actual_gate, "pump_status": self.pump_status}
        if not self.drop_ack:
            self.rx_queue.append((json.dumps(ack) + "\n").encode("utf-8"))
        return len(data)

    def close(self):
        pass


class TestHardwareIntegration(unittest.TestCase):
    def test_end_to_end_scenarios_a_to_d_and_swmm_replay(self):
        mock_esp = MockESP32Transport()
        gw = HardwareGateway(mock_esp, state_path="outputs/hil_state.json")
        results = []

        # Scenario A: Normal operation
        mock_esp.push_telemetry(25.0, 8.0, "healthy")
        gw.step_cycle()
        self.assertEqual((gw.last_ack.actual_gate_position, gw.last_command.warning_level), (0, "normal"))
        results.append({"test_name": "Scenario A: Normal", "transport_type": "mock_esp32_transport", "used_real_wokwi": False, "status": "PASSED", "actual_gate": gw.last_ack.actual_gate_position})

        # Scenario B: Rising water level
        mock_esp.push_telemetry(95.0, 62.0, "healthy")
        gw.step_cycle()
        self.assertTrue(gw.ack_confirmed)
        self.assertGreater(gw.last_ack.actual_gate_position, 0)
        results.append({"test_name": "Scenario B: Rising Water", "transport_type": "mock_esp32_transport", "used_real_wokwi": False, "status": "PASSED", "actual_gate": gw.last_ack.actual_gate_position})

        # Scenario C: Critical flood condition
        mock_esp.push_telemetry(165.0, 110.0, "healthy")
        gw.step_cycle()
        self.assertEqual((gw.last_ack.actual_gate_position, gw.last_ack.pump_status, gw.last_command.warning_level), (85, "on", "critical"))
        results.append({"test_name": "Scenario C: Critical Flood", "transport_type": "mock_esp32_transport", "used_real_wokwi": False, "status": "PASSED", "actual_gate": gw.last_ack.actual_gate_position})

        # Scenario D: Sensor failure -> safe fallback
        mock_esp.push_telemetry(-1.0, 50.0, "disconnected")
        gw.step_cycle()
        self.assertEqual((gw.last_command.source, gw.last_ack.actual_gate_position, gw.last_ack.pump_status), ("safe_fallback", 0, "off"))
        results.append({"test_name": "Scenario D: Sensor Failure Fallback", "transport_type": "mock_esp32_transport", "used_real_wokwi": False, "status": "PASSED", "fallback_source": gw.last_command.source})

        # Mode B: MPC-SWMM decision replay over mocked ESP32
        ad = HardwareControllerAdapter("mpc_swmm")
        swmm_cmd = ad.replay_swmm_decision({"J2": 1.85, "J3": 1.65, "J6": 0.9, "J7": 0.8, "DET_Basin": 0.7, "C8_flow": 1.5}, "pumped_mpc", use_mpc=True)
        gw.send_command(swmm_cmd)
        raw_ack = mock_esp.readline().decode("utf-8")
        gw.process_incoming_line(raw_ack)
        gw.save_state()
        self.assertTrue(gw.ack_confirmed)
        results.append({"test_name": "Mode B: MPC-SWMM Replay", "transport_type": "mock_esp32_transport", "used_real_wokwi": False, "status": "PASSED", "actual_gate": gw.last_ack.actual_gate_position})

        os.makedirs("outputs", exist_ok=True)
        with open("outputs/hardware_hil_test_results.json", "w") as f:
            json.dump(results, f, indent=2)


if __name__ == "__main__":
    unittest.main()
