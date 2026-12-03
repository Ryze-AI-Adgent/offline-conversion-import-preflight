"""Check a local GCLID conversion batch against explicit reference CSVs."""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

GCLID = "Google Click ID"
ACTION = "Conversion Name"
EVENT_TIME = "Conversion Time"
VALUE = "Conversion Value"
CURRENCY = "Conversion Currency"
OFFSET = r"[+-](?:[01][0-9]|2[0-3])[0-5][0-9]"
LOCAL_TIME = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}"


class FileProblem(ValueError):
    """The batch or a reference file cannot be interpreted."""


class RowProblem(ValueError):
    """An individual event has a stable error code."""


def parse_time(value):
    if re.fullmatch(LOCAL_TIME, value):
        raise RowProblem("MISSING_TIMEZONE")
    if not re.fullmatch(LOCAL_TIME + OFFSET, value):
        raise RowProblem("INVALID_TIMESTAMP")
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S%z").astimezone(timezone.utc)
    except (ValueError, OverflowError) as error:
        raise RowProblem("INVALID_TIMESTAMP") from error


def records(path, required, optional=(), parameter_row=False):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        consumed_lines = 0
        if parameter_row:
            preamble = stream.readline().rstrip("\r\n")
            pattern = "Parameters:TimeZone=" + OFFSET + r'(?:,(?:"")?)*'
            if not re.fullmatch(pattern, preamble):
                raise FileProblem("line 1 requires unquoted Parameters:TimeZone=±HHMM and empty trailing fields")
            consumed_lines = 1
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        missing = [field for field in required if field not in header]
        if missing:
            raise FileProblem("missing column(s): " + ", ".join(missing))
        if len(set(header)) != len(header) or set(header) - set(required + optional):
            raise FileProblem("duplicate or unsupported column")
        while True:
            line = consumed_lines + reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if row:
                yield line, dict(zip(header, row)) if len(row) == len(header) else None


def load_references(action_path, click_path):
    actions = set()
    for line, row in records(action_path, (ACTION,)):
        if not row or not row[ACTION].strip() or row[ACTION] in actions:
            raise FileProblem(f"actions line {line}: empty, malformed or repeated action")
        actions.add(row[ACTION])
    clicks = {}
    for line, row in records(click_path, (GCLID, "Click Time")):
        if not row or not row[GCLID].strip() or row[GCLID] in clicks:
            raise FileProblem(f"clicks line {line}: empty, malformed or repeated click ID")
        try:
            clicks[row[GCLID]] = parse_time(row["Click Time"])
        except RowProblem as error:
            raise FileProblem(f"clicks line {line}: {error}") from error
    if not actions or not clicks:
        raise FileProblem("both reference files must contain records")
    return actions, clicks


def check_event(row, actions, clicks, seen):
    if row is None:
        raise RowProblem("INVALID_COLUMN_COUNT")
    click_id, action = row[GCLID], row[ACTION]
    if not click_id.strip() or not action.strip():
        raise RowProblem("MISSING_REQUIRED_VALUE")
    if action not in actions:
        raise RowProblem("UNKNOWN_ACTION")
    if click_id not in clicks:
        raise RowProblem("UNKNOWN_CLICK")
    converted = parse_time(row[EVENT_TIME])
    if converted < clicks[click_id]:
        raise RowProblem("CONVERSION_BEFORE_CLICK")
    if converted == clicks[click_id]:
        raise RowProblem("CONVERSION_AT_CLICK")
    value = row.get(VALUE, "")
    if value and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise RowProblem("INVALID_CONVERSION_VALUE")
    currency = row.get(CURRENCY, "")
    if currency and not re.fullmatch(r"[A-Z]{3}", currency):
        raise RowProblem("INVALID_CURRENCY_FORMAT")
    key = click_id, action, converted
    if key in seen:
        raise RowProblem("DUPLICATE_CONVERSION")
    seen.add(key)


def preflight(events, action_path, click_path):
    actions, clicks = load_references(action_path, click_path)
    seen = set()
    report = []
    for line, row in records(events, (GCLID, ACTION, EVENT_TIME), (VALUE, CURRENCY), True):
        try:
            check_event(row, actions, clicks, seen)
            code = "READY"
        except RowProblem as error:
            code = str(error)
        report.append({"line": line, "code": code})
    if not report:
        raise FileProblem("event CSV has no records")
    return {"ready": len(seen), "rejected": len(report) - len(seen), "rows": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actions", required=True, type=Path)
    parser.add_argument("--clicks", required=True, type=Path)
    parser.add_argument("events", type=Path)
    args = parser.parse_args()
    try:
        report = preflight(args.events, args.actions, args.clicks)
    except (OSError, UnicodeError, csv.Error, FileProblem) as error:
        print(f"Preflight input error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 2 if report["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
