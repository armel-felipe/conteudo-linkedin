from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import Any

import yaml


CONTENT_FOLDERS = {"drafts", "published"}


def _relative_content_path(
    value: object,
    *,
    root: Path,
    field: str,
    require_exists: bool = True,
) -> tuple[str, Path]:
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
    if len(relative.parts) < 3 or relative.parts[0] != "content" or relative.parts[1] not in CONTENT_FOLDERS:
        raise ValueError(f"{field} must point inside content/drafts or content/published")
    if require_exists and not resolved.is_file():
        raise ValueError(f"draft file does not exist: {relative.as_posix()}")
    return relative.as_posix(), resolved


def _topic_records(
    topics_dir: Path | None = None,
    *,
    topic_files: list[str | Path] | None = None,
) -> list[tuple[str, dict[str, Any], Path]]:
    records: list[tuple[str, dict[str, Any], Path]] = []
    seen: set[str] = set()
    if topic_files is not None:
        files = sorted({Path(path) for path in topic_files})
    elif topics_dir is not None:
        files = sorted(topics_dir.glob("topics_*.yaml"))
    else:
        raise ValueError("topics_dir or topic_files is required")
    for topic_file in files:
        document = yaml.safe_load(topic_file.read_text(encoding="utf-8")) or {}
        entries = document.get("topics", []) if isinstance(document, dict) else None
        if isinstance(entries, list):
            pairs = [(None, item) for item in entries]
        elif isinstance(entries, dict):
            pairs = list(entries.items())
        else:
            raise ValueError(f"{topic_file}: topics must be a list or mapping")

        for key, raw_topic in pairs:
            if not isinstance(raw_topic, dict):
                raise ValueError(f"{topic_file}: topic entries must be mappings")
            topic = dict(raw_topic)
            topic_id = topic.get("id") or topic.get("topic_id") or key
            if not isinstance(topic_id, str) or not topic_id.strip():
                raise ValueError(f"{topic_file}: every topic must have a non-empty id")
            if topic_id in seen:
                raise ValueError(f"duplicate topic id: {topic_id}")
            seen.add(topic_id)
            topic.setdefault("id", topic_id)
            records.append((topic_id, topic, topic_file))
    return records


def resolve_topic_for_draft(
    draft_path: str | Path,
    *,
    topics_dir: str | Path | None = None,
    topic_files: list[str | Path] | None = None,
    root: str | Path,
) -> tuple[str, dict[str, Any], Path]:
    """Resolve the topic linked to one draft or published post.

    Explicit `draft_file` associations take precedence. Legacy topics without
    that field retain the historical `path.stem == topic_id` convention.
    Ambiguous, stale, missing, or out-of-root associations fail closed.
    """
    root_path = Path(root).resolve()
    candidate = Path(draft_path)
    if not candidate.is_absolute():
        candidate = root_path / candidate
    candidate = candidate.resolve()
    try:
        relative_candidate = candidate.relative_to(root_path)
    except ValueError as error:
        raise ValueError("draft path must be inside repository root") from error
    if (
        len(relative_candidate.parts) < 3
        or relative_candidate.parts[0] != "content"
        or relative_candidate.parts[1] not in CONTENT_FOLDERS
    ):
        raise ValueError("draft path must be inside content/drafts or content/published")
    if not candidate.is_file():
        raise ValueError(f"draft file does not exist: {relative_candidate.as_posix()}")

    matches: list[tuple[str, dict[str, Any], Path]] = []
    resolved_topics_dir = Path(topics_dir) if topics_dir is not None else None
    if resolved_topics_dir is not None and not resolved_topics_dir.is_absolute():
        resolved_topics_dir = root_path / resolved_topics_dir
    for topic_id, topic, topic_file in _topic_records(resolved_topics_dir, topic_files=topic_files):
        if topic.get("status") == "archived":
            continue
        origin = topic.get("origin")
        draft_file = topic.get("draft_file")
        if draft_file is not None:
            stored_relative, stored_path = _relative_content_path(
                draft_file,
                root=root_path,
                field=f"{topic_id}.draft_file",
            )
            if not stored_path.is_file():
                raise ValueError(f"draft file does not exist for topic {topic_id}: {stored_relative}")
            if stored_path == candidate:
                matches.append((topic_id, topic, topic_file))
        elif origin == "author_material":
            raise ValueError(f"author_material topic requires draft_file: {topic_id}")
        elif topic_id == candidate.stem:
            matches.append((topic_id, topic, topic_file))

    if len(matches) > 1:
        raise ValueError(f"multiple topics map to draft: {relative_candidate.as_posix()}")
    if not matches:
        raise ValueError(f"no topic matches draft: {relative_candidate.as_posix()}")
    return matches[0]


