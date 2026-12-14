import csv
import json
from dataclasses import fields
from decimal import Decimal
from pathlib import Path

from monitor.models import RULE_CLASSES, Observation, Rule
from monitor.validation import (
    InputError,
    check_integer,
    check_json_number,
    check_text,
    parse_date,
    parse_number,
)

COLUMNS = ("date", "endpoint", "p95_ms", "error_rate")
INTEGER_MINIMUMS = {"window_days": 1, "consecutive_days": 1, "cooldown_days": 0}
NUMBER_MAXIMUMS = {"max_avg_error_rate": 1}


def load_telemetry(path: Path) -> list[Observation]:
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            return _read_rows(csv.reader(handle, strict=True), path)
    except OSError as error:
        raise InputError(f"cannot read {path}: {error.strerror}") from None
    except UnicodeDecodeError:
        raise InputError(f"{path}: file is not valid UTF-8") from None


def _read_rows(reader, path: Path) -> list[Observation]:
    observations = []
    seen = {}
    header = None
    try:
        for row in reader:
            if not row or (len(row) == 1 and not row[0].strip()):
                continue
            where = f"{path} line {reader.line_num}"
            if header is None:
                header = _check_header([cell.strip() for cell in row], where)
                continue
            if len(row) != len(header):
                raise InputError(f"{where}: expected {len(header)} fields, found {len(row)}")
            record = dict(zip(header, row))
            for name in COLUMNS:
                if not record[name].strip():
                    raise InputError(f"{where}: missing value for {name}")
            observation = Observation(
                parse_date(record["date"].strip(), where),
                check_text(record["endpoint"], "endpoint", where),
                parse_number(record["p95_ms"].strip(), "p95_ms", where),
                parse_number(record["error_rate"].strip(), "error_rate", where, maximum=1),
            )
            key = (observation.endpoint, observation.date)
            if key in seen:
                raise InputError(
                    f"{where}: duplicate row for {key[0]} on {key[1]} "
                    f"(first seen on line {seen[key]})"
                )
            seen[key] = reader.line_num
            observations.append(observation)
    except csv.Error as error:
        raise InputError(f"{path} line {reader.line_num}: malformed CSV: {error}") from None
    if header is None:
        raise InputError(f"{path}: file is empty, a header row is required")
    return observations


def _check_header(header: list[str], where: str) -> list[str]:
    missing = [name for name in COLUMNS if name not in header]
    if missing:
        raise InputError(f"{where}: missing required column(s): {', '.join(missing)}")
    if len(set(header)) != len(header):
        raise InputError(f"{where}: duplicate column names")
    return header


def _unique_keys(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(name: str):
    raise InputError(f"{name} is not allowed")


def load_rules(path: Path) -> list[Rule]:
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(
                handle,
                parse_float=Decimal,
                parse_constant=_reject_constant,
                object_pairs_hook=_unique_keys,
            )
    except OSError as error:
        raise InputError(f"cannot read {path}: {error.strerror}") from None
    except UnicodeDecodeError:
        raise InputError(f"{path}: file is not valid UTF-8") from None
    except InputError as error:
        raise InputError(f"{path}: {error}") from None
    except (ValueError, ArithmeticError, RecursionError) as error:
        raise InputError(f"{path}: invalid JSON: {error}") from None
    if not isinstance(data, list):
        raise InputError(f"{path}: the top level must be a JSON array of rules")

    rules = []
    ids = set()
    for number, item in enumerate(data, start=1):
        rule = _build_rule(item, f"{path} rule #{number}")
        if rule.id in ids:
            raise InputError(f"{path} rule #{number}: duplicate rule id {rule.id!r}")
        ids.add(rule.id)
        rules.append(rule)
    return rules


def _build_rule(item: object, where: str) -> Rule:
    if not isinstance(item, dict):
        raise InputError(f"{where}: each rule must be a JSON object")
    kind = item.get("type")
    if not isinstance(kind, str) or kind not in RULE_CLASSES:
        raise InputError(f"{where}: missing or unknown rule type {kind!r}")
    rule_class = RULE_CLASSES[kind]

    values = {}
    for field in fields(rule_class):
        name = field.name
        if name not in item:
            raise InputError(f"{where}: missing required field {name!r}")
        value = item[name]
        if name in ("id", "endpoint"):
            values[name] = check_text(value, name, where)
        elif name in INTEGER_MINIMUMS:
            values[name] = check_integer(value, name, where, INTEGER_MINIMUMS[name])
        else:
            values[name] = check_json_number(value, name, where, NUMBER_MAXIMUMS.get(name))
    return rule_class(**values)
