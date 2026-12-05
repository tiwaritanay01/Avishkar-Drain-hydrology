# Wokwi + Python Hardware-in-the-Loop (HIL) Integration

## 1. Architecture & Provenance
```mermaid
flowchart LR
    A["Wokwi ESP32 DevKit (HC-SR04 + Pot + Servo + LEDs + Buzzer + Buttons)"] <-->|"RFC2217 Serial (localhost:4000) / JSON Lines"| B["Python Hardware Gateway (scripts/hardware_gateway.py)"]
    B --> C["Protocol Validator (scripts/hardware_protocol.py)"]
    C --> D["Controller Adapter (Mode A: hardware_demo_controller / Mode B: SWMM Replay)"]
    B --> E["HIL State File (outputs/hil_state.json)"]
    E --> F["Streamlit Dashboard HIL Section (app.py)"]
```
**Honest Transport Status:** Automated unit/integration tests in `tests/test_hardware_*.py` use `MockESP32Transport` (`used_real_wokwi: false`, `50/50 PASSED`). Live bidirectional Wokwi RFC2217 verification (`rfc2217://localhost:4000`, `used_real_wokwi: true`) was subsequently executed and **`PASSED`** across Phases 2–5 (`reports/live_wokwi_verification.md`, `outputs/live_wokwi_run_log.json`).

---

## 2. Circuit & ESP32 GPIO Mapping (`hardware/wokwi/diagram.json`)
- **HC-SR04:** `TRIG → GPIO 5`, `ECHO → 1kΩ / 2kΩ voltage divider (5V → 3.3V) → GPIO 18`.
- **Potentiometer (Rainfall `0–150 mm/h`):** `SIG → GPIO 34` (`ADC1`).
- **Servo (Diversion Gate `0°–90°`):** `PWM → GPIO 13`.
- **Pump Indicator LED (Blue):** `GPIO 14`.
- **Status LEDs (`normal` / `warning` / `critical`):** `GPIO 25 / 26 / 27`.
- **Buzzer:** `GPIO 19`.
- **Fault Pushbuttons (`INPUT_PULLUP`):** `Sensor_Fault → GPIO 32`, `Actuator_Fault → GPIO 33`.

---

## 3. JSON Lines Protocol (`scripts/hardware_protocol.py`)
- **Telemetry (`ESP32 → Python`):** `type="telemetry"`, `device_id`, strictly increasing `sequence`, `timestamp_ms`, `water_level_cm` (`[-1, 300]`), `rainfall_mm_h` (`[0, 300]`), `sensor_status`, `gate_position`, `pump_status`.
- **Command (`Python → ESP32`):** `type="actuator_command"`, `command_id`, `gate_position` (`0–90`), `pump_status` (`on`/`off`), `warning_level` (`normal`/`warning`/`critical`), `reason`, `source`.
- **Acknowledgement (`ESP32 → Python`):** `type="command_ack"`, `command_id`, `applied`, `actual_gate_position`, `pump_status`, optional `error`.

---

## 4. Controller Integration & Safe Fallback (`scripts/hardware_controller_adapter.py`)
- **Mode A (`hardware_demo_controller`):** Deterministic single-node level/rainfall rules (`normal` → `0°/off`, `warning` → `35°–75°`, `critical` → `85°/on`).
- **Mode B (`rule_based_swmm` / `mpc_swmm`):** Replays actual SWMM/MPC controller decisions (`ORIF_Divert_1` `0..1` → `0..90°`, `outlet` → pump `on`/`off`).
- **Fallback (`safe_fallback`):** Triggered on `sensor_status != "healthy"`, `stale_telemetry`, or `NaN`; sets gate `0°`, pump `off`, and records reason.

---

## 5. Exact Startup Commands
1. **Start Wokwi Simulator (VS Code):** Open `hardware/wokwi/` in VS Code → `F1` → `Wokwi: Start Simulator` (exposes `rfc2217://localhost:4000`).
2. **Start Python HIL Gateway:**
   ```powershell
   cd c:\dev\avishkar\aavishkar-hydrology
   .\venv\Scripts\python.exe scripts\hardware_gateway.py --url rfc2217://localhost:4000 --cycles 0
   ```
3. **Start Streamlit Dashboard (`http://localhost:8501`):**
   ```powershell
   cd c:\dev\avishkar\aavishkar-hydrology
   .\venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
   ```
