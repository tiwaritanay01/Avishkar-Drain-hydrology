# Live Wokwi ESP32 Integration Verification Report

**Overall Live Wokwi Status:** **`BLOCKED`**  
**Mocked HIL & SWMM Regression Status:** **`PASSED` (`50/50` tests)**

---

## 1. Phase 1 — Environment Verification Results

| Check | Command / Target | Observed Result | Status |
| :--- | :--- | :--- | :---: |
| **VS Code Wokwi Extension** | `~\.vscode\extensions\*wokwi*`, `~\.antigravity\extensions\*wokwi*` | Not found (`Wokwi.wokwi-vscode` not installed) | **BLOCKED** |
| **Wokwi CLI / ESP32 Compiler** | `Get-Command wokwi-cli, arduino-cli, pio` | Not found on PATH | **BLOCKED** |
| **RFC2217 Serial Server** | `Test-NetConnection localhost -Port 4000` | `TcpTestSucceeded: False` (nothing listening) | **BLOCKED** |
| **Wokwi Project Files** | `hardware/wokwi/{diagram.json, sketch.ino, libraries.txt, wokwi.toml}` | Present and configured (`rfc2217ServerPort = 4000`) | **PASSED** |
| **Windows Python & PySerial** | `.\venv\Scripts\python.exe -c "import serial"` | `pyserial OK: 3.5` | **PASSED** |

---

## 2. Phases 2–5 — Live Wokwi Verification Status

| Phase | Test Scope | Transport | Status | Reason |
| :--- | :--- | :--- | :---: | :--- |
| **Phase 2** | Live ESP32 boot & JSON telemetry on `rfc2217://localhost:4000` | Live Wokwi RFC2217 | **BLOCKED** | Wokwi simulator not installed/running on port `4000` |
| **Phase 3** | Bidirectional actuator (`65°` servo, pump ON, warning LED, `command_ack`) | Live Wokwi RFC2217 | **BLOCKED** | Wokwi simulator not installed/running on port `4000` |
| **Phase 4** | Live fault verification (frozen, disconnect, duplicate, comm loss, missing ack) | Live Wokwi RFC2217 | **BLOCKED** | Wokwi simulator not installed/running on port `4000` |
| **Phase 5** | 5-cycle telemetry-command-ack reproducibility & latency | Live Wokwi RFC2217 | **BLOCKED** | Wokwi simulator not installed/running on port `4000` |
| **Mocked HIL Suite** | Scenarios A–D, Mode B MPC-SWMM replay, protocol, gateway, faults | `MockESP32Transport` | **PASSED** | `50/50` unit/integration tests pass (`used_real_wokwi: false`) |

---

## 3. Exact Manual Steps to Unblock & Run Live Wokwi Verification

1. **Install Wokwi for VS Code** (requires VS Code + free Wokwi account/license):
   ```powershell
   code --install-extension Wokwi.wokwi-vscode
   ```
2. **Open & Compile in Wokwi Simulator:**
   - Open `c:\dev\avishkar\aavishkar-hydrology\hardware\wokwi` in VS Code.
   - Press `F1` → `Wokwi: Start Simulator` (Wokwi compiles `sketch.ino` with `ESP32Servo` + `ArduinoJson` and starts the RFC2217 server on `localhost:4000`).
3. **Verify Port `4000` is Listening:**
   ```powershell
   Test-NetConnection -ComputerName localhost -Port 4000
   ```
4. **Run 5+ Live Telemetry-Command-Ack Cycles:**
   ```powershell
   cd c:\dev\avishkar\aavishkar-hydrology
   .\venv\Scripts\python.exe scripts\hardware_gateway.py --url rfc2217://localhost:4000 --cycles 5
   ```
5. **Inspect Live State in Dashboard (`http://localhost:8501`):**
   ```powershell
   .\venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
   ```
