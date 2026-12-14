"""Command-line interface for HeatGuard.

Subcommands:
  assess   Assess one set of conditions.
  batch    Assess many readings from a CSV file and print a summary.

Output goes to stdout only; the tool never writes files. The only file
it reads is the CSV path the user explicitly passes to ``batch``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from .core import (
    ACTIVITIES,
    DISCLAIMER,
    EMERGENCY_ACTION,
    EMERGENCY_SYMPTOMS,
    Assessment,
    assess,
)

_TRUE_VALUES = {"true", "yes", "y", "1"}
_FALSE_VALUES = {"false", "no", "n", "0"}


def _format_assessment(result: Assessment) -> str:
    lines = [
        "HeatGuard assessment",
        "====================",
        f"Air temperature : {result.temp_c:.1f} C ({result.temp_f:.1f} F)",
        f"Humidity        : {result.humidity:.0f}%",
        f"Activity        : {result.activity}",
        f"Acclimatized    : {'yes' if result.acclimatized else 'no'}",
        f"Heat index      : {result.heat_index_c:.1f} C "
        f"({result.heat_index_f:.1f} F)",
        f"Risk category   : {result.category_label}",
        f"                  {result.category_description}",
        "",
        "Work / rest guidance (per hour)",
        f"  Work          : {result.work_minutes_per_hour} minutes",
        f"  Rest in shade : {result.rest_minutes_per_hour} minutes",
        f"  Hydration     : about {result.hydration_ml_per_hour} ml of fluid "
        "per hour",
        "",
        "Notes",
    ]
    lines.extend(f"  - {note}" for note in result.notes)
    lines.extend(
        [
            "",
            "Emergency symptoms - act immediately if you see:",
        ]
    )
    lines.extend(f"  - {symptom}" for symptom in EMERGENCY_SYMPTOMS)
    lines.extend(["", EMERGENCY_ACTION, "", DISCLAIMER])
    return "\n".join(lines)


def _parse_bool(value: str) -> bool:
    lowered = value.strip().lower()
    if lowered in _TRUE_VALUES:
        return True
    if lowered in _FALSE_VALUES:
        return False
    raise ValueError(
        f"acclimatized must be true/false, yes/no, or 1/0, got {value!r}"
    )


def _assess_row(row: dict, line_number: int) -> Assessment:
    """Validate and assess one CSV row; raise ValueError with context."""
    try:
        temp_raw = (row.get("temp_c") or "").strip()
        humidity_raw = (row.get("humidity") or "").strip()
        if not temp_raw:
            raise ValueError("missing temp_c")
        if not humidity_raw:
            raise ValueError("missing humidity")
        temp_c = float(temp_raw)
        humidity = float(humidity_raw)
    except ValueError as exc:
        raise ValueError(f"line {line_number}: {exc}") from exc

    activity = (row.get("activity") or "moderate").strip().lower() or "moderate"
    acclimatized_raw = (row.get("acclimatized") or "").strip()
    try:
        acclimatized = _parse_bool(acclimatized_raw) if acclimatized_raw else True
        return assess(temp_c, humidity, activity, acclimatized)
    except ValueError as exc:
        raise ValueError(f"line {line_number}: {exc}") from exc


def run_batch(path: str) -> dict:
    """Read a CSV of readings and return a summary dict.

    Expected columns: temp_c, humidity, and optionally activity and
    acclimatized. Invalid rows are skipped and reported in ``errors``;
    they never abort the whole batch. Raises OSError if the file
    cannot be read and ValueError if required columns are missing.
    """
    results: list[Assessment] = []
    errors: list[str] = []

    # utf-8-sig tolerates a BOM from spreadsheet exports.
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or has no header row")
        fieldnames = {(name or "").strip().lower() for name in reader.fieldnames}
        missing = {"temp_c", "humidity"} - fieldnames
        if missing:
            raise ValueError(
                "CSV is missing required column(s): " + ", ".join(sorted(missing))
            )
        # Normalize keys so 'Temp_C' etc. also work.
        for line_number, raw_row in enumerate(reader, start=2):
            row = {
                (key or "").strip().lower(): value
                for key, value in raw_row.items()
                if key is not None
            }
            if not any((value or "").strip() for value in row.values()):
                continue  # skip blank lines silently
            try:
                results.append(_assess_row(row, line_number))
            except ValueError as exc:
                errors.append(str(exc))

    counts = Counter(result.category for result in results)
    highest = max(results, key=lambda r: r.heat_index_f, default=None)
    return {
        "rows_processed": len(results),
        "rows_skipped": len(errors),
        "category_counts": dict(sorted(counts.items())),
        "highest_heat_index_c": (
            round(highest.heat_index_c, 1) if highest is not None else None
        ),
        "highest_heat_index_f": (
            round(highest.heat_index_f, 1) if highest is not None else None
        ),
        "highest_category": highest.category if highest is not None else None,
        "results": [result.to_dict() for result in results],
        "errors": errors,
        "disclaimer": DISCLAIMER,
    }


def _format_batch(summary: dict) -> str:
    lines = ["HeatGuard batch summary", "======================="]
    for index, result in enumerate(summary["results"], start=1):
        lines.append(
            f"{index}. {result['temp_c']:.1f} C, {result['humidity']:.0f}% RH, "
            f"{result['activity']}, "
            f"acclimatized={'yes' if result['acclimatized'] else 'no'} -> "
            f"heat index {result['heat_index_c']:.1f} C "
            f"({result['heat_index_f']:.1f} F), {result['category_label']}, "
            f"work {result['work_minutes_per_hour']} min / "
            f"rest {result['rest_minutes_per_hour']} min per hour, "
            f"hydration ~{result['hydration_ml_per_hour']} ml/hour"
        )
    lines.extend(
        [
            "",
            f"Rows processed : {summary['rows_processed']}",
            f"Rows skipped   : {summary['rows_skipped']}",
        ]
    )
    if summary["category_counts"]:
        counts = ", ".join(
            f"{key}={value}" for key, value in summary["category_counts"].items()
        )
        lines.append(f"Categories     : {counts}")
    if summary["highest_heat_index_c"] is not None:
        lines.append(
            f"Highest heat index: {summary['highest_heat_index_c']:.1f} C "
            f"({summary['highest_heat_index_f']:.1f} F), "
            f"category {summary['highest_category']}"
        )
    if summary["errors"]:
        lines.extend(["", "Skipped rows:"])
        lines.extend(f"  - {error}" for error in summary["errors"])
    lines.extend(["", DISCLAIMER])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="heatguard",
        description=(
            "Offline heat-stress safety guidance for outdoor workers "
            "and students. Guidance only - not medical advice."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"heatguard {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    assess_parser = subparsers.add_parser(
        "assess", help="Assess one set of conditions"
    )
    assess_parser.add_argument(
        "--temp-c", type=float, required=True, help="Air temperature in Celsius"
    )
    assess_parser.add_argument(
        "--humidity",
        type=float,
        required=True,
        help="Relative humidity in percent (0-100)",
    )
    assess_parser.add_argument(
        "--activity",
        choices=ACTIVITIES,
        default="moderate",
        help="Activity level (default: moderate)",
    )
    assess_parser.add_argument(
        "--acclimatized",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Whether the person is acclimatized to the heat "
        "(use --no-acclimatized if not; default: acclimatized)",
    )
    assess_parser.add_argument(
        "--json", action="store_true", help="Print the result as JSON"
    )

    batch_parser = subparsers.add_parser(
        "batch", help="Assess readings from a CSV file"
    )
    batch_parser.add_argument(
        "csv_path",
        help="Path to a CSV with temp_c,humidity[,activity,acclimatized] columns",
    )
    batch_parser.add_argument(
        "--json", action="store_true", help="Print the summary as JSON"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "assess":
            result = assess(
                temp_c=args.temp_c,
                humidity=args.humidity,
                activity=args.activity,
                acclimatized=args.acclimatized,
            )
            if args.json:
                print(json.dumps(result.to_dict(), indent=2))
            else:
                print(_format_assessment(result))
            return 0

        if args.command == "batch":
            summary = run_batch(args.csv_path)
            if args.json:
                print(json.dumps(summary, indent=2))
            else:
                print(_format_batch(summary))
            # Non-zero only when nothing at all could be processed, so
            # scripts can tell "all rows bad" from "some rows bad".
            return 0 if summary["rows_processed"] > 0 else 1
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    parser.error(f"unknown command {args.command!r}")  # pragma: no cover
    return 2  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
