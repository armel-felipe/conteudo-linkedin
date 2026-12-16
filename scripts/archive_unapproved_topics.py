#!/usr/bin/env python3
"""Explicitly archive topics and drafts that have not reached approval/publication."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PRESERVED_STATUSES = {"approved", "published"}
ARCHIVED_DIRECTORY = Path("content") / "arquived"


class ArchivePlanError(ValueError):
    """The current pipe state cannot be archived safely."""


@dataclass
class TopicRecord:
    topic_id: str
    topic: dict[str, Any]
    document: dict[str, Any]
    topic_file: Path


@dataclass
class DraftMove:
    topic_id: str
    source: Path
    destination: Path


@dataclass
class ArchivePlan:
    records: list[TopicRecord]
    to_archive: list[TopicRecord]
    preserved: list[TopicRecord]
    draft_moves: list[DraftMove]


def _load_topic_records(root: Path) -> list[TopicRecord]:
    records: list[TopicRecord] = []
    seen: dict[str, Path] = {}
    for topic_file in sorted((root / "research/topics").glob("topics_*.yaml")):
        try:
            document = yaml.safe_load(topic_file.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as error:
            raise ArchivePlanError(f"cannot read topic YAML {topic_file}: {error}") from error
        if not isinstance(document, dict):
            raise ArchivePlanError(f"{topic_file}: expected a YAML mapping")
        topics = document.get("topics")
        if isinstance(topics, list):
            pairs = [(None, item) for item in topics]
        elif isinstance(topics, dict):
            pairs = list(topics.items())
        else:
            raise ArchivePlanError(f"{topic_file}: expected 'topics' as a list or mapping")

        for key, topic in pairs:
            if not isinstance(topic, dict):
                raise ArchivePlanError(f"{topic_file}: topic entries must be mappings")
            topic_id = topic.get("id") or topic.get("topic_id") or key
            if not isinstance(topic_id, str) or not topic_id.strip():
                raise ArchivePlanError(f"{topic_file}: every topic must have a non-empty id")
            if topic_id in seen:
                raise ArchivePlanError(
                    f"duplicate topic id {topic_id!r} in {seen[topic_id]} and {topic_file}"
                )
            seen[topic_id] = topic_file
            records.append(TopicRecord(topic_id, topic, document, topic_file))
    return records


def _registered_draft_path(value: Any, *, root: Path, topic_id: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ArchivePlanError(f"{topic_id}.draft_file must be a non-empty repository-relative path")
    raw = Path(value)
    if raw.is_absolute():
        raise ArchivePlanError(f"{topic_id}.draft_file must be repository-relative")
    resolved = (root / raw).resolve()
    try:
        relative = resolved.relative_to(root)
    except ValueError as error:
        raise ArchivePlanError(f"{topic_id}.draft_file must stay inside repository root") from error
    if len(relative.parts) < 3 or relative.parts[:2] not in {
        ("content", "drafts"),
        ("content", "arquived"),
    }:
        raise ArchivePlanError(
            f"{topic_id}.draft_file must point inside content/drafts or content/arquived"
        )
    if not resolved.is_file():
        raise ArchivePlanError(f"{topic_id}.draft_file does not exist: {relative.as_posix()}")
    return resolved


def _topic_draft(record: TopicRecord, root: Path) -> Path | None:
    registered = record.topic.get("draft_file")
    if registered is not None:
        return _registered_draft_path(registered, root=root, topic_id=record.topic_id)

    legacy = root / "content/drafts" / f"{record.topic_id}.md"
    if legacy.is_file():
        return legacy.resolve()
    archived = root / ARCHIVED_DIRECTORY / f"{record.topic_id}.md"
    if archived.is_file():
        return archived.resolve()
    return None


def build_archive_plan(root: Path) -> ArchivePlan:
    root = Path(root).resolve()
    records = _load_topic_records(root)
    to_archive = [r for r in records if r.topic.get("status") not in PRESERVED_STATUSES]
    preserved = [r for r in records if r.topic.get("status") in PRESERVED_STATUSES]
    draft_moves: list[DraftMove] = []
    mapped_sources: dict[Path, str] = {}

    for record in to_archive:
        source = _topic_draft(record, root)
        if source is None:
            continue
        if source in mapped_sources:
            raise ArchivePlanError(
                f"ambiguous draft mapping: {source.relative_to(root).as_posix()} is linked to "
                f"{mapped_sources[source]} and {record.topic_id}"
            )
        mapped_sources[source] = record.topic_id
        relative_source = source.relative_to(root)
        if relative_source.parts[:2] == ("content", "arquived"):
            continue
        destination = root / ARCHIVED_DIRECTORY / source.name
        if destination.exists():
            raise ArchivePlanError(
                f"destination already exists for {record.topic_id}: "
                f"{destination.relative_to(root).as_posix()}"
            )
        draft_moves.append(DraftMove(record.topic_id, source, destination))
    return ArchivePlan(records, to_archive, preserved, draft_moves)


def _atomic_write(path: Path, text: str) -> None:
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def _serialized_documents(plan: ArchivePlan) -> dict[Path, str]:
    changed: dict[Path, dict[str, Any]] = {}
    for record in plan.to_archive:
        if record.topic.get("status") != "archived":
            record.topic["status"] = "archived"
        moved = next((m for m in plan.draft_moves if m.topic_id == record.topic_id), None)
        if moved:
            record.topic["draft_file"] = (
                ARCHIVED_DIRECTORY / moved.destination.name
            ).as_posix()
        elif record.topic.get("draft_file"):
            draft = Path(str(record.topic["draft_file"]))
            if draft.parts[:2] == ("content", "drafts"):
                record.topic["draft_file"] = (ARCHIVED_DIRECTORY / draft.name).as_posix()
        changed[record.topic_file] = record.document
    return {
        path: yaml.safe_dump(document, sort_keys=False, allow_unicode=True)
        for path, document in changed.items()
    }


def _render_plan(plan: ArchivePlan, root: Path, *, apply: bool) -> str:
    mode = "APPLY" if apply else "DRY RUN (no changes)"
    lines = [mode, f"Topics to archive: {len(plan.to_archive)}"]
    lines.extend(
        f"  ARCHIVE {record.topic_id}: {record.topic.get('status') or 'unset'} -> archived"
        for record in plan.to_archive
    )
    lines.extend(
        f"  PRESERVE {record.topic_id}: {record.topic.get('status')}"
        for record in plan.preserved
    )
    lines.append(f"Drafts to move: {len(plan.draft_moves)}")
    lines.extend(
        f"  MOVE {move.source.relative_to(root).as_posix()} -> "
        f"{move.destination.relative_to(root).as_posix()}"
        for move in plan.draft_moves
    )
    return "\n".join(lines)


def archive_topics(root: Path, *, apply: bool = False) -> ArchivePlan:
    root = Path(root).resolve()
    plan = build_archive_plan(root)
    if not apply:
        return plan

    original_texts = {
        path: path.read_text(encoding="utf-8")
        for path in {record.topic_file for record in plan.to_archive}
    }
    serialized = _serialized_documents(plan)
    moved: list[DraftMove] = []
    try:
        for move in plan.draft_moves:
            move.destination.parent.mkdir(parents=True, exist_ok=True)
            if move.destination.exists():
                raise ArchivePlanError(
                    f"destination already exists for {move.topic_id}: "
                    f"{move.destination.relative_to(root).as_posix()}"
                )
            move.source.rename(move.destination)
            moved.append(move)
        for topic_file, text in serialized.items():
            _atomic_write(topic_file, text)
    except Exception as error:
        rollback_errors: list[str] = []
        for topic_file, text in original_texts.items():
            try:
                _atomic_write(topic_file, text)
            except Exception as rollback_error:
                rollback_errors.append(f"restore {topic_file}: {rollback_error}")
        for move in reversed(moved):
            try:
                if move.source.exists():
                    raise FileExistsError(move.source)
                move.destination.rename(move.source)
            except Exception as rollback_error:
                rollback_errors.append(f"restore {move.source}: {rollback_error}")
        detail = f"; rollback issues: {'; '.join(rollback_errors)}" if rollback_errors else ""
        raise ArchivePlanError(f"archive apply failed: {error}{detail}") from error
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="apply the archive plan; default is dry-run")
    parser.add_argument("--root", type=Path, default=ROOT, help="project root (default: repository root)")
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve()
        plan = archive_topics(root, apply=args.apply)
        if args.apply:
            from scripts.generate_conteudo_os import generate_dashboard

            dashboard = generate_dashboard(root)
            print(f"Painel regenerado: {dashboard.relative_to(root).as_posix()}")
    except (ArchivePlanError, OSError, ValueError, yaml.YAMLError) as error:
        print(f"archive failed: {error}", file=sys.stderr)
        return 1
    print(_render_plan(plan, root, apply=args.apply))
    if not args.apply:
        print("Rode com --apply para aplicar esta limpeza.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
