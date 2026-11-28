# Leisure Pools

![GitHub release (latest by date)](https://img.shields.io/github/v/release/stijn220/leisure-pools?style=flat-square)
[![HACS](https://img.shields.io/badge/HACS-Default-orange.svg?style=flat-square)](https://github.com/hacs/integration)

Home Assistant integration for **Leisure Pools** pool controllers built on the
**eSmart107** HMI platform. Talks directly to the controller over the local
network — no cloud, no broker, no extra services.

![Dashboard screenshot](docs/images/dashboard.png)

## Features

- Pool light on/off plus a "next colour" button
- Pool cover open / close / stop, with state and lock switch
- Pump mode selector: `auto`, `uit`, `speed 1-3`, `vacuum`, `backwash`, `rinse`
- Water sensors: pH, redox (chlorine), water temperature
- Alarm and status banners as binary sensors
- Live updates over the controller's Server-Sent Events stream (`local_push`)

### Entities

**Sensors**

| Entity | Notes |
|---|---|
| pH, Redox | Measured values from the measurement chamber |
| Water Temperature | Temperature at the redox probe (the value shown on the HMI home screen) |
| Motor Speed | Actual drive frequency in Hz |
| Pump Speed | Actual pump speed in % (the drive runs at `% / 2` Hz, so 100 % = 50 Hz) |
| pH / Redox Dosing Minutes, pH / Redox Container Minutes | Dosing consumption counters (diagnostic) |
| Heat Pump Temperature / Setpoint / Compressor / Mode | Only created when the controller reports a heat pump fitted |

**Controls**

| Entity | Type | Notes |
|---|---|---|
| Pump Mode | select | `auto`, `uit`, `speed 1-3`, `vacuum`, `backwash`, `rinse` |
| Pump Speed 1 / 2 / 3 | number (%) | The three manual speed presets, 5–100 % |
| Backwash / Vacuum / Rinse / Skimmer / Fill Speed and Time | number | Pump programme settings |
| Frost Protection Temperature / Speed | number | |
| pH Setpoint, Redox Setpoint | number | Dosing setpoints — changes affect water chemistry |
| pH Dosing Mode, Redox Dosing Mode | select | `manual`, `lp_mode`, `program` (redox) / `off_winter` (pH) |
| Chlorine Shock | switch | Starts/stops the chlorine shock programme |
| Chlorine Shock pH / Redox Setpoint, Max Time | number | |
| Pump Always On With Open Cover, Keep Pump Running While Cover Moves | switch | |
| Cover Lock | switch | |
| Reset Measurement Alarms | button | Clears pH/redox alarms |
| pH / Redox Warning & Alarm thresholds | number | Disabled by default; enable in the entity settings |

**Binary sensors**

| Entity | Notes |
|---|---|
| Alarm and process banners | One per controller message |
| Jet Pump, UV Lamp, Garden Lighting, Heat Pump, Heat Pump ECO Mode | Status only; created only when the controller reports the equipment fitted |

Device info shows the PLC software version and the cabinet serial number.

## Installation

### HACS

1. In Home Assistant, open **HACS → Integrations**.
2. Add this repository as a custom repository (category: Integration), or
   search for **Leisure Pools** if it's already in your HACS index.
3. Click **Download**.
4. Restart Home Assistant.
5. Go to **Settings → Devices & Services → + Add Integration** and pick
   **Leisure Pools**.

### Manual

1. Copy `custom_components/leisure_pools/` into your Home Assistant
   `config/custom_components/` directory.
2. Restart Home Assistant.
3. **Settings → Devices & Services → + Add Integration → Leisure Pools**.

## Configuration

During setup you provide:

| Field    | Description                                      | Default |
|----------|--------------------------------------------------|---------|
| Host     | IP or hostname of the controller (e.g. `192.168.20.3`) | —     |
| Username | Controller username                              | `admin` |
| Password | Controller password                              | `admin` |

## Lovelace dashboard

A starter dashboard card (alarms grid plus controls) is in
[lovelace/leisure-pool-card.yaml](lovelace/leisure-pool-card.yaml). Copy it
into a dashboard view and tweak entity IDs as needed.

## Repository layout

```
.
├── custom_components/leisure_pools/   Home Assistant integration
├── lovelace/                          Example Lovelace card YAML
├── docs/
│   ├── images/                        Screenshots used in the README
│   └── reference/
│       ├── api-samples/               Captured SSE / alarm / message JSON
│       └── controller-project/        Original eSmart107 HMI project bundle
└── tools/                             Dev probes (SSE sniffer, page dumper)
```

The `docs/reference/` folder is reverse-engineering material — not needed at
runtime, but useful when adding new entities or debugging the controller.

## Development

The integration is a thin client on top of the controller's HTTP + SSE API.
See [tools/README.md](tools/README.md) for the SSE probe used to capture live
tag streams; sample captures are in
[docs/reference/api-samples/](docs/reference/api-samples/).

Issues and PRs: <https://github.com/stijn220/leisure-pools/issues>
