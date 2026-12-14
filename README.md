# HeatGuard CLI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-brightgreen.svg)](.github/workflows/ci.yml)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-success.svg)](pyproject.toml)

Offline heat-stress safety guidance for outdoor workers and students in
extreme heat. Give HeatGuard a temperature and humidity; it tells you the
heat index, the risk category, how long to work before resting, and how
much to drink — with no network, no account, and no dependencies.

> **Safety disclaimer:** HeatGuard provides general guidance only. It is
> **not medical advice** and does not replace an employer's heat-illness
> prevention plan, a school's safety policy, or professional medical
> judgment. Heat illness can develop quickly and affects people
> differently. When in doubt, stop, move to shade or a cool place, and
> seek medical help. See [Emergency symptoms](#emergency-symptoms).

## The problem

Heatwaves are getting hotter and longer, and the people most exposed —
construction and farm workers, delivery riders, athletes, students in
outdoor classes — often have no quick way to judge whether conditions are
merely uncomfortable or genuinely dangerous. Air temperature alone is
misleading: at 35 °C with 60% humidity, the body experiences something
closer to 45 °C, because humid air slows sweat evaporation.

HeatGuard turns two numbers anyone can get from a cheap thermometer /
hygrometer (or a weather report) into concrete, conservative guidance:
work/rest minutes per hour and hydration per hour, adjusted for how hard
you are working and whether you are acclimatized to the heat. It runs
fully offline, so it works on a site, in a field, or anywhere with no
signal.

## Features

- **Heat index** using the NOAA Rothfusz regression, including NOAA's
  low-humidity and high-humidity adjustments.
- **Risk category** on the NOAA scale: Low, Caution, Extreme Caution,
  Danger, Extreme Danger.
- **Work/rest guidance** (minutes per hour) by activity level
  (`light` / `moderate` / `heavy`) and acclimatization — people who are
  not yet acclimatized get shorter work periods.
- **Hydration guidance** in ml per hour, capped at about 1000 ml/hour,
  with electrolyte notes for prolonged heavy sweating.
- **Batch mode**: assess a whole CSV of readings (for example a day of
  hourly measurements), with invalid rows skipped and reported instead
  of aborting the run.
- **JSON output** for scripting (`--json` on both commands).
- **Zero dependencies**: Python 3.10+ standard library only. No network
  access, no telemetry, no file writes — output goes to stdout.
- **Input validation**: temperatures outside −20…60 °C and humidity
  outside 0–100% are rejected with a clear error.

## Quickstart

Install from source:

```bash
git clone https://github.com/akuntuyulbayu15-dev/heatguard-cli.git
cd heatguard-cli
python3 -m pip install .
```

Then:

```bash
heatguard assess --temp-c 35 --humidity 60 --activity moderate
```

No install? Run it straight from the source tree:

```bash
PYTHONPATH=src python3 -m heatguard assess --temp-c 35 --humidity 60
```

## Usage

### Assess one set of conditions

```bash
heatguard assess --temp-c 35 --humidity 60 --activity moderate
```

Output:

```text
HeatGuard assessment
====================
Air temperature : 35.0 C (95.0 F)
Humidity        : 60%
Activity        : moderate
Acclimatized    : yes
Heat index      : 45.1 C (113.1 F)
Risk category   : Danger
                  Heat cramps and heat exhaustion are likely; heat stroke is possible with prolonged exposure and activity.

Work / rest guidance (per hour)
  Work          : 25 minutes
  Rest in shade : 35 minutes
  Hydration     : about 1000 ml of fluid per hour

Notes
  - Keep exertion short, rest in shade or a cool place, and watch each other for symptoms.
  - Drink small amounts often; do not wait until you are very thirsty. Do not drink more than about 1000 ml per hour.
  - If sweating heavily for more than about two hours, include electrolytes (for example a sports drink or salty snack) as well as water.
  - Wear light, loose clothing, use shade, and never work alone in extreme heat without someone able to check on you.

Emergency symptoms - act immediately if you see:
  - confusion or slurred speech
  - fainting or loss of consciousness
  - seizures
  - hot, red skin that may be dry or damp
  - rapid, strong pulse
  - nausea or vomiting
  - chest pain or difficulty breathing
  - body temperature that feels very high

If any emergency symptom is present, call your local emergency number immediately, move the person to a cool place, and cool them rapidly (for example with wet cloths or a cool bath) while waiting for help. Do not give fluids to someone who is confused, vomiting, or unconscious.

Guidance only - not medical advice. Heat illness can develop quickly and affects people differently. When in doubt, stop, move to shade or a cool place, and seek medical help.
```

Options:

| Option | Meaning |
| --- | --- |
| `--temp-c` | Air temperature in Celsius (required, −20…60) |
| `--humidity` | Relative humidity in percent (required, 0–100) |
| `--activity` | `light`, `moderate` (default), or `heavy` |
| `--acclimatized` / `--no-acclimatized` | Whether the person is used to working in the heat (default: acclimatized). Not acclimatized → shorter work periods. |
| `--json` | Print the result as JSON |

JSON example:

```bash
heatguard assess --temp-c 30 --humidity 70 --activity heavy --no-acclimatized --json
```

```json
{
  "temp_c": 30.0,
  "temp_f": 86.0,
  "humidity": 70.0,
  "activity": "heavy",
  "acclimatized": false,
  "heat_index_c": 35.0,
  "heat_index_f": 95.1,
  "category": "extreme_caution",
  "category_label": "Extreme Caution",
  "work_minutes_per_hour": 20,
  "rest_minutes_per_hour": 40,
  "hydration_ml_per_hour": 1000
}
```

(The real JSON also includes notes, the disclaimer, and emergency
symptoms/action fields.)

### Assess a CSV of readings

```bash
heatguard batch examples/readings.csv
```

Output:

```text
HeatGuard batch summary
=======================
1. 28.0 C, 65% RH, light, acclimatized=yes -> heat index 30.0 C (86.1 F), Caution, work 50 min / rest 10 min per hour, hydration ~500 ml/hour
2. 30.0 C, 70% RH, moderate, acclimatized=yes -> heat index 35.0 C (95.1 F), Extreme Caution, work 40 min / rest 20 min per hour, hydration ~900 ml/hour
3. 32.0 C, 75% RH, moderate, acclimatized=no -> heat index 42.3 C (108.2 F), Danger, work 15 min / rest 45 min per hour, hydration ~1000 ml/hour
4. 35.0 C, 60% RH, heavy, acclimatized=yes -> heat index 45.1 C (113.1 F), Danger, work 15 min / rest 45 min per hour, hydration ~1000 ml/hour
5. 38.0 C, 45% RH, heavy, acclimatized=no -> heat index 45.9 C (114.5 F), Danger, work 5 min / rest 55 min per hour, hydration ~1000 ml/hour

Rows processed : 5
Rows skipped   : 0
Categories     : caution=1, danger=3, extreme_caution=1
Highest heat index: 45.9 C (114.5 F), category danger

Guidance only - not medical advice. ...
```

CSV format — `temp_c` and `humidity` are required; `activity` and
`acclimatized` are optional (defaults: `moderate`, `true`).
`acclimatized` accepts `true/false`, `yes/no`, or `1/0`:

```csv
temp_c,humidity,activity,acclimatized
28,65,light,true
30,70,moderate,true
32,75,moderate,false
```

Invalid rows (bad numbers, out-of-range values, unknown activity) are
skipped and listed with their line number; valid rows are still
processed. `heatguard batch --json readings.csv` prints the full
summary, per-row results, and errors as JSON.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success (batch: at least one row processed) |
| `1` | Batch ran but every row was invalid |
| `2` | Invalid arguments or unreadable input file |

## How it works

The heat index is computed with the formulation published by the NOAA
Weather Prediction Center ("The Heat Index Equation",
<https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml>):

1. A simple approximation is computed first. If its average with the air
   temperature is below 80 °F, that average is the heat index.
2. Otherwise the Rothfusz (1990) regression is used — a polynomial in
   temperature (°F) and relative humidity fitted to Steadman's apparent
   temperature values.
3. NOAA's adjustments are then applied: a subtraction for very low
   humidity (< 13%) at high temperatures, and an addition for very high
   humidity (> 85%) between 80–87 °F.

Risk categories follow the NOAA bands by heat index in °F: below 80 Low,
80–90 Caution, 90–103 Extreme Caution, 103–124 Danger, 125 and above
Extreme Danger.

Work/rest and hydration guidance is conservative general guidance in the
spirit of OSHA/NIOSH heat-illness prevention material, simplified into a
table by risk category × activity level, with shorter work periods for
people who are not acclimatized. It is a starting point for planning,
not a substitute for a workplace heat plan. Note that the heat index
assumes shade and light wind; direct sun can add up to about 8 °C
(15 °F) to the apparent temperature, and heavy protective clothing
increases risk further — treat those situations as at least one category
more severe.

## Emergency symptoms

Call your local emergency number immediately if someone in the heat
shows any of: confusion or slurred speech, fainting, seizures, hot red
skin (dry or damp), a rapid strong pulse, nausea or vomiting, chest
pain or difficulty breathing, or a body temperature that feels very
high. Move them to a cool place and cool them rapidly (wet cloths, a
cool bath) while waiting for help. Do not give fluids to someone who is
confused, vomiting, or unconscious.

## Development

```bash
git clone https://github.com/akuntuyulbayu15-dev/heatguard-cli.git
cd heatguard-cli
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

There are no dependencies to install for development or testing.

## Roadmap

- [ ] Optional WBGT (wet-bulb globe temperature) estimation for users
      with a wet-bulb measurement.
- [ ] `--sun` / `--ppe` modifiers that raise the effective category for
      direct sun and protective clothing.
- [ ] Localized output (Bahasa Indonesia first).
- [ ] A printable one-page work/rest chart generated from the same
      tables the CLI uses.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md)
and our [Code of Conduct](CODE_OF_CONDUCT.md) first. For security
issues, see [SECURITY.md](SECURITY.md) — please do not open a public
issue for a vulnerability.

## License

[MIT](LICENSE) © 2026 Bayu Fathan Ilmi
