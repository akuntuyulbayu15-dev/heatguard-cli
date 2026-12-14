# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-14

### Added

- `heatguard assess` command: heat index (NOAA Rothfusz regression with
  low/high humidity adjustments), NOAA risk category, and work/rest +
  hydration guidance by activity level and acclimatization.
- `heatguard batch` command: assess readings from a CSV file, with
  per-row validation, skipped-row reporting, and a summary.
- `--json` output for both commands.
- Medical disclaimer and emergency-symptom guidance in every output.
- Zero runtime dependencies (Python standard library only), Python 3.10+.
- Test suite (`unittest`), CI workflow, and contribution templates.

[Unreleased]: https://github.com/
[0.1.0]: https://github.com/
