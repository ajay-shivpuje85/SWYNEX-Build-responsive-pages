#!/usr/bin/env python3
"""Validate the working service CSV and build the website's local JSON data."""

import argparse
import csv
import json
import math
import os
import re
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FIELDS = ("service_id", "name", "duration_min", "price", "available_slot")
TIME_PATTERN = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d\Z")


class DataError(ValueError):
    """Raised when source data cannot safely be used by the website."""


def _number_for_json(value):
    if value == value.to_integral_value():
        return int(value)
    converted = float(value)
    if not math.isfinite(converted):
        raise DataError("price is outside the supported numeric range")
    return converted


def read_services(path):
    if not path.is_file():
        raise DataError(f"input file not found: {path}")
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            if reader.fieldnames is None:
                raise DataError("input CSV is empty or has no header")
            headers = reader.fieldnames
            if len(headers) != len(set(headers)):
                raise DataError("CSV header contains duplicate columns")
            if set(headers) != set(FIELDS):
                missing = sorted(set(FIELDS) - set(headers))
                extra = sorted(set(headers) - set(FIELDS))
                details = []
                if missing:
                    details.append("missing columns: " + ", ".join(missing))
                if extra:
                    details.append("unexpected columns: " + ", ".join(extra))
                raise DataError("invalid CSV header (" + "; ".join(details) + ")")

            services = []
            seen_ids = set()
            for row in reader:
                line = reader.line_num
                if row.get(None) is not None or any(row.get(field) is None for field in FIELDS):
                    raise DataError(f"line {line}: malformed row has an incorrect number of fields")
                values = {field: row[field].strip() for field in FIELDS}
                blank = [field for field, value in values.items() if not value]
                if blank:
                    raise DataError(f"line {line}: blank required field(s): {', '.join(blank)}")
                service_id = values["service_id"]
                if service_id in seen_ids:
                    raise DataError(f"line {line}: duplicate service_id {service_id!r}")
                seen_ids.add(service_id)

                duration_text = values["duration_min"]
                if not re.fullmatch(r"[+-]?\d+", duration_text):
                    raise DataError(f"line {line}: duration_min must be a whole number of minutes")
                duration = int(duration_text)
                if duration <= 0:
                    raise DataError(f"line {line}: duration_min must be greater than zero")

                try:
                    price_decimal = Decimal(values["price"])
                except InvalidOperation as error:
                    raise DataError(f"line {line}: price must be a valid nonnegative number") from error
                if not price_decimal.is_finite() or price_decimal < 0:
                    raise DataError(f"line {line}: price must be a valid nonnegative number")
                if not math.isfinite(float(price_decimal)):
                    raise DataError(f"line {line}: price is outside the supported numeric range")

                slot = values["available_slot"]
                if not TIME_PATTERN.fullmatch(slot):
                    raise DataError(f"line {line}: available_slot must be a valid 24-hour HH:MM time")

                services.append(
                    {
                        "service_id": service_id,
                        "name": values["name"],
                        "duration_min": duration,
                        "price": _number_for_json(price_decimal),
                        "available_slot": slot,
                    }
                )
            if not services:
                raise DataError("input CSV has a header but no service rows")
            return services
    except UnicodeDecodeError as error:
        raise DataError(f"input file is not valid UTF-8: {path}") from error
    except csv.Error as error:
        raise DataError(f"malformed CSV: {error}") from error


def verify_mock(services, path):
    if not path.is_file():
        raise DataError(f"comparison JSON not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as source:
            expected = json.load(source)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DataError(f"comparison JSON is invalid: {error}") from error
    if not isinstance(expected, list):
        raise DataError("comparison JSON must contain a list of service records")
    if len(services) != len(expected):
        raise DataError(
            f"row count mismatch: CSV has {len(services)} rows; comparison JSON has {len(expected)}"
        )
    for index, (actual, reference) in enumerate(zip(services, expected), start=1):
        if not isinstance(reference, dict) or set(reference) != set(FIELDS):
            raise DataError(f"comparison JSON row {index} does not have the required fields")
        for field in FIELDS:
            value = reference[field]
            if field in ("duration_min", "price"):
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise DataError(f"comparison JSON row {index} has a nonnumeric {field}")
                if actual[field] != value:
                    raise DataError(
                        f"comparison mismatch at row {index}, field {field}: "
                        f"CSV={actual[field]!r}, JSON={value!r}"
                    )
            elif not isinstance(value, str) or actual[field] != value:
                raise DataError(
                    f"comparison mismatch at row {index}, field {field}: "
                    f"CSV={actual[field]!r}, JSON={value!r}"
                )


def write_json(services, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=output_path.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(services, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        os.replace(temporary_path, output_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "working" / "practice-data.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "services.json")
    parser.add_argument("--mock", type=Path, default=ROOT / "original" / "mock-input.json")
    args = parser.parse_args(argv)
    input_path = args.input.resolve()
    output_path = args.output.resolve()
    mock_path = args.mock.resolve()
    if output_path in (input_path, mock_path):
        parser.error("output must not overwrite the CSV input or comparison JSON")
    try:
        services = read_services(input_path)
        verify_mock(services, mock_path)
        write_json(services, output_path)
    except (DataError, OSError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    print(f"Built {len(services)} services: {output_path}")
    print(f"Verified every CSV row and field against {mock_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
