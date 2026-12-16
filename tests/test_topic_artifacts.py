from pathlib import Path

import pytest
import yaml

from topic_artifacts import (
    resolve_topic_for_draft,
    resolve_topic_id_for_inventory,
    update_topic_after_move,
)


def write_topics(tmp_path: Path, topics, *, name="topics_2026-10-30.yaml") -> Path:
    topics_dir = tmp_path / "research" / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    topic_file = topics_dir / name
    topic_file.write_text(yaml.safe_dump({"topics": topics}, sort_keys=False), encoding="utf-8")
    return topics_dir


def test_resolves_author_origin_topic_by_explicit_draft_file(tmp_path):
    draft = tmp_path / "content" / "drafts" / "author-note.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Draft stays unchanged.\n", encoding="utf-8")
    topics_dir = write_topics(
        tmp_path,
        [{
            "id": "topic_author_20261030_decision_latency",
            "origin": "author_material",
            "draft_file": "content/drafts/author-note.md",
            "status": "drafted",
        }],
    )

    topic_id, topic, topic_path = resolve_topic_for_draft(
        draft,
        topics_dir=topics_dir,
        root=tmp_path,
    )

    assert topic_id == "topic_author_20261030_decision_latency"
    assert topic["draft_file"] == "content/drafts/author-note.md"
    assert topic_path == topics_dir / "topics_2026-10-30.yaml"


def test_resolves_legacy_topic_by_filename_stem(tmp_path):
    draft = tmp_path / "content" / "drafts" / "topic_20261030_01.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Legacy topic draft.\n", encoding="utf-8")
    topics_dir = write_topics(tmp_path, [{"id": "topic_20261030_01", "status": "drafted"}])

    topic_id, topic, _ = resolve_topic_for_draft(
        draft,
        topics_dir=topics_dir,
        root=tmp_path,
    )

    assert topic_id == "topic_20261030_01"
    assert topic["status"] == "drafted"


def test_resolves_legacy_mapping_style_topic_file(tmp_path):
    draft = tmp_path / "content" / "drafts" / "topic_20261030_02.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Legacy mapping-style topic draft.\n", encoding="utf-8")
    topics_dir = tmp_path / "research" / "topics"
    topics_dir.mkdir(parents=True)
    (topics_dir / "topics_2026-10-30.yaml").write_text(
        "topics:\n  topic_20261030_02:\n    status: drafted\n",
        encoding="utf-8",
    )

    topic_id, topic, _ = resolve_topic_for_draft(
        draft,
        topics_dir=topics_dir,
        root=tmp_path,
    )

    assert topic_id == "topic_20261030_02"
    assert topic["status"] == "drafted"


def test_resolves_author_topic_from_explicit_nonstandard_topic_filename(tmp_path):
    draft = tmp_path / "content" / "drafts" / "author-note.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Draft.\n", encoding="utf-8")
    topic_file = tmp_path / "research" / "topics" / "topics.yaml"
    topic_file.parent.mkdir(parents=True)
    topic_file.write_text(
        "topics:\n"
        "- id: topic_author_20261030_note\n"
        "  origin: author_material\n"
        "  draft_file: content/drafts/author-note.md\n"
        "  status: drafted\n",
        encoding="utf-8",
    )

    topic_id, topic, path = resolve_topic_for_draft(
        draft,
        topic_files=[topic_file],
        root=tmp_path,
    )

    assert topic_id == "topic_author_20261030_note"
    assert topic["status"] == "drafted"
    assert path == topic_file


def test_ambiguous_draft_file_mapping_fails_closed(tmp_path):
    draft = tmp_path / "content" / "drafts" / "author-note.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Draft.\n", encoding="utf-8")
    topics_dir = write_topics(
        tmp_path,
        [
            {"id": "topic_author_a", "origin": "author_material", "draft_file": "content/drafts/author-note.md"},
            {"id": "topic_author_b", "origin": "author_material", "draft_file": "content/drafts/author-note.md"},
        ],
    )

    with pytest.raises(ValueError, match="multiple topics"):
        resolve_topic_for_draft(draft, topics_dir=topics_dir, root=tmp_path)


def test_author_origin_topic_without_draft_file_fails_closed(tmp_path):
    draft = tmp_path / "content" / "drafts" / "author-note.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Draft.\n", encoding="utf-8")
    topics_dir = write_topics(
        tmp_path,
        [{"id": "topic_author_20261030_note", "origin": "author_material", "status": "drafted"}],
    )

    with pytest.raises(ValueError, match="author_material topic requires draft_file"):
        resolve_topic_for_draft(draft, topics_dir=topics_dir, root=tmp_path)


def test_stale_author_draft_file_fails_closed(tmp_path):
    missing_draft = tmp_path / "content" / "drafts" / "missing.md"
    topics_dir = write_topics(
        tmp_path,
        [{
            "id": "topic_author_20261030_missing",
            "origin": "author_material",
            "draft_file": "content/drafts/missing.md",
            "status": "drafted",
        }],
    )

    with pytest.raises(ValueError, match="draft file does not exist"):
        resolve_topic_for_draft(missing_draft, topics_dir=topics_dir, root=tmp_path)


