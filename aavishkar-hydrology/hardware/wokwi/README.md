# Wokwi ESP32 Hardware-in-the-Loop (HIL) Circuit

## Components & ESP32 GPIO Mapping
| Component | Purpose | ESP32 GPIO | Notes |
| :--- | :--- | :---: | :--- |
| `HC-SR04` | Ultrasonic water-level sensor | `TRIG: D5`, `ECHO: D18` | `ECHO` stepped down 5V → 3.3V via `1kΩ / 2kΩ` voltage divider |
| `Potentiometer` | Rainfall intensity (`0–150 mm/h`) | `SIG: D34` | `ADC1` input (`3V3` reference) |
| `Servo` | Diversion gate (`0°–90°`) | `PWM: D13` | Powered from `VIN` |
| `Blue LED` | Pump ON/OFF indicator | `D14` | Represents `P_Det_Out` pump state |
| `Green / Yellow / Red LEDs` | `normal` / `warning` / `critical` | `D25 / D26 / D27` | Status indicators |
| `Buzzer` | Critical flood alert | `D19` | Active on `warning_level == "critical"` |
| `Pushbutton (Red)` | Sensor fault injection | `D32` (`INPUT_PULLUP`) | Simulates ultrasonic disconnect |
| `Pushbutton (Blue)` | Actuator fault injection | `D33` (`INPUT_PULLUP`) | Simulates servo stuck |

## Running with Wokwi for VS Code (RFC2217)
1. Open `hardware/wokwi/` in VS Code with the **Wokwi Simulator** extension.
2. Start simulation (`F1` → `Wokwi: Start Simulator`). `wokwi.toml` exposes RFC2217 serial on `localhost:4000`.
3. Run the Python gateway:
   ```powershell
   .\venv\Scripts\python.exe scripts/hardware_gateway.py --url rfc2217://localhost:4000
   ```
