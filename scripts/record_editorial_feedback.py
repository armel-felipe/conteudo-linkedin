from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import yaml


INPUT_FIELDS = {"recorded_on", "mode", "categories", "general_rule"}
RECORD_FIELDS = INPUT_FIELDS | {"record_id"}
MODES = {"author_material", "topic_batch"}
CATEGORIES = {
    "missing_context",
    "weak_source",
    "overcompression",
    "structure_drift",
    "voice_generic",
    "causal_gap",
    "unsupported_inference",
    "repetition",
    "other",
}
FORBIDDEN_GENERAL_RULE = re.compile(
    r"https?://|www\.|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\w)@[A-Za-z0-9_]+|[\"“”„«»]",
    re.IGNORECASE,
)


def validate_record(record: object) -> dict:
    if not isinstance(record, dict) or set(record) != INPUT_FIELDS:
        raise ValueError("record fields must match the content-free feedback schema")
    try:
        date.fromisoformat(record["recorded_on"])
    except (TypeError, ValueError) as error:
        raise ValueError("recorded_on must be an ISO date") from error
    if not isinstance(record["mode"], str) or record["mode"] not in MODES:
        raise ValueError("mode must be author_material or topic_batch")
    categories = record["categories"]
    if (
        not isinstance(categories, list)
        or not categories
        or any(not isinstance(item, str) or item not in CATEGORIES for item in categories)
    ):
        raise ValueError("categories must be a non-empty unique list of allowed codes")
    if len(categories) != len(set(categories)):
        raise ValueError("categories must be a non-empty unique list of allowed codes")
    rule = record["general_rule"]
    if (
        not isinstance(rule, str)
        or not rule.strip()
        or len(rule) > 180
        or "\n" in rule
        or "\r" in rule
    ):
        raise ValueError("general_rule must be one concise line of at most 180 characters")
    if FORBIDDEN_GENERAL_RULE.search(rule):
        raise ValueError("general_rule must not contain quotes, URLs, or contact identifiers")
    return {
        "recorded_on": record["recorded_on"],
        "mode": record["mode"],
        "categories": list(categories),
        "general_rule": rule.strip(),
    }


def append_record(record: object, destination: Path, *, explicit_opt_in: bool) -> bool:
    if explicit_opt_in is not True:
        raise PermissionError("explicit author opt-in is required")
    normalized = validate_record(record)
    digest_payload = json.dumps(normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")
    record_id = "ef_" + hashlib.sha256(digest_payload).hexdigest()[:16]
    item = {"record_id": record_id, **normalized}

    destination = Path(destination)
    if destination.exists():
        existing = yaml.safe_load(destination.read_text(encoding="utf-8"))
        if (
            not isinstance(existing, dict)
            or set(existing) != {"schema_version", "records"}
            or existing.get("schema_version") != 1
            or not isinstance(existing.get("records"), list)
        ):
            raise ValueError("feedback audit has an invalid schema")
        records = existing["records"]
        for old in records:
            if not isinstance(old, dict) or set(old) != RECORD_FIELDS:
                raise ValueError("feedback audit contains a non-permitted record")
            old_normalized = validate_record({key: old[key] for key in INPUT_FIELDS})
            old_payload = json.dumps(old_normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")
            expected_id = "ef_" + hashlib.sha256(old_payload).hexdigest()[:16]
            if old.get("record_id") != expected_id:
                raise ValueError("feedback audit contains an invalid record id")
        if any(old.get("record_id") == record_id for old in records):
            return False
    else:
        records = []

    records.append(item)
    document = {"schema_version": 1, "records": records}
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            yaml.safe_dump(document, temporary, allow_unicode=True, sort_keys=False)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Append an explicitly authorized, content-free editorial feedback record."
    )
    parser.add_argument("--confirm-opt-in", action="store_true")
    args = parser.parse_args()
    if not args.confirm_opt_in:
        parser.error("--confirm-opt-in is required after explicit author consent")
    try:
        record = json.load(sys.stdin)
        destination = Path("research/audits/editorial-feedback.yaml")
        added = append_record(record, destination, explicit_opt_in=True)
    except (OSError, ValueError, PermissionError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print("record added" if added else "duplicate record ignored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
