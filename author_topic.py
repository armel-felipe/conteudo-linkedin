from __future__ import annotations

import argparse
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from diversity import DIMENSIONS, normalize_diversity, topic_distance
from novelty_gate import validate_novelty
from topic_history import TopicHistory, load_topic_history


ROOT = Path(__file__).resolve().parent
REQUEST_FIELDS = {
    "explicit_conversion",
    "draft_file",
    "evidence_brief_path",
    "title",
    "pillars",
    "central_question",
    "possible_thesis",
    "author_connection",
    "novelty",
    "diversity",
}
OPTIONAL_REQUEST_FIELDS = {"source_signal_id"}
ACTIVE_DIVERSITY_STATUSES = {
    "candidate",
    "ready_for_research",
    "researched",
    "drafted",
    "approved",
    "published",
    "archived",
}


def make_author_topic_id(title: str, conversion_date: date) -> str:
    """Build a stable topic ID from the title and author-local conversion date."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string")
    if not isinstance(conversion_date, date) or isinstance(conversion_date, datetime):
        raise ValueError("conversion_date must be a date")

    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_title.lower()).strip("_")
    if not slug:
        raise ValueError("title must contain at least one ASCII letter or number")
    return f"topic_author_{conversion_date:%Y%m%d}_{slug[:64].rstrip('_')}"


def _relative_file(value: object, *, root: Path, allowed_parent: tuple[str, str], field: str) -> tuple[str, Path]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty repository-relative path")
    raw = Path(value)
    if raw.is_absolute():
        raise ValueError(f"{field} must be repository-relative")
    resolved = (root / raw).resolve()
    try:
        relative = resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"{field} must stay inside repository root") from error
    if tuple(relative.parts[:2]) != allowed_parent or len(relative.parts) < 3:
        raise ValueError(f"{field} must be under {'/'.join(allowed_parent)}")
    if not resolved.is_file():
        raise ValueError(f"{field} does not exist: {relative.as_posix()}")
    return relative.as_posix(), resolved


def _normalize_request(request: object, *, root: Path) -> dict[str, Any]:
    if not isinstance(request, dict):
        raise ValueError("author-topic request must be a mapping")
    missing = REQUEST_FIELDS - set(request)
    extra = set(request) - REQUEST_FIELDS - OPTIONAL_REQUEST_FIELDS
    if missing:
        raise ValueError(f"author-topic request is missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"unexpected metadata fields: {', '.join(sorted(extra))}")
    if request["explicit_conversion"] is not True:
        raise PermissionError("explicit author conversion is required")

    normalized: dict[str, Any] = {}
    source_signal_id = request.get("source_signal_id")
    if source_signal_id is not None:
        if not isinstance(source_signal_id, str) or not source_signal_id.strip():
            raise ValueError("source_signal_id must be a non-empty string")
        source_signal_id = source_signal_id.strip()
        signal_found = False
        for signal_file in sorted((root / "research" / "signals").glob("signals_*.yaml")):
            signal_document = yaml.safe_load(signal_file.read_text(encoding="utf-8")) or {}
            signals = signal_document.get("signals", []) if isinstance(signal_document, dict) else []
            if isinstance(signals, list) and any(
                isinstance(signal, dict) and signal.get("id") == source_signal_id
                for signal in signals
            ):
                signal_found = True
                break
        if not signal_found:
            raise ValueError("source_signal_id does not match an existing signal")
        normalized["source_signal_id"] = source_signal_id

    normalized["draft_file"], _ = _relative_file(
        request["draft_file"],
        root=root,
        allowed_parent=("content", "drafts"),
        field="draft_file",
    )
    normalized["evidence_brief_path"], _ = _relative_file(
        request["evidence_brief_path"],
        root=root,
        allowed_parent=("research", "briefs"),
        field="evidence_brief_path",
    )

    for field in ("title", "central_question", "possible_thesis", "author_connection"):
        value = request[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
        normalized[field] = value.strip()

    pillars = request["pillars"]
    if (
        not isinstance(pillars, list)
        or not pillars
        or any(not isinstance(pillar, str) or not pillar.strip() for pillar in pillars)
    ):
        raise ValueError("pillars must be a non-empty list of non-empty strings")
    normalized["pillars"] = list(dict.fromkeys(pillar.strip() for pillar in pillars))

    novelty = request["novelty"]
    if not isinstance(novelty, dict):
        raise ValueError("novelty must be a mapping")
    if novelty.get("verdict") == "new" and not str(novelty.get("new_case") or "").strip():
        raise ValueError("new novelty verdict requires a concrete new_case")
    normalized["novelty"] = dict(novelty)

    diversity = request["diversity"]
    if not isinstance(diversity, dict):
        raise ValueError("diversity must be a mapping")
    normalized["diversity"] = normalize_diversity(diversity)
    return normalized


def _atomic_write_yaml(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            yaml.safe_dump(document, handle, allow_unicode=True, sort_keys=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def create_author_topic(
    request: dict,
    *,
    root: str | Path,
    topics_file: str | Path,
    recent_topics: list[dict],
    conversion_date: date,
    minimum_distance: float = 7.0,
    revalidate_blocked: bool = False,
) -> dict[str, Any]:
    """Persist an explicitly converted author draft as a gated topic record."""
    root_path = Path(root).resolve()
    normalized = _normalize_request(request, root=root_path)
    topic_id = make_author_topic_id(normalized["title"], conversion_date)
    draft_path = root_path / normalized["draft_file"]

    topic_file = Path(topics_file)
    if not topic_file.is_absolute():
        topic_file = root_path / topic_file
    topic_file = topic_file.resolve()
    try:
        relative_topics_file = topic_file.relative_to(root_path / "research" / "topics")
    except ValueError as error:
        raise ValueError("topics_file must be under research/topics") from error
    if not relative_topics_file.name.startswith("topics_") or topic_file.suffix not in {".yaml", ".yml"}:
        raise ValueError("topics_file must be named topics_*.yaml or topics_*.yml")

    topics_dir = root_path / "research" / "topics"
    stored_history = load_topic_history(topics_dir)
    all_topics = [record.topic for record in stored_history.records.values()]
    blocked_revalidation: dict[str, Any] | None = None
    for existing in all_topics:
        existing_draft = existing.get("draft_file")
        if existing_draft:
            existing_draft_prefix = tuple(Path(str(existing_draft)).parts[:2])
            allowed_parent = (
                existing_draft_prefix
                if existing_draft_prefix
                in {
                    ("content", "drafts"),
                    ("content", "published"),
                    ("content", "arquived"),
                }
                else ("content", "published")
            )
            existing_relative, _ = _relative_file(
                existing_draft,
                root=root_path,
                allowed_parent=allowed_parent,
                field=f"{existing['id']}.draft_file",
            )
            if existing_relative == normalized["draft_file"]:
                comparable = {
                    "id": topic_id,
                    "origin": "author_material",
                    "draft_file": normalized["draft_file"],
                    "title": normalized["title"],
                    "pillars": normalized["pillars"],
                    "central_question": normalized["central_question"],
                    "possible_thesis": normalized["possible_thesis"],
                    "author_connection": normalized["author_connection"],
                    "novelty": normalized["novelty"],
                    "diversity": normalized["diversity"],
                    "evidence_brief": normalized["evidence_brief_path"],
                    "source_signal_id": normalized.get("source_signal_id"),
                    "signals": (
                        [normalized["source_signal_id"]]
                        if normalized.get("source_signal_id")
                        else []
                    ),
                }
                if all(existing.get(key) == value for key, value in comparable.items()):
                    if existing.get("status") == "blocked":
                        if not revalidate_blocked:
                            return {
                                "result": "existing_blocked",
                                "topic_id": existing["id"],
                                "topic": existing,
                                "block_reasons": existing.get("block_reasons", []),
                            }
                        previous_reasons = existing.get("block_reasons")
                        allowed_prefix = "incomplete diversity comparison history:"
                        if (
                            not isinstance(previous_reasons, list)
                            or not previous_reasons
                            or any(
                                not isinstance(reason, str)
                                or not reason.startswith(allowed_prefix)
                                for reason in previous_reasons
                            )
                            or existing.get("gate_revalidation")
                        ):
                            raise ValueError(
                                "blocked author topic may be revalidated only once "
                                "when its sole blocker was incomplete diversity history"
                            )
                        blocked_revalidation = existing
                        continue
                    if revalidate_blocked:
                        raise ValueError(
                            "--revalidate-blocked requires the matching author topic to be blocked"
                        )
                    return {"result": "existing_identical", "topic_id": existing["id"], "topic": existing}
                raise ValueError(f"draft is already linked to a different topic: {existing['id']}")
        elif existing.get("id") == Path(normalized["draft_file"]).stem:
            raise ValueError("legacy topic already uses this draft filename stem")

        if existing.get("id") == topic_id:
            if existing.get("origin") == "author_material" and existing.get("draft_file") == normalized["draft_file"]:
                return {"result": "existing_identical", "topic_id": topic_id, "topic": existing}
            raise ValueError(f"topic id already exists: {topic_id}")

    if revalidate_blocked and blocked_revalidation is None:
        raise ValueError("--revalidate-blocked requires an existing blocked author topic")

    if isinstance(recent_topics, TopicHistory):
        history_issues = recent_topics.issues
        comparison_topics = [
            record.topic for record in recent_topics.records.values()
        ]
    else:
        history_issues = stored_history.issues
        comparison_topics = recent_topics
    recent = [
        topic for topic in comparison_topics
        if isinstance(topic, dict)
        and topic.get("id") != topic_id
        and topic.get("status") in ACTIVE_DIVERSITY_STATUSES
    ]
    block_reasons: list[str] = []
    for issue in history_issues:
        block_reasons.append(
            f"topic history {issue.kind}: {issue.message}"
        )
    if not recent:
        block_reasons.append("comparison history unavailable for novelty/diversity gates")
    else:
        incomplete_history = []
        for item in recent:
            normalized_history = normalize_diversity(item.get("diversity"))
            if any("unknown" in normalized_history[dimension] for dimension in DIMENSIONS):
                incomplete_history.append(str(item.get("id") or "unknown-topic"))
        if incomplete_history:
            block_reasons.append(
                "incomplete diversity comparison history: " + ", ".join(incomplete_history)
            )

    topic: dict[str, Any] = {
        "id": topic_id,
        "origin": "author_material",
        "title": normalized["title"],
        "pillars": normalized["pillars"],
        "signals": [normalized["source_signal_id"]] if normalized.get("source_signal_id") else [],
        "central_question": normalized["central_question"],
        "possible_thesis": normalized["possible_thesis"],
        "author_connection": normalized["author_connection"],
        "novelty": normalized["novelty"],
        "diversity": normalized["diversity"],
        "draft_file": normalized["draft_file"],
        "evidence_brief": normalized["evidence_brief_path"],
    }
    if normalized.get("source_signal_id"):
        topic["source_signal_id"] = normalized["source_signal_id"]

    published = {
        str(item["id"]): item
        for item in recent
        if item.get("status") in {"published", "archived"}
    }
    block_reasons.extend(
        f"novelty: {problem}" for problem in validate_novelty(topic, published)
    )
    incomplete_candidate = [
        dimension
        for dimension in DIMENSIONS
        if not topic["diversity"].get(dimension)
        or "unknown" in topic["diversity"][dimension]
    ]
    if incomplete_candidate:
        block_reasons.append(
            "incomplete diversity classification: " + ", ".join(incomplete_candidate)
        )
    if recent:
        diversity_score = topic_distance(topic, recent)
    else:
        diversity_score = {
            "distance_from_recent_topics": 0,
            "closest_topics": [],
            "overlap": [],
            "explanation": "Histórico insuficiente para calcular distância.",
        }
    distance = diversity_score["distance_from_recent_topics"]
    diversity_gate = {
        "decision": (
            "pass"
            if recent
            and distance >= minimum_distance
            and not incomplete_history
            and not incomplete_candidate
            and not history_issues
            else "reject"
        ),
        "minimum_distance": minimum_distance,
        "distance": distance,
        "history_issues": [
            {
                "kind": issue.kind,
                "topic_id": issue.topic_id,
                "message": issue.message,
                "sources": [str(source) for source in issue.sources],
            }
            for issue in history_issues
        ],
        **diversity_score,
    }
    topic["diversity_score"] = diversity_score
    topic["diversity_gate"] = diversity_gate
    if blocked_revalidation is not None:
        topic["gate_revalidation"] = {
            "revalidated_on": datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat(),
            "previous_block_reasons": blocked_revalidation.get("block_reasons", []),
        }
    if distance < minimum_distance:
        block_reasons.append("diversity distance below configured minimum")
    topic["status"] = "blocked" if block_reasons else "drafted"
    if block_reasons:
        topic["block_reasons"] = sorted(set(block_reasons))

    if topic_file.exists():
        document = yaml.safe_load(topic_file.read_text(encoding="utf-8")) or {}
        if not isinstance(document, dict):
            raise ValueError("topics file must contain a mapping")
    else:
        document = {"topics": []}
    entries = document.get("topics", [])
    if not isinstance(entries, list):
        raise ValueError("author-origin conversion requires topics to be a list")
    matching_indexes = [
        index for index, item in enumerate(entries)
        if isinstance(item, dict) and item.get("id") == topic_id
    ]
    if blocked_revalidation is not None:
        if len(matching_indexes) != 1:
            raise ValueError("blocked author topic is missing or duplicated in destination")
        index = matching_indexes[0]
        existing = entries[index]
        if (
            existing.get("status") != "blocked"
            or existing.get("origin") != "author_material"
            or existing.get("draft_file") != normalized["draft_file"]
        ):
            raise ValueError("destination no longer matches the blocked author topic")
        entries[index] = topic
        result_status = "revalidated" if topic["status"] == "drafted" else "revalidated_blocked"
        document["topics"] = entries
    else:
        if matching_indexes:
            raise ValueError(f"topic id already exists in destination: {topic_id}")
        document["topics"] = [*entries, topic]
        result_status = "blocked" if topic["status"] == "blocked" else "created"
    _atomic_write_yaml(topic_file, document)
    return {
        "result": result_status,
        "topic_id": topic_id,
        "topic": topic,
        "block_reasons": topic.get("block_reasons", []),
        "topics_file": str(topic_file),
        "draft_file": str(draft_path),
    }


def _load_recent_topics(topics_dir: Path) -> TopicHistory:
    """Load canonical current and archived topics plus any blocking history issues."""
    return load_topic_history(topics_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a gated author-origin topic.")
    parser.add_argument("--confirm-conversion", action="store_true")
    parser.add_argument("--revalidate-blocked", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--conversion-date")
    args = parser.parse_args(argv)
    if not args.confirm_conversion:
        parser.error("--confirm-conversion is required after explicit author intent")
    try:
        request = json.load(sys.stdin)
        root_path = args.root.resolve()
        conversion_date = (
            date.fromisoformat(args.conversion_date)
            if args.conversion_date
            else datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        )
        topics_dir = root_path / "research" / "topics"
        recent_topics = _load_recent_topics(topics_dir)
        topics_file = topics_dir / f"topics_{conversion_date:%Y-%m-%d}.yaml"
        config = yaml.safe_load((root_path / "config" / "scoring.yaml").read_text(encoding="utf-8")) or {}
        minimum_distance = float(config.get("diversity_gate", {}).get("minimum_distance", 7))
        result = create_author_topic(
            request,
            root=root_path,
            topics_file=topics_file,
            recent_topics=recent_topics,
            conversion_date=conversion_date,
            minimum_distance=minimum_distance,
            revalidate_blocked=args.revalidate_blocked,
        )
    except (OSError, ValueError, PermissionError, json.JSONDecodeError, TypeError) as error:
        parser.error(str(error))
    print(f"{result['result']}: {result['topic_id']}")
    if result.get("block_reasons"):
        print("blockers: " + "; ".join(result["block_reasons"]))
    return 0 if result["result"] in {"drafted", "created", "revalidated", "existing_identical"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
