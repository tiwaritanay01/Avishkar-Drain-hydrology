# Live Wokwi ESP32 Integration Verification Report

**Overall Live Wokwi Status:** **`PASSED`** (`rfc2217://localhost:4000`, `sion-node-01`)  
**Mocked HIL & SWMM Regression Status:** **`PASSED` (`50/50` tests)**  
**Raw Evidence Log:** `outputs/live_wokwi_run_log.json`, `outputs/hil_state.json`

---

## 1. Phase 1 — Environment Verification
- **VS Code Wokwi Extension:** `Wokwi.wokwi-vscode` `v4.1.0` installed and running.
- **ESP32 Firmware:** Compiled `hardware/wokwi/sketch.ino` via `arduino-cli 1.6.0` (`esp32:esp32@4.0.0`, `ESP32Servo@3.2.1`, `ArduinoJson@7.4.3`) into `hardware/wokwi/build/sketch.ino.bin` (`315 KB`) and `sketch.ino.elf` (`6.5 MB`).
- **RFC2217 Server:** `Test-NetConnection localhost -Port 4000` → `TcpTestSucceeded: True`.
- **Windows Python & PySerial:** `pyserial 3.5` OK.

---

## 2. Phases 2–5 — Live Wokwi Verification Results (`used_real_wokwi: true`)

| Phase | Test Scope | Observed Result | Latency | Status |
| :--- | :--- | :--- | :---: | :---: |
| **Phase 2** | Live ESP32 telemetry on `rfc2217://localhost:4000` | `sion-node-01`, `seq=69`, `timestamp_ms=69104`, `sensor_status="healthy"` | — | **PASSED** |
| **Phase 3** | Bidirectional actuator (`65°` servo, pump ON, warning LED) | `cmd-live-0065` → `ack` `applied=true, actual_gate_position=65, pump_status="on"`; next telemetry `seq=70` confirmed `gate_position=65, pump_status="on"` | `558.42 ms` | **PASSED** |
| **Phase 4a** | Invalid command (`gate=120`) | ESP32 returned `applied=false, error="gate_out_of_bounds"` | — | **PASSED** |
| **Phase 4b** | Duplicate command (`cmd-live-0065`) | ESP32 returned `applied=false, error="duplicate_command"` | — | **PASSED** |
| **Phase 4c** | Sensor frozen (`fault_config`) | Telemetry `seq=71` reported `sensor_status="frozen"` → `adapter_source="safe_fallback"` | — | **PASSED** |
| **Phase 4d** | Sensor disconnected (`fault_config`) | Telemetry `seq=72` reported `water_level_cm=-1, sensor_status="disconnected"` → `adapter_source="safe_fallback"` | — | **PASSED** |
| **Phase 4e** | Missing acknowledgement (`drop_ack=true`) | `ack_confirmed=false`, `active_faults=["ack_timeout"]` | — | **PASSED** |
| **Phase 5** | 5 complete telemetry–command–ack cycles | `seq=74..78`, `cmd-0003..cmd-0007`, all `applied=true` | `515.25–617.25 ms` | **PASSED** |

---

## 3. Distinction Between Mocked and Live Tests
- **Mocked Transport (`MockESP32Transport`, `used_real_wokwi: false`):** Covered in `tests/test_hardware_*.py` (`50/50` regression suite, including Mode B `MPC-SWMM` replay).
- **Live Wokwi RFC2217 (`rfc2217://localhost:4000`, `used_real_wokwi: true`):** Verified via `scripts/verify_live_wokwi.py` against the running Wokwi ESP32 simulator.
