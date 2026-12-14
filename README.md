# ToxiGuard — AI/ML & Generative AI Incident Intelligence

[![Python tests](https://github.com/DevanshGoyal29/ToxiGuard/actions/workflows/tests.yml/badge.svg)](https://github.com/DevanshGoyal29/ToxiGuard/actions/workflows/tests.yml)

**Live demo:** [Open ToxiGuard](https://toxiguard-demo.onrender.com) (Render free hosting; initial load may be slow).

**Stack:** Python · FastAPI · Random Forest · OpenAI API · Pydantic · SQLite · JavaScript · Pytest

A simulated toxic-gas monitoring platform combining predictive machine learning with evidence-grounded generative AI for retrospective incident review. This is a research and portfolio prototype, not a validated life-safety system.

### Generative AI workflow

1. Capture a bounded snapshot of simulated readings and recent alerts.
2. Extract evidence records with stable IDs, excluding coordinates and simulator truth.
3. Send the evidence and a constrained prompt to the OpenAI Chat Completions API asynchronously.
4. Validate the JSON response with Pydantic and reject unknown evidence references.
5. Display the report and source evidence in the dashboard for human review.

The LLM cannot change alarms, threat levels or evacuation decisions. It is optional; the original simulator runs without an API key.

### Verified testing

GitHub Actions run [#3](https://github.com/DevanshGoyal29/ToxiGuard/actions/runs/49400379945): **28 passed, 0 failed, 1 warning (5.05 seconds)** on Python 3.11. The four new cases cover evidence extraction, missing credentials, mocked provider success and rejection of invented evidence IDs. The public Render demo has been reported working by the project owner. Live LLM provider calls have not been verified.

ToxiGuard gives soldiers and responders a warning, and a countdown, before invisible gases
(methane, carbon monoxide, ammonia) incapacitate them. This is a complete software version of
the system. The ESP32 wearables and the LoRa radio are **simulated**. Everything the Raspberry
Pi gateway would do runs for real:

- packet verification
- exposure tracking
- survival timer
- rules and ML threat level
- alerts and evacuation routing
- logging
- dashboard

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                      # opens on http://127.0.0.1:8000
```

The first start trains the ML model, which takes about 20 seconds. Useful options:

```bash
python run.py --scenario bunker_co --soldiers 12 --speed 5
python run.py --no-model           # rules only
python run.py --host 0.0.0.0       # open the dashboard from other devices on your network
python -m toxiguard.model --runs 300  # retrain the model and print its evaluation
python -m pytest                   # 28 tests
```

**Scenarios:**

| Scenario | What happens |
|---|---|
| `cave_methane` | Methane seeps into a cave and displaces oxygen (based on the July 2025 incident) |
| `bunker_co` | Generator exhaust fills a bunker with CO |
| `chemical_release` | A fast-spreading ammonia release, plus a CO source |
| `calm` | No leaks: release gas yourself by clicking the map |

## Demo script (about 3 minutes)

1. **Start** with `cave_methane` at 5× speed. The methane plume grows on the map, and soldiers who
   walk into it change colour and evacuate on their own (the wearable's hard-limit alarm).
2. **Show early warning.** Watch the Alerts panel for *"model predicts HIGH within 60 s
   (readings now SAFE)"*. The gateway orders that soldier out before the readings cross a limit.
3. **Show the survival timer.** Switch to `bunker_co`, click a soldier, and watch their COHb and
   survival timer charts. The wearable panel shows exactly what the soldier sees.
4. **Show what happens without the system.** Untick *Wearable hard-limit alarms* and
   *Gateway auto-evacuation*, restart, and soldiers go down (MAN DOWN alerts with locations).
5. **Show lost contact.** Click *Cut radio* on a soldier. The soldier goes STALE, then OFFLINE
   with a critical alert. The dashboard never shows SAFE for a soldier it can't hear, and their
   timer keeps counting down.
6. **Show security.** Click *Simulate spoofed packet*. The packet's signature is wrong, so the
   gateway rejects it and logs a security alert.

## How it works

```
 Virtual soldier node (= ESP32 wearable)     Simulated LoRa channel        Gateway engine (= Raspberry Pi)
 ┌───────────────────────────────────┐      ┌──────────────────────┐      ┌──────────────────────────────────┐
 │ breathes the gas field            │      │ 433 MHz, SF7, 125 kHz│      │ CRC + signature + replay check   │
 │ sensors: lag, drift, noise, warmup│ 26 B │ Semtech airtime calc │      │ exposure: COHb, hypoxia, NH3 dose│
 │ vitals: heart rate, SpO2          │─────▶│ path loss + fading   │─────▶│ survival timer (mm:ss)           │
 │ hard-limit alarm → self-evacuate  │◀─────│ time slots: 148 ms   │◀─────│ rules (floor) + ML (60 s ahead)  │
 │ display: level, timer, exit       │ 15 B │ loss / bit errors    │      │ alerts, safest-exit routing      │
 └───────────────────────────────────┘      └──────────────────────┘      │ SQLite log → FastAPI → dashboard │
                                                                          └──────────────────────────────────┘
```

| File | Role |
|---|---|
| [toxiguard/config.py](toxiguard/config.py) | All limits, timings and radio settings in one place |
| [toxiguard/world.py](toxiguard/world.py) | Gas leaks that grow and spread; methane displaces O₂; scenarios |
| [toxiguard/node.py](toxiguard/node.py) | Virtual soldier: movement, sensors, vitals, on-node alarm, radio |
| [toxiguard/packet.py](toxiguard/packet.py) | Binary uplink and downlink formats with HMAC signature and CRC-16 |
| [toxiguard/radio.py](toxiguard/radio.py) | LoRa airtime, slot capacity, path loss, packet loss |
| [toxiguard/exposure.py](toxiguard/exposure.py) | Dose model, survival timer and threat rules |
| [toxiguard/engine.py](toxiguard/engine.py) | Gateway: verification, tracking, alerts, evacuation, exit routing |
| [toxiguard/model.py](toxiguard/model.py) | Training data from simulation, Random Forest training and evaluation |
| [toxiguard/server.py](toxiguard/server.py) | FastAPI with WebSocket live updates and a REST API for commands |
| [dashboard/](dashboard/) | Command-post web UI (plain HTML, CSS and JavaScript, no build step) |

### The survival timer

The timer is the time until the soldier can no longer evacuate on their own, based on everything
they have breathed so far. It takes the shortest of three clocks:

- **CO:** carboxyhaemoglobin (COHb) builds up towards a level set by the current concentration
  (a simplified first-order uptake model). The limit is 30% COHb.
- **Low O₂:** the fraction of the time to incapacitation already used up, from a table by O₂ level.
  Methane is dangerous mainly because it displaces oxygen.
- **NH₃:** the dose so far (concentration × time) against a budget of 300 ppm (IDLH) × 30 min.

Exposure keeps accumulating at the last known level while a soldier is out of contact.

Pulse oximeters cannot detect CO poisoning, because COHb reads as normal oxygen saturation. That
is why CO is tracked as a dose, not from SpO₂.

### Rules and ML

- **The rules are the safety floor.** They set the threat level from the current readings, the
  accumulated dose and man-down detection.
- **The ML model can only raise the threat level, never lower it.** It is a Random Forest that
  predicts the worst threat level in the next 60 s from the readings, how they are changing
  (15 s and 60 s trends) and the dose so far.
- **The gateway orders evacuation at HIGH or above.** It routes each soldier to the exit that
  is safest given the gas reported by every soldier, not simply the nearest one. The choice only
  changes when another exit is clearly better, so soldiers don't zig-zag between exits.

### Results (simulated; reproduce with the commands above)

**Soldiers incapacitated in 15 minutes** (12 runs × 8 soldiers per scenario):

| Configuration | Cave methane | Bunker CO | Ammonia release |
|---|---|---|---|
| No system | 2 / 96 | 18 / 96 | 17 / 96 |
| Wearable alarm only | 0 / 96 | 0 / 96 | 0 / 96 |
| Gateway only | 0 / 96 | 0 / 96 | 0 / 96 |
| **Full system** | **0 / 96** | **0 / 96** | **0 / 96** |

The wearable alarm and the gateway each prevent every casualty on their own, so the system
still protects soldiers if one of them fails.

**ML model** (on simulated runs held out from training, predicting 60 s ahead):

- **Accuracy:** 86%, compared with 84% for "assume the level stays the same".
- **Early warnings:** it flags about 32% of upcoming HIGH-or-worse moments before the readings
  show them, with about 1% false alarms.
- **Lead time:** in nearly every soldier track that reached HIGH, the ML-assisted level got
  there first, with a median lead of about 15 s.

**Radio:**

- Each soldier needs one 148 ms time slot per cycle, so one 433 MHz channel fits 33 soldiers
  reporting every 5 s.
- 70 soldiers per gateway needs a reporting cycle of about 10.4 s, or a second channel.

## Limits: read before quoting results

- **Everything is simulated.** That includes the gas plumes (Gaussian spread with no walls or
  wind), the sensors and the human physiology. The thresholds follow common industrial-hygiene
  values but are **illustrative and not validated for real life-safety use.**
- **The ML model is trained on simulator data**, so its numbers show the method works, not how
  it would perform in the field. Retrain it on logged readings from real sensors (same features,
  same labels) before making accuracy claims.
- **The network key is a fixed demo key.** A real deployment needs a separate key on each device
  and key rotation.

## Moving to hardware later

The software is split so that each simulated part can be replaced without touching the rest:

- **Firmware:** the ESP32 firmware sends the same 26-byte uplink defined in
  [toxiguard/packet.py](toxiguard/packet.py).
- **Radio:** replace `LoRaChannel` in [toxiguard/radio.py](toxiguard/radio.py) with a reader for a LoRa
  receiver on USB serial (or a LoRa HAT on the Pi).
- **Gateway:** `CommandEngine.on_uplink(raw_bytes, rssi, t)` stays exactly the same.
- **Recommended sensors:** electrochemical CO and O₂ sensors and an NDIR methane sensor. MQ-series
  sensors are fine for demos but too cross-sensitive for safety decisions.

## Legacy code

[legacy/RoboticNose/](legacy/RoboticNose/) holds the team's earlier Flask server and model, kept
for reference only. See [legacy/README.md](legacy/README.md).

## AI incident intelligence (optional)

Generate a retrospective report from a bounded snapshot of simulated node readings and recent alerts. The OpenAI Chat Completions API returns JSON validated by Pydantic; findings must reference existing evidence IDs. Evidence references do not guarantee factual correctness. The report is read-only and never affects the simulation or safety logic.

Set `OPENAI_API_KEY` in your local shell (never commit it). For macOS/Linux, run `export OPENAI_API_KEY='your-key'` before starting the server; in PowerShell use `$env:OPENAI_API_KEY='your-key'`. Use your own key locally; do not share it. Optionally set `TOXIGUARD_LLM_MODEL` (default `gpt-4o-mini`). Start the application normally, then click **Generate report** in the AI incident review panel, or POST to `/api/incident-report`. Synthetic evidence is sent to the provider; do not use real personal or operational data. The endpoint is intended for local use only; add authentication and per-user quotas before public deployment. Requests are limited to one every 30 seconds per process. Missing credentials or provider failures do not affect the simulator.

Run `python -m pytest` for tests. Live provider calls require your own API credentials and may incur charges.
