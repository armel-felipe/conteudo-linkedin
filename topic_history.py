"""Canonical loader for current and archived editorial topic history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class TopicRecord:
    topic_id: str
    topic: dict[str, Any]
    source: Path


@dataclass(frozen=True)
class TopicHistoryIssue:
    kind: str
    message: str
    topic_id: str | None = None
    sources: tuple[Path, ...] = ()


@dataclass
class TopicHistory:
    records: dict[str, TopicRecord]
    issues: list[TopicHistoryIssue]


class TopicHistoryError(ValueError):
    """Raised when a caller needs a trustworthy topic-history index."""

    def __init__(self, issues: list[TopicHistoryIssue]):
        self.issues = issues
        super().__init__("; ".join(issue.message for issue in issues))


def _topic_entries(document: object, source: Path) -> list[dict[str, Any]]:
    if not isinstance(document, dict):
        raise ValueError(f"{source}: topic document must be a mapping")
    entries = document.get("topics", [])
    if isinstance(entries, list):
        if any(not isinstance(item, dict) for item in entries):
            raise ValueError(f"{source}: topic list entries must be mappings")
        return [dict(item) for item in entries]
    if isinstance(entries, dict):
        topics = []
        for topic_id, item in entries.items():
            if not isinstance(topic_id, str) or not isinstance(item, dict):
                raise ValueError(f"{source}: topic map keys and values must be valid")
            topic = dict(item)
            topic.setdefault("id", topic_id)
            topics.append(topic)
        return topics
    raise ValueError(f"{source}: `topics` must be a list or mapping")


def _read_manifest(topics_dir: Path) -> tuple[dict[str, dict[str, str]], list[TopicHistoryIssue]]:
    manifest_path = topics_dir / "archive" / "topic-history-canonical.yaml"
    if not manifest_path.exists():
        return {}, []
    try:
        document = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        return {}, [
            TopicHistoryIssue("invalid_manifest", f"{manifest_path}: {error}")
        ]
    if not isinstance(document, dict) or document.get("version") != 1:
        return {}, [
            TopicHistoryIssue(
                "invalid_manifest",
                f"{manifest_path}: expected a mapping with version: 1",
            )
        ]

    entries = document.get("canonical_sources", {})
    if not isinstance(entries, dict):
        return {}, [
            TopicHistoryIssue(
                "invalid_manifest",
                f"{manifest_path}: canonical_sources must be a mapping",
            )
        ]
    return {
        str(topic_id): dict(entry)
        for topic_id, entry in entries.items()
        if isinstance(topic_id, str) and isinstance(entry, dict)
    }, []


def _manifest_record(
    topic_id: str,
    entry: dict[str, str],
    *,
    topics_dir: Path,
    candidates: list[TopicRecord],
) -> tuple[TopicRecord | None, TopicHistoryIssue | None]:
    raw_path = entry.get("path")
    reason = entry.get("reason")
    archive_root = (topics_dir / "archive").resolve()
    if not isinstance(raw_path, str) or not raw_path.strip() or not isinstance(reason, str) or not reason.strip():
        return None, TopicHistoryIssue(
            "invalid_manifest_entry",
            f"manifest entry for {topic_id} requires a path and review reason",
            topic_id,
            tuple(record.source for record in candidates),
        )

    candidate_path = (topics_dir / raw_path).resolve()
    try:
        candidate_path.relative_to(archive_root)
    except ValueError:
        return None, TopicHistoryIssue(
            "invalid_manifest_entry",
            f"manifest path for {topic_id} must stay under research/topics/archive",
            topic_id,
            (candidate_path,),
        )
    matching = [
        record
        for record in candidates
        if record.source.resolve() == candidate_path and record.topic_id == topic_id
    ]
    if len(matching) != 1:
        return None, TopicHistoryIssue(
            "invalid_manifest_entry",
            f"manifest path for {topic_id} must name one archived record with that ID",
            topic_id,
            (candidate_path,),
        )
    return matching[0], None


def load_topic_history(topics_dir: str | Path) -> TopicHistory:
    """Load a deterministic topic index from current files and archive snapshots.

    Current root records take precedence over archived snapshots. Identical
    archival snapshots collapse to one record. Non-identical archive-only
    copies require an explicit, reviewed source path in the canonical manifest.
    """
    directory = Path(topics_dir).resolve()
    archive_root = directory / "archive"
    manifest, issues = _read_manifest(directory)
    records_by_id: dict[str, list[TopicRecord]] = {}

    for source in sorted(directory.rglob("topics_*.yaml")):
        try:
            document = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
            topics = _topic_entries(document, source)
        except (OSError, yaml.YAMLError, ValueError) as error:
            issues.append(TopicHistoryIssue("invalid_topic_file", str(error), sources=(source,)))
            continue
        for topic in topics:
            topic_id = topic.get("id") or topic.get("topic_id")
            if not isinstance(topic_id, str) or not topic_id.strip():
                issues.append(
                    TopicHistoryIssue(
                        "missing_topic_id",
                        f"{source}: every topic must have a non-empty ID",
                        sources=(source,),
                    )
                )
                continue
            topic["id"] = topic_id
            records_by_id.setdefault(topic_id, []).append(
                TopicRecord(topic_id=topic_id, topic=topic, source=source)
            )

    selected: dict[str, TopicRecord] = {}
    for topic_id, candidates in sorted(records_by_id.items()):
        current = [
            record for record in candidates
            if record.source.parent == directory
        ]
        if current:
            distinct = {yaml.safe_dump(record.topic, sort_keys=True) for record in current}
            if len(distinct) == 1:
                selected[topic_id] = sorted(current, key=lambda record: str(record.source))[0]
            else:
                issues.append(
                    TopicHistoryIssue(
                        "conflicting_current_records",
                        f"multiple current topic files conflict for {topic_id}",
                        topic_id,
                        tuple(record.source for record in current),
                    )
                )
            continue

        archived = [
            record for record in candidates
            if record.source.is_relative_to(archive_root)
        ]
        distinct = {yaml.safe_dump(record.topic, sort_keys=True) for record in archived}
        if len(distinct) == 1:
            selected[topic_id] = sorted(archived, key=lambda record: str(record.source))[0]
            continue
        if topic_id in manifest:
            record, issue = _manifest_record(
                topic_id,
                manifest[topic_id],
                topics_dir=directory,
                candidates=archived,
            )
            if issue:
                issues.append(issue)
            elif record:
                selected[topic_id] = record
            continue
        issues.append(
            TopicHistoryIssue(
                "conflicting_archived_records",
                f"non-identical archived topic files require a canonical-source entry for {topic_id}",
                topic_id,
                tuple(record.source for record in archived),
            )
        )

    for topic_id in sorted(set(manifest) - set(records_by_id)):
        issues.append(
            TopicHistoryIssue(
                "invalid_manifest_entry",
                f"canonical-source manifest references unknown topic {topic_id}",
                topic_id,
            )
        )

    return TopicHistory(records=selected, issues=issues)
