# SOLEM Irrigation for Home Assistant

[![Validate](https://github.com/antitoine/ha-solem-irrigation/actions/workflows/validate.yml/badge.svg)](https://github.com/antitoine/ha-solem-irrigation/actions/workflows/validate.yml)
[![Test](https://github.com/antitoine/ha-solem-irrigation/actions/workflows/test.yml/badge.svg)](https://github.com/antitoine/ha-solem-irrigation/actions/workflows/test.yml)
[![HA Marketplace / HACS](https://img.shields.io/badge/HA%20Marketplace%20%2F%20HACS-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-donate-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/antitoine)

A custom [Home Assistant](https://www.home-assistant.io/) integration for
**SOLEM** connected irrigation controllers reached through the **MySOLEM**
cloud.

It talks to the same cloud backend as the [mysolem.com](https://mysolem.com)
web app (a session-cookie API), so it reaches controllers that the
Bluetooth-only community integrations cannot.

**Which hardware works:** anything MySOLEM itself lists as a watering device
with at least one station. Discovery does not care how a controller reaches the
cloud, so LoRa modules behind an **LR-MB** gateway (LR-IS / LR-IP …) and
**WiFi** modules (SMART-IS …) are both picked up, with no configuration
difference. Agricultural **LR-AG** modules, which MySOLEM files apart from
watering devices, are picked up too — see
[limitations](#how-it-works--limitations) for how they differ.
**Bluetooth-only** modules (BL-IP …) are the exception: MySOLEM
has no live link to them, so they get only a *Schedule* sensor — see
[limitations](#how-it-works--limitations). Development happens against an
LR-IS behind an LR-MB-10; other models are reported working by their owners. If
yours is not detected, please
[open an issue](https://github.com/antitoine/ha-solem-irrigation/issues) with a
diagnostics file — see [Reporting a problem](#reporting-a-problem).

> ⚠️ **Unofficial.** This integration is not affiliated with or endorsed by
> SOLEM. It uses a private API reverse-engineered from the MySOLEM web app,
> which may change at any time. Use at your own risk.

## Features

The integration follows the standard Home Assistant irrigation model (the same
one the Hunter Hydrawise integration uses). For each irrigation controller on
your account:

| Entity | What it does |
| --- | --- |
| **Valve** per station | Open it to water that station for its *Run duration* (the controller stops it automatically); close it to stop. Named after the station in MySOLEM. Only one is ever open — the controller waters one station at a time. |
| **Number** *Run duration* per station | How long opening that station's valve runs it (minutes). Each station keeps its own. Shown under *Configuration*. |
| **Select** *Run program* | Pick a stored program to start it now. |
| **Button** *Stop watering* | Stop anything running — a manual station run or a program. |
| **Switch** *Irrigation enabled* | Turn the controller on, or off permanently. Also shows an OFF set from MySOLEM or by a rain gauge. |
| **Switch** *&lt;program&gt; schedule* per program | Turn a stored program on or off. Off "parks" it the way MySOLEM does (it stays stored but never runs); on brings back the schedule it had. Off too for a program with nothing to run (no start time or duration). Shown under *Configuration*. Bluetooth-only controllers get it too. |
| **Number** *Rain delay* | Disable for N days (0 = enabled) — SOLEM's "Report de pluie". Shows the days left, whoever set the delay. |
| **Sensor** *Watering station* | Name of the station currently watering (idle = none). |
| **Sensor** *Schedule* | When the controller next waters, from the programs stored in MySOLEM. Attributes: each program (days or cycle, start times or LR-AG windows, per-station durations, enabled) and every run from today until tomorrow night. *Unknown* while the controller is off. Bluetooth-only controllers get it too. |
| **Sensor** *Last communication* | When the module last talked to the cloud — the LoRa radio contact for modules behind a gateway, the module's own connection for the gateway and for WiFi controllers. |
| **Sensor** *Battery* | Battery indicator (battery-powered modules). |
| **Sensor** *&lt;meter&gt; water used* | SOLEM's lifetime water counter, for controllers with a flow meter (débitmètre). Add it to the Home Assistant **Water** dashboard. |
| **Sensor** *&lt;meter&gt; flow rate* | How fast water is flowing right now — non-zero outside a watering run means a leak. |
| **Sensor** *&lt;turbine&gt; water used today* | For a controller with a turbine flow meter (débitmètre turbine, e.g. on an LR-IP-ECO): the water through it since midnight, in litres, matching MySOLEM's daily figure. Starts again from 0 every day; add it to the Home Assistant **Water** dashboard as it is. |
| **Sensor** *&lt;turbine&gt; flow rate* | How fast water is flowing through the turbine right now, in L/min. |
| **Binary sensor** *&lt;rain sensor&gt;* | For a controller with an on/off rain sensor (capteur de pluie, e.g. a dry-contact Rain Bird RSD) on its sensor input: on (*wet*) while the sensor reports rain, off (*dry*) once it has dried out. Named after the sensor in MySOLEM. While it is wet, the controller skips the stations set to obey it, but it stays ON, so *Irrigation enabled* does not change. |

A SOLEM **rain gauge** (pluviomètre, e.g. on an LR-MS sensor module) gets its
own device with:

| Entity | What it does |
| --- | --- |
| **Sensor** *&lt;probe&gt; temperature* | What a thermometer probe (thermomètre) on the module last read, in °C. |
| **Sensor** *&lt;probe&gt; wind speed* | What an anemometer (anémomètre) last read, in km/h. Attributes include the high threshold MySOLEM alerts on. |
| **Sensor** *&lt;probe&gt; humidity* | What an air-moisture probe (capteur d'humidité de l'air) last read, in %. |
| **Sensor** *&lt;gauge&gt; rainfall* | SOLEM's lifetime rainfall total, in mm. For rain per day or week, point a [`utility_meter`](https://www.home-assistant.io/integrations/utility_meter/) at it. |
| **Binary sensor** *&lt;gauge&gt; rain threshold* | SOLEM's own "beyond thresholds" flag for the gauge, shown as-is — turns on when the day's rainfall crosses the threshold set in MySOLEM, and has been seen to stay on for days after. Attributes: the daily threshold, the action MySOLEM takes when it is exceeded (e.g. *Off for 2 days*), and when it last fired. To know whether watering is held *right now*, read the controllers' *Irrigation enabled* and *Rain delay* instead. |

### Actions (services)

| Action | What it does |
| --- | --- |
| `solem_irrigation.run` | Stop, run a **program**, or run a station for a **specific** duration: `mode` (`stop` / `program` / `station`) plus `program`, `station`, and `duration` (minutes). An explicit `duration` is remembered for the next run. Programs are started through this action. |
| `solem_irrigation.set_enabled` | The on/off command: `enabled` (true/false) plus an optional `days` to disable for a period (rain delay; `0`/omitted = permanent). |
| `solem_irrigation.set_program_schedule` | Edit a stored **program**: its days, start times, station durations or LR-AG windows, water budget, and whether it is on. See [Editing programs](#editing-programs). |
| `solem_irrigation.push_programs` | Push the programs stored in MySOLEM to the controller now. |
| `solem_irrigation.create_backup` | Save a named backup of the controller's programs in MySOLEM (`name` optional), restorable from the MySOLEM app. |

All of them target a controller's *Irrigation enabled* switch (or its device).

Opening a station valve runs it for the remembered duration (default 5 min until
you set one); use `solem_irrigation.run` to run for a specific duration, which
then becomes the new remembered default.

### Editing programs

`solem_irrigation.set_program_schedule` changes one stored program, named by
`program` (its name, index or id). Only the fields you give change; everything
else in the program is sent back exactly as MySOLEM holds it.

```yaml
# A classic controller (LR-IP, LR-IS…): Monday, Wednesday and Friday at 06:00
# and 20:30, 10 minutes on station 1 and 15 on station 2.
action: solem_irrigation.set_program_schedule
target:
  entity_id: switch.garden_irrigation_enabled
data:
  program: Matin
  schedule_type: weekly
  weekdays: [mon, wed, fri]
  start_times: ["06:00", "20:30"]
  durations: {"1": 10, "2": 15}
```

```yaml
# Every 3 days, the first run tomorrow, at 80 % of the programmed durations.
action: solem_irrigation.set_program_schedule
target:
  entity_id: switch.garden_irrigation_enabled
data:
  program: Matin
  schedule_type: interval
  every_days: 3
  offset_days: 1
  water_budget: 80
```

```yaml
# An LR-AG: water 06:00-08:00 throughout, and 22:00-01:00 in cycles of
# 10 minutes on, 20 minutes off.
action: solem_irrigation.set_program_schedule
target:
  entity_id: switch.vineyard_irrigation_enabled
data:
  program: Rang 1
  windows:
    - {start: "06:00", end: "08:00"}
    - {start: "22:00", end: "01:00", soak_on_minutes: 10, soak_off_minutes: 20}
```

```yaml
action: solem_irrigation.push_programs
target:
  entity_id: switch.garden_irrigation_enabled
```

```yaml
action: solem_irrigation.create_backup
target:
  entity_id: switch.garden_irrigation_enabled
data:
  name: Before winter
```

How an edit travels:

- It is saved in **MySOLEM first**, right after an automatic backup of the
  programs (the newest 10 of those, named *HA pre-change …*, are kept; your
  own backups are never touched). The *Schedule* sensor shows it at once.
- It reaches the **controller** with a push, **90 seconds** after the last
  edit, so a burst of edits costs one push. SOLEM rate-limits pushes to a
  controller (an LR-AG allows 30 a day), and a warning is logged past 10 a day.
  Until the push lands, the *Schedule* sensor's `pending_push` is true. Give
  `push: false` to save in MySOLEM only, and push later with
  `solem_irrigation.push_programs` (or from the MySOLEM app). A push that fails
  (controller unreachable) leaves the edit pending, and is logged.
- A **Bluetooth-only** controller gets the edit in MySOLEM only: the cloud
  cannot reach it, so nothing is pushed, and the MySOLEM app hands it over the
  next time the phone connects. Its program switches work the same way; the
  three actions need an *Irrigation enabled* switch, which it has not.

Every module (including the gateway) appears as a Home Assistant **device**;
controllers are linked to the gateway they communicate through. A module you
replace (a new gateway, a swapped controller) comes back as a new device; the
old one can then be deleted from its device page.

## Installation

<!-- ha-marketplace:exclude-start -->
### Home Assistant Marketplace / HACS (recommended)

This integration is not in the default catalog, so add it as a **custom
repository**:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=antitoine&repository=ha-solem-irrigation&category=integration)

1. In Home Assistant, go to **Settings → Marketplace** (or **HACS** on HA
   2026.9–2026.10), open the **⋮** menu (top right) → **Custom repositories**.
2. Repository: `https://github.com/antitoine/ha-solem-irrigation` — Category:
   **Integration** — click **Add**.
3. Search for **SOLEM Irrigation**, open it, and click **Download**.
4. **Restart Home Assistant.**
<!-- ha-marketplace:exclude-end -->

### Manual

1. Download the [latest release](https://github.com/antitoine/ha-solem-irrigation/releases)
   (or clone this repository).
2. Copy the `custom_components/solem_irrigation` folder into your Home Assistant
   `config/custom_components/` directory (create `custom_components` if it does
   not exist).
3. **Restart Home Assistant.**

## Configuration

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=solem_irrigation)

Or go to **Settings → Devices & Services → Add Integration → SOLEM Irrigation**,
then enter your MySOLEM **email**, **password**, and **region** (Europe or
America — the same region you use to log in on mysolem.com).

Your controllers, stations, programs, and gateway are then discovered
automatically. (Pool modules on the same account are ignored — they belong to a
pool integration, not this one.)

## How it works / limitations

- Commands travel **cloud → LR-MB gateway → LoRa downlink → controller**. LoRa
  is duty-cycle limited, so a command you trigger in Home Assistant can take a
  few seconds to a minute to actually act. The integration updates the UI
  optimistically and then reconciles with the controller on the next poll.
- State is polled every 5 minutes (polling faster does not give fresher data).
- **Bluetooth-only modules** (BL-IP and the other `bl-*` models) are only ever
  reached by a phone standing next to them; MySOLEM has no gateway or WiFi link
  to them, and its own web app does not even try to read their state. The
  integration can neither read nor command them, so it gives them only their
  *Schedule* sensor and program switches (removing the other entities versions
  up to 0.9.0b1 created) and logs a warning naming them. Turning a program on
  or off changes MySOLEM's copy only. For these, a Bluetooth integration such as
  [Solem Toolkit](https://github.com/hcraveiro/Home-Assistant-Solem-Toolkit) is
  the realistic route.
- The programs are read at setup and read again when MySOLEM reports a
  programming change, which is checked on every poll, and before every edit
  from Home Assistant, so an edit never overwrites one made in MySOLEM since. Times use Home Assistant's time zone, as the module record carries none.
  `pending_push` is true while MySOLEM holds edits the controller has not
  received yet, and `programming_sent_at` is when MySOLEM last recorded a push
  to it, so an automation can check that a push it asked for went out.
- An agricultural **LR-AG** works like any controller, with these differences:
  it can water several stations at once, so several of its valves can be open
  together, *Watering station* lists them all, and closing a valve stops only
  that station. Its stations are named after their programs, the names MySOLEM
  shows for them. Each program is the schedule of one station, and the LR-AG
  has no command to start one, so *Run program* (and `run` with
  `mode: program`) runs that station for its *Run duration*. It is ON while
  any station is, and its *Rain delay* goes up to 15 days, as in MySOLEM.
- The *Irrigation enabled* switch and the *Rain delay* number follow the
  ON/OFF status the controller reports, so an OFF set from MySOLEM — by hand,
  or by a rain gauge crossing its threshold — shows up in Home Assistant too.
  On a controller whose state carries no such status they fall back to an
  **assumed state**: the last value set from Home Assistant, restored across
  restarts.
- A **flow meter** is a sensor wired to the controller, not a device of its own,
  so its entities live on the controller. *Water used* is SOLEM's own lifetime
  counter, which means restarting Home Assistant never double-counts it. The
  meter only records a reading while water actually flows, so *flow rate* is
  derived from the last minutes of readings; it reads `0` when idle and can be
  briefly unknown in the first minute of a run.
- A **weather probe** on a sensor module — thermometer, anemometer,
  air-moisture — is a plain measurement, not a counter: the value is the
  probe's newest reading, and it stands until the next one. They report every
  10 to 15 minutes, so a reading is normally a few minutes old, and it holds
  (rather than blanking) while the module is unreachable. The *Last
  communication* sensor on the module is what tells you the readings have
  stopped being current. MySOLEM scales every reading itself, which is how an
  anemometer whose conversion curve is JavaScript still arrives in km/h.
- A **turbine** flow meter (an LR-IP-ECO's) keeps no running total: it reports
  the flow, once a minute while water runs, and a `0` when it stops. So its
  *water used today* adds up the day's readings, as MySOLEM's own charts do,
  and starts again at midnight (Home Assistant's time zone). Restarting Home
  Assistant does not lose or double-count anything, as the day is re-added
  from MySOLEM on every poll. A reading that reaches MySOLEM after midnight but
  belongs to the minute before is missed from the previous day. For a running
  total that never resets, point a
  [`utility_meter`](https://www.home-assistant.io/integrations/utility_meter/)
  without a `cycle` at it. *Flow rate* is the latest reading, so it lags the
  real flow by the few minutes MySOLEM takes to receive it.
- The *rain threshold* binary sensor is SOLEM's own flag, shown as-is and not
  re-derived. It is **not** a "watering is suspended" indicator: on a real
  LR-MS it stayed on for days after the OFF it triggered had expired, with the
  controllers back on and watering on schedule. What your controllers do when
  it fires is a MySOLEM setting (the *threshold_action* attribute); whether
  they are OFF right now, and for how many more days, shows on each
  controller's *Irrigation enabled* switch and *Rain delay* number. Use those
  in automations, and *last_threshold_alert* for when the gauge last fired.

## Reporting a problem

MySOLEM's API is private, undocumented, and returns different fields for
different hardware — and this integration is developed against exactly one
setup. So for anything hardware-specific, a **diagnostics file** is far more
useful than a description, and usually decides whether something is fixable at
all.

**Settings → Devices & Services → SOLEM Irrigation → ⋮ → Download
diagnostics**, then attach the file to your issue.

It contains, for every module on your account (including the ones the
integration ignores): the raw module record, **every** sensor input — not just
the ones that currently become entities — with what it reported over the last
24 hours, and the live state. If your issue is about a sensor, download it
shortly after that sensor has measured something (a watering run, a shower). Credentials,
serial numbers and your location are redacted automatically; module **names**
are kept, since they are what an issue refers to, so rename them in MySOLEM
first if any of yours is personal.

If a sensor you own is missing, debug logs also help: they list every module
with its input types.

```yaml
logger:
  default: info
  logs:
    custom_components.solem_irrigation: debug
```

## Credits

Architecture and patterns inspired by
[FunFR/ha-indygo-pool](https://github.com/FunFR/ha-indygo-pool) — Indygo pools
and SOLEM irrigation share the same cloud backend (Indygo is *"Indygo by
SOLEM"*).

## Contributing

Bug reports and pull requests are welcome on the
[issue tracker](https://github.com/antitoine/ha-solem-irrigation/issues).
See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup (tests, linting,
Docker) and [CHANGELOG.md](CHANGELOG.md) for release history.

## Support

If this integration is useful to you, you can support its development:

<a href="https://buymeacoffee.com/antitoine" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="50"></a>
