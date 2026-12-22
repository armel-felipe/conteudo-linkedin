from __future__ import annotations

from pathlib import Path

import yaml

from diversity import DIMENSIONS, normalize_diversity
from topic_history import load_topic_history


def write_topics(path: Path, topics: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump({"topics": topics}, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def test_current_topic_file_takes_precedence_over_archived_copy(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    current = {"id": "topic_1", "title": "Current", "status": "published"}
    archived = {"id": "topic_1", "title": "Snapshot", "status": "archived"}
    write_topics(topics_dir / "topics_2026-12-01.yaml", [current])
    write_topics(topics_dir / "archive" / "topics_2026-11-01.yaml", [archived])

    history = load_topic_history(topics_dir)

    assert history.records["topic_1"].topic["title"] == "Current"
    assert history.records["topic_1"].source == topics_dir / "topics_2026-12-01.yaml"
    assert history.issues == []


def test_identical_archived_snapshots_are_deduplicated(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    snapshot = {"id": "topic_1", "title": "Same", "status": "archived"}
    write_topics(topics_dir / "archive" / "topics_first.yaml", [snapshot])
    write_topics(topics_dir / "archive" / "topics_second.yaml", [snapshot])

    history = load_topic_history(topics_dir)

    assert list(history.records) == ["topic_1"]
    assert history.issues == []


def test_conflicting_archived_snapshots_are_blocked_without_override(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    write_topics(
        topics_dir / "archive" / "topics_first.yaml",
        [{"id": "topic_1", "title": "First", "status": "archived"}],
    )
    write_topics(
        topics_dir / "archive" / "topics_second.yaml",
        [{"id": "topic_1", "title": "Second", "status": "published"}],
    )

    history = load_topic_history(topics_dir)

    assert "topic_1" not in history.records
    assert len(history.issues) == 1
    assert history.issues[0].kind == "conflicting_archived_records"
    assert history.issues[0].topic_id == "topic_1"


def test_reviewed_manifest_selects_one_conflicting_archived_snapshot(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    write_topics(
        topics_dir / "archive" / "topics_first.yaml",
        [{"id": "topic_1", "title": "First", "status": "archived"}],
    )
    write_topics(
        topics_dir / "archive" / "topics_second.yaml",
        [{"id": "topic_1", "title": "Selected", "status": "published"}],
    )
    manifest = topics_dir / "archive" / "topic-history-canonical.yaml"
    manifest.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "canonical_sources": {
                    "topic_1": {
                        "path": "archive/topics_second.yaml",
                        "reason": "Reviewed snapshot with final status.",
                    }
                },
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    history = load_topic_history(topics_dir)

    assert history.records["topic_1"].topic["title"] == "Selected"
    assert history.records["topic_1"].source == topics_dir / "archive" / "topics_second.yaml"
    assert history.issues == []


def test_manifest_path_outside_archive_blocks_snapshot_resolution(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    write_topics(
        topics_dir / "archive" / "topics_first.yaml",
        [{"id": "topic_1", "title": "First", "status": "archived"}],
    )
    write_topics(
        topics_dir / "archive" / "topics_second.yaml",
        [{"id": "topic_1", "title": "Second", "status": "archived"}],
    )
    manifest = topics_dir / "archive" / "topic-history-canonical.yaml"
    manifest.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "canonical_sources": {
                    "topic_1": {
                        "path": "../../outside.yaml",
                        "reason": "Invalid path.",
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    history = load_topic_history(topics_dir)

    assert "topic_1" not in history.records
    assert any(issue.kind == "invalid_manifest_entry" for issue in history.issues)


def test_topic_mapping_yaml_shape_is_supported(tmp_path):
    topics_dir = tmp_path / "research" / "topics"
    path = topics_dir / "topics_2026-12-01.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(
        yaml.safe_dump(
            {"topics": {"topic_1": {"title": "Mapped", "status": "published"}}},
            allow_unicode=True,
        ),
        encoding="utf-8",
    )

    history = load_topic_history(topics_dir)

    assert history.records["topic_1"].topic["title"] == "Mapped"


def test_published_archive_diversity_inventory():
    repository_topics = Path(__file__).resolve().parents[1] / "research" / "topics"
    history = load_topic_history(repository_topics)

    assert history.issues == []
    published_or_archived = {
        topic_id: record
        for topic_id, record in history.records.items()
        if record.topic.get("status") in {"published", "archived"}
    }
    # 101 is the verified historical baseline; newer local topic batches may add records.
    assert len(published_or_archived) >= 101
    missing = {
        topic_id: [
            dimension
            for dimension in DIMENSIONS
            if "unknown" in normalize_diversity(record.topic.get("diversity"))[dimension]
        ]
        for topic_id, record in published_or_archived.items()
    }
    missing = {topic_id: dimensions for topic_id, dimensions in missing.items() if dimensions}
    assert missing == {}


def test_archived_candidates_have_complete_diversity_dimensions():
    repository_topics = Path(__file__).resolve().parents[1] / "research" / "topics"
    history = load_topic_history(repository_topics)
    candidates = {
        topic_id: record
        for topic_id, record in history.records.items()
        if record.topic.get("status") == "candidate"
    }
    missing = {
        topic_id: [
            dimension
            for dimension in DIMENSIONS
            if "unknown" in normalize_diversity(record.topic.get("diversity"))[dimension]
        ]
        for topic_id, record in candidates.items()
    }
    missing = {topic_id: dimensions for topic_id, dimensions in missing.items() if dimensions}
    assert missing == {}