def test_draft_path_outside_root_is_rejected(tmp_path):
    outside = tmp_path.parent / "outside.md"
    outside.write_text("Outside.\n", encoding="utf-8")
    topics_dir = write_topics(tmp_path, [])

    with pytest.raises(ValueError, match="inside repository root"):
        resolve_topic_for_draft(outside, topics_dir=topics_dir, root=tmp_path)


def test_unmapped_draft_is_rejected(tmp_path):
    draft = tmp_path / "content" / "drafts" / "orphan.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Orphan.\n", encoding="utf-8")
    topics_dir = write_topics(tmp_path, [])

    with pytest.raises(ValueError, match="no topic matches draft"):
        resolve_topic_for_draft(draft, topics_dir=topics_dir, root=tmp_path)


def test_inventory_uses_stem_for_unlinked_legacy_published_post(tmp_path):
    post = tmp_path / "content" / "published" / "legacy-post.md"
    post.parent.mkdir(parents=True)
    post.write_text("Legacy published text.\n", encoding="utf-8")
    topics_dir = write_topics(tmp_path, [])

    topic_id = resolve_topic_id_for_inventory(post, topics_dir=topics_dir, root=tmp_path)

    assert topic_id == "legacy-post"


def test_inventory_does_not_fallback_for_unlinked_draft(tmp_path):
    draft = tmp_path / "content" / "drafts" / "orphan.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Draft.\n", encoding="utf-8")
    topics_dir = write_topics(tmp_path, [])

    with pytest.raises(ValueError, match="no topic matches draft"):
        resolve_topic_id_for_inventory(draft, topics_dir=topics_dir, root=tmp_path)


def test_inventory_ignores_archived_topics_when_resolving_published_post(tmp_path):
    published = tmp_path / "content" / "published" / "active-post.md"
    published.parent.mkdir(parents=True)
    published.write_text("Active post.\n", encoding="utf-8")
    archived = tmp_path / "content" / "arquived" / "old-post.md"
    archived.parent.mkdir(parents=True)
    archived.write_text("Archived post.\n", encoding="utf-8")
    topics_dir = write_topics(
        tmp_path,
        [
            {
                "id": "topic_active",
                "status": "published",
                "draft_file": "content/published/active-post.md",
            },
            {
                "id": "topic_archived",
                "status": "archived",
                "draft_file": "content/arquived/old-post.md",
            },
        ],
    )

    topic_id = resolve_topic_id_for_inventory(
        published,
        topics_dir=topics_dir,
        root=tmp_path,
    )

    assert topic_id == "topic_active"


def test_update_topic_lifecycle_changes_author_draft_path_and_status(tmp_path):
    topic_file = tmp_path / "research" / "topics" / "topics_2026-10-30.yaml"
    topic_file.parent.mkdir(parents=True)
    topic_file.write_text(
        "topics:\n"
        "- id: topic_author_20261030_note\n"
        "  origin: author_material\n"
        "  status: approved\n"
        "  draft_file: content/drafts/author-note.md\n",
        encoding="utf-8",
    )
    published = tmp_path / "content" / "published" / "author-note.md"
    published.parent.mkdir(parents=True)
    published.write_text("Posted after confirmation.\n", encoding="utf-8")

    updated = update_topic_after_move(
        topic_file,
        "topic_author_20261030_note",
        expected_draft_file="content/drafts/author-note.md",
        published_file="content/published/author-note.md",
        root=tmp_path,
    )

    topic = yaml.safe_load(topic_file.read_text(encoding="utf-8"))["topics"][0]
    assert updated["id"] == "topic_author_20261030_note"
    assert topic["status"] == "published"
    assert topic["draft_file"] == "content/published/author-note.md"


def test_update_topic_lifecycle_fails_on_stale_expected_path(tmp_path):
    topic_file = tmp_path / "research" / "topics" / "topics_2026-10-30.yaml"
    topic_file.parent.mkdir(parents=True)
    topic_file.write_text(
        "topics:\n"
        "- id: topic_author_20261030_note\n"
        "  origin: author_material\n"
        "  status: approved\n"
        "  draft_file: content/drafts/author-note.md\n",
        encoding="utf-8",
    )
    published = tmp_path / "content" / "published" / "author-note.md"
    published.parent.mkdir(parents=True)
    published.write_text("Moved text.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected draft path does not match"):
        update_topic_after_move(
            topic_file,
            "topic_author_20261030_note",
            expected_draft_file="content/drafts/other.md",
            published_file="content/published/author-note.md",
            root=tmp_path,
        )
    topic = yaml.safe_load(topic_file.read_text(encoding="utf-8"))["topics"][0]
    assert topic["status"] == "approved"
