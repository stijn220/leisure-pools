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
- Week schedule of the circulation pump: two services to change it, a sensor
  that shows what is scheduled right now, and an example dashboard card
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
| Scheduled Pump Speed | What the week schedule asks for at the controller's current time; the whole week is in the attributes (see [Pump schedule](#pump-schedule)) |
| pH / Redox Dosing Minutes, pH / Redox Container Minutes | Dosing consumption counters (diagnostic) |
| Light Type | Lamp type selected on the service screen (diagnostic) |
| Heat Pump Temperature / Setpoint / Compressor / Mode | Only created when the controller reports a heat pump fitted |

**Controls**

| Entity | Type | Notes |
|---|---|---|
| Light | light | On/off only; see [Pool light](#pool-light) |
| Next Light Color | button | Sends the power pulse that makes the lamp step to its next colour |
| Pump Mode | select | `auto`, `uit`, `speed 1-3`, `vacuum`, `backwash`, `rinse` |
| Pump Speed 1 / 2 / 3 | number (%) | The three manual speed presets, 5–100 % |
| Backwash / Vacuum / Rinse / Skimmer / Fill Speed and Time | number | Pump programme settings |
| Frost Protection Temperature / Speed | number | |
| pH Setpoint, Redox Setpoint | number | Dosing setpoints — changes affect water chemistry |
| pH Dosing Mode, Redox Dosing Mode | select | `manual`, `lp_mode`, `program` (redox) / `off_winter` (pH) |
| Chlorine Shock | switch | Starts/stops the chlorine shock programme |
| Chlorine Shock pH / Redox Setpoint, Max Time | number | |
| Pump Always On With Open Cover, Keep Pump Running While Cover Moves | switch | |
| Lights Off When Cover Closed | switch | Service option; while on, the controller refuses to switch the light on with a closed cover |
| Light Max On Time | number (min) | The light switches itself off after this many minutes |
| Cover Lock | switch | |
| Reset Measurement Alarms | button | Clears pH/redox alarms |
| pH / Redox Warning & Alarm thresholds | number | Disabled by default; enable in the entity settings |

**Binary sensors**

| Entity | Notes |
|---|---|
| Alarm and process banners | One per controller message |
| Jet Pump, UV Lamp, Garden Lighting, Heat Pump, Heat Pump ECO Mode | Status only; created only when the controller reports the equipment fitted |

Device info shows the PLC software version and the cabinet serial number.

## Pump schedule

The controller runs the circulation pump from a week schedule: one block per
hour (7 × 24), each `uit`, `speed 1`, `speed 2` or `speed 3` (the percentages
set with Pump Speed 1–3). Block 0 is 00:00–00:59, block 23 is 23:00–23:59. The
same table is edited on the HMI "Time table" screen. The controller reads the
blocks directly, so a change from Home Assistant takes effect within seconds —
no "save" step.

The schedule follows the **controller's clock**, not Home Assistant's. The
`Scheduled Pump Speed` sensor therefore evaluates it with the controller's
weekday and hour, which it exposes as attributes:

| Attribute | Meaning |
|---|---|
| `plc_weekday`, `plc_hour` | Controller clock (`monday` … `sunday`, hour 0–23) |
| `next_change`, `next_speed` | Next hour block with a different speed |
| `monday` … `sunday` | 24 values per day, `0` = off, `1`–`3` = speed 1–3 |
| `scheduled_hours_per_week` | Number of blocks that are not off |

### Services

`leisure_pools.set_pump_schedule` sets a range of hours on one or more days.
The end hour is inclusive. An end hour before the start hour runs past
midnight into the next day: Friday 22 → 2 sets Friday 22:00–23:59 and
Saturday 00:00–02:59.

```yaml
service: leisure_pools.set_pump_schedule
data:
  days: [monday, tuesday, wednesday, thursday, friday]
  start_hour: 8
  end_hour: 10
  speed: speed 2
```

`leisure_pools.set_pump_schedule_day` replaces all 24 blocks of one day:

```yaml
service: leisure_pools.set_pump_schedule_day
data:
  day: saturday
  speeds: [0, 3, 0, 0, 3, 0, 0, 3, 0, 0, 0, 3, 0, 0, 0, 0, 3, 0, 0, 0, 0, 3, 0, 0]
```

Both accept `uit` / `speed 1` / `speed 2` / `speed 3` or the numbers 0–3, and
both return the resulting week when called with `response_variable`. Pass
`config_entry_id` only when more than one controller is set up. A write the
controller refuses raises an error instead of silently continuing.

### Dashboard card

[lovelace/pump-schedule-card.yaml](lovelace/pump-schedule-card.yaml) is a
Markdown card that draws the week as a 7 × 24 grid in the colours the HMI
uses (⬜ off, 🟩 speed 1, 🟧 speed 2, 🟪 speed 3) and marks the controller's
current day and hour.

## Pool light

The controller only knows whether the light is on or off. Colours are cycled
by the lamp itself on every short power interruption; that is what the
`Next Light Color` button sends. The PLC does not report which colour is
active, so a colour cannot be selected directly.

Two attributes on the light entity help with automations:

- `blocked_by_cover`: the cover is closed and `Lights Off When Cover Closed`
  is on, so the controller ignores "on" commands. `light.turn_on` then raises
  an error instead of failing silently.
- `color_changing`: the controller is in the middle of a colour change.

Calling `light.turn_on` on a light that is already on does nothing (it would
otherwise step the colour).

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
[lovelace/leisure-pool-card.yaml](lovelace/leisure-pool-card.yaml), and the
pump week schedule card in
[lovelace/pump-schedule-card.yaml](lovelace/pump-schedule-card.yaml). Copy
them into a dashboard view and tweak entity IDs as needed.

## Repository layout

```
.
├── custom_components/leisure_pools/   Home Assistant integration
├── lovelace/                          Example Lovelace cards YAML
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