def resolve_topic_id_for_inventory(
    post_path: str | Path,
    *,
    topics_dir: str | Path,
    root: str | Path,
) -> str:
    """Resolve an inventory ID, retaining stem IDs for unlinked legacy posts.

    This fallback is read-only and applies only to files already in
    `content/published/`. Draft validation and scheduling must use the strict
    `resolve_topic_for_draft` function.
    """
    path = Path(post_path)
    if not path.is_absolute():
        path = Path(root) / path
    path = path.resolve()
    root_path = Path(root).resolve()
    try:
        return resolve_topic_for_draft(path, topics_dir=topics_dir, root=root_path)[0]
    except ValueError as error:
        try:
            relative = path.relative_to(root_path)
        except ValueError:
            raise
        if (
            relative.parts[:2] == ("content", "published")
            and str(error).startswith("no topic matches draft:")
        ):
            return path.stem
        raise


def update_topic_after_move(
    topic_file: str | Path,
    topic_id: str,
    *,
    expected_draft_file: str,
    published_file: str,
    root: str | Path,
) -> dict[str, Any]:
    """Update a confirmed post move to the published path and topic state."""
    root_path = Path(root).resolve()
    topic_path = Path(topic_file)
    if not topic_path.is_absolute():
        topic_path = root_path / topic_path
    topic_path = topic_path.resolve()
    try:
        relative_topic = topic_path.relative_to(root_path / "research" / "topics")
    except ValueError as error:
        raise ValueError("topic file must be under research/topics") from error
    if not relative_topic.name.startswith("topics_") or topic_path.suffix not in {".yaml", ".yml"}:
        raise ValueError("topic file must be named topics_*.yaml or topics_*.yml")
    if not topic_path.is_file():
        raise ValueError("topic file does not exist")

    expected_relative, _ = _relative_content_path(
        expected_draft_file,
        root=root_path,
        field="expected_draft_file",
        require_exists=False,
    )
    published_relative, published_path = _relative_content_path(
        published_file,
        root=root_path,
        field="published_file",
    )
    if Path(expected_relative).parts[1] != "drafts":
        raise ValueError("expected_draft_file must point under content/drafts")
    if Path(published_relative).parts[1] != "published":
        raise ValueError("published_file must point under content/published")
    if not published_path.is_file():
        raise ValueError("published file does not exist after move")

    document = yaml.safe_load(topic_path.read_text(encoding="utf-8")) or {}
    if not isinstance(document, dict):
        raise ValueError("topic file must contain a mapping")
    entries = document.get("topics", [])
    if isinstance(entries, list):
        matches = [
            item for item in entries
            if isinstance(item, dict) and item.get("id", item.get("topic_id")) == topic_id
        ]
        if len(matches) != 1:
            raise ValueError(f"topic id must resolve uniquely: {topic_id}")
        topic = matches[0]
    elif isinstance(entries, dict):
        topic = entries.get(topic_id)
        if not isinstance(topic, dict):
            raise ValueError(f"topic id does not exist: {topic_id}")
    else:
        raise ValueError("`topics` must be a list or mapping")

    current_draft = topic.get("draft_file")
    if current_draft is None:
        if Path(expected_relative).stem != topic_id:
            raise ValueError("topic has no draft_file association for the expected path")
    else:
        current_relative, _ = _relative_content_path(
            current_draft,
            root=root_path,
            field=f"{topic_id}.draft_file",
            require_exists=False,
        )
        if current_relative != expected_relative:
            raise ValueError("expected draft path does not match topic association")
    if topic.get("status") != "approved":
        raise ValueError("topic is not approved for Block 3")

    topic["draft_file"] = published_relative
    topic["status"] = "published"
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=topic_path.parent,
            prefix=f".{topic_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            yaml.safe_dump(document, handle, allow_unicode=True, sort_keys=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, topic_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return topic
