from typing import Dict, Optional
from scripts.hardware_protocol import ActuatorCommand, TelemetryMsg
from scripts.mpc_controller import MPCController


class HardwareControllerAdapter:
    """
    Translates validated ESP32 telemetry (Mode A) or SWMM controller decisions (Mode B)
    into bounded ESP32 actuator commands.
    """

    def __init__(self, mode: str = "hardware_demo_controller"):
        if mode not in ("hardware_demo_controller", "rule_based_swmm", "mpc_swmm"):
            raise ValueError(f"Unsupported adapter mode: {mode}")
        self.mode = mode
        self._cmd_counter = 0

    def _next_cmd_id(self) -> str:
        self._cmd_counter += 1
        return f"cmd-{self._cmd_counter:04d}"

    def safe_fallback(self, reason: str) -> ActuatorCommand:
        """Conservative fail-safe: hold gate at 0 deg, pump off, warning critical/warning."""
        return ActuatorCommand(
            command_id=self._next_cmd_id(),
            gate_position=0,
            pump_status="off",
            warning_level="warning",
            reason=f"SAFE_FALLBACK: {reason}",
            source="safe_fallback",
        )

    def decide_from_telemetry(self, tel: TelemetryMsg, stale_or_fault: Optional[str] = None) -> ActuatorCommand:
        """Mode A: Deterministic hardware demonstration controller (not full-network MPC)."""
        if stale_or_fault or tel.sensor_status != "healthy" or tel.water_level_cm < 0.0:
            why = stale_or_fault or f"sensor_status={tel.sensor_status}, wl={tel.water_level_cm} cm"
            return self.safe_fallback(why)

        wl = tel.water_level_cm
        rf = tel.rainfall_mm_h

        if wl >= 150.0 or (wl >= 125.0 and rf >= 80.0):
            return ActuatorCommand(
                command_id=self._next_cmd_id(),
                gate_position=85,
                pump_status="on",
                warning_level="critical",
                reason=f"Critical level ({wl:.1f} cm, {rf:.1f} mm/h): open diversion 85 deg + pump ON",
                source="hardware_demo_controller",
            )
        if wl >= 80.0 or rf >= 50.0:
            gate = min(75, max(35, int((wl - 60.0) * 0.75)))
            return ActuatorCommand(
                command_id=self._next_cmd_id(),
                gate_position=gate,
                pump_status="on" if wl >= 100.0 else "off",
                warning_level="warning",
                reason=f"Rising/warning level ({wl:.1f} cm, {rf:.1f} mm/h): proportional gate {gate} deg",
                source="hardware_demo_controller",
            )
        return ActuatorCommand(
            command_id=self._next_cmd_id(),
            gate_position=0,
            pump_status="off",
            warning_level="normal",
            reason=f"Normal state ({wl:.1f} cm, {rf:.1f} mm/h): gate closed, pump OFF",
            source="hardware_demo_controller",
        )

    def replay_swmm_decision(
        self,
        swmm_state: Dict[str, float],
        scenario_id: str,
        use_mpc: bool = False,
    ) -> ActuatorCommand:
        """
        Mode B: Obtain actual actuator command from Rule-Based or MPC-SWMM controller
        and map to ESP32 servo angle (0..90 deg) + pump on/off.
        """
        if use_mpc:
            mpc = MPCController("pumped")
            res = mpc.step(swmm_state)
            orif1 = float(res["ORIF_Divert_1"])
            pump_cmd = float(res["outlet"])
            src = "mpc_swmm"
        else:
            j2_r = swmm_state["J2"] / 2.0
            j6_sp = max(0.0, 1.0 - swmm_state["J6"] / 2.4)
            orif1 = min(1.0, (j2_r - 0.50) * 2.2 * j6_sp) if (j2_r > 0.55 and j6_sp > 0.25) else 0.0
            pump_cmd = 0.0 if (swmm_state["C8_flow"] > 2.2 or swmm_state["J7"] >= 2.28) else 1.0
            src = "rule_based_swmm"

        gate_deg = int(round(max(0.0, min(1.0, orif1)) * 90.0))
        pump_str = "on" if pump_cmd >= 0.5 else "off"
        j2_ratio = swmm_state["J2"] / 2.0
        warn = "critical" if j2_ratio >= 0.98 else ("warning" if j2_ratio >= 0.70 else "normal")
        return ActuatorCommand(
            command_id=self._next_cmd_id(),
            gate_position=gate_deg,
            pump_status=pump_str,
            warning_level=warn,
            reason=f"SWMM replay ({scenario_id}): orif1={orif1:.2f}->{gate_deg}deg, pump={pump_str}",
            source=src,
        )
