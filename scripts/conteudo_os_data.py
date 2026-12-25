"""Load and validate the active source artifacts for the conteudo_os dashboard."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


class DashboardInputError(ValueError):
    """An input artifact cannot safely be represented in the dashboard."""


@dataclass
class DashboardSignal:
    raw: dict[str, Any]
    signal_file: Path


@dataclass
class DashboardTopic:
    raw: dict[str, Any]
    topic_file: Path
    signals: list[DashboardSignal] = field(default_factory=list)
    brief_file: Path | None = None
    draft_file: Path | None = None
    artifact_issues: list[str] = field(default_factory=list)


@dataclass
class DashboardData:
    topics: list[DashboardTopic]
    unassigned_signals: list[DashboardSignal]
    all_signals: dict[str, DashboardSignal]
    source_files: dict[str, Path]
    generated_at: datetime


ACTIVE_DASHBOARD_STATUSES = (
    "candidate",
    "ready_for_research",
    "researched",
    "drafted",
)


def _load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise DashboardInputError(f"Não foi possível ler YAML {path}: {error}") from error


def _document_list(path: Path, key: str) -> list[dict[str, Any]]:
    document = _load_yaml(path) or {}
    if not isinstance(document, dict) or not isinstance(document.get(key), list):
        raise DashboardInputError(f"Estrutura inválida em {path}: esperado '{key}' como lista")
    rows = document[key]
    if any(not isinstance(row, dict) for row in rows):
        raise DashboardInputError(f"Estrutura inválida em {path}: '{key}' deve conter objetos")
    return rows


def _registered_artifact_path(
    value: Any, *, root: Path, allowed_parent: tuple[str, str]
) -> tuple[Path | None, bool]:
    """Resolve a topic-registered artifact only within its expected repository folder."""
    if not isinstance(value, str) or not value.strip():
        return None, False
    raw_path = Path(value)
    if raw_path.is_absolute():
        return None, True
    resolved = (root / raw_path).resolve()
    try:
        relative = resolved.relative_to(root)
    except ValueError:
        return None, True
    if tuple(relative.parts[:2]) != allowed_parent or len(relative.parts) < 3:
        return None, True
    if not resolved.is_file():
        return None, True
    return resolved, False


def collect_dashboard_data(root: Path) -> DashboardData:
    """Collect active (non-archive) topics, signals, and related text artifacts."""
    root = Path(root).resolve()
    topic_paths = sorted((root / "research/topics").glob("topics_*.yaml"))
    signal_paths = sorted((root / "research/signals").glob("signals_*.yaml"))

    topics: list[DashboardTopic] = []
    topic_origins: dict[str, Path] = {}
    for path in topic_paths:
        for raw in _document_list(path, "topics"):
            topic_id = raw.get("id")
            if not isinstance(topic_id, str) or not topic_id.strip():
                raise DashboardInputError(f"Topic sem id válido em {path}")
            if topic_id in topic_origins:
                raise DashboardInputError(
                    f"ID de topic duplicado '{topic_id}' em {topic_origins[topic_id]} e {path}"
                )
            topic_origins[topic_id] = path
            topics.append(DashboardTopic(raw=raw, topic_file=path))

    all_signals: dict[str, DashboardSignal] = {}
    for path in signal_paths:
        for raw in _document_list(path, "signals"):
            signal_id = raw.get("id")
            if isinstance(signal_id, str) and signal_id:
                all_signals[signal_id] = DashboardSignal(raw=raw, signal_file=path)

    referenced_ids: set[str] = set()
    for topic in topics:
        signal_ids = topic.raw.get("signals") or []
        if not isinstance(signal_ids, list):
            raise DashboardInputError(
                f"Estrutura inválida em {topic.topic_file}: signals do topic {topic.raw['id']} deve ser lista"
            )
        for signal_id in signal_ids:
            if not isinstance(signal_id, str):
                continue
            referenced_ids.add(signal_id)
            signal = all_signals.get(signal_id)
            if signal:
                topic.signals.append(signal)

        topic_id = topic.raw["id"]
        brief_has_metadata = "evidence_brief" in topic.raw or "evidence_brief_path" in topic.raw
        brief_metadata = topic.raw.get("evidence_brief") or topic.raw.get("evidence_brief_path")
        draft_has_metadata = "draft_file" in topic.raw
        draft_metadata = topic.raw.get("draft_file")
        brief_registered, brief_invalid = _registered_artifact_path(
            brief_metadata, root=root, allowed_parent=("research", "briefs")
        )
        draft_registered, draft_invalid = _registered_artifact_path(
            draft_metadata, root=root, allowed_parent=("content", "drafts")
        )
        brief = root / "research/briefs" / f"{topic_id}.md"
        draft = root / "content/drafts" / f"{topic_id}.md"
        topic.brief_file = brief_registered or (brief if not brief_has_metadata and brief.is_file() else None)
        topic.draft_file = draft_registered or (draft if not draft_has_metadata and draft.is_file() else None)
        if brief_has_metadata and brief_invalid:
            topic.artifact_issues.append("Caminho de brief registrado inválido ou ausente")
        if draft_has_metadata and draft_invalid:
            topic.artifact_issues.append("Caminho de draft registrado inválido ou ausente")
        status = topic.raw.get("status")
        if status in {"researched", "drafted"} and topic.brief_file is None:
            topic.artifact_issues.append(f"Brief esperado ausente: research/briefs/{topic_id}.md")
        if status == "drafted" and topic.draft_file is None:
            topic.artifact_issues.append(f"Draft esperado ausente: content/drafts/{topic_id}.md")

    unassigned = [
        signal
        for signal_id, signal in all_signals.items()
        if signal_id not in referenced_ids and signal.raw.get("status") == "discovered"
    ]
    source_files: dict[str, Path] = {}
    for path in [*topic_paths, *signal_paths]:
        source_files[str(path.relative_to(root))] = path
    for topic in topics:
        if topic.brief_file:
            source_files[str(topic.brief_file.relative_to(root))] = topic.brief_file
        if topic.draft_file:
            source_files[str(topic.draft_file.relative_to(root))] = topic.draft_file
    return DashboardData(
        topics=topics,
        unassigned_signals=unassigned,
        all_signals=all_signals,
        source_files=source_files,
        generated_at=datetime.now(timezone.utc),
    )


def topic_openable_paths(topic: DashboardTopic, root: Path) -> set[str]:
    """Return the repository-relative paths linked from one visible topic card."""
    if topic.raw.get("status") not in ACTIVE_DASHBOARD_STATUSES:
        return set()

    root = Path(root).resolve()
    paths = [
        topic.topic_file,
        *(signal.signal_file for signal in topic.signals),
        *([topic.brief_file] if topic.brief_file else []),
        *([topic.draft_file] if topic.draft_file else []),
    ]
    relative_paths: set[str] = set()
    for path in paths:
        relative = dashboard_artifact_relative_path(path, root)
        if relative is not None:
            relative_paths.add(relative)
    backlog = dashboard_backlog_relative_path(root)
    if backlog is not None:
        relative_paths.add(backlog)
    return relative_paths


def dashboard_backlog_relative_path(root: Path) -> str | None:
    relative = dashboard_artifact_relative_path(
        Path(root) / "content/backlog.md", root
    )
    return relative if relative == "content/backlog.md" else None


def dashboard_artifact_relative_path(path: Path, root: Path) -> str | None:
    """Resolve a path only when it is both in-repo and a supported dashboard artifact."""
    relative = dashboard_relative_path(path, root)
    if relative is None:
        return None

    parts = Path(relative).parts
    supported = (
        relative == "content/backlog.md"
        or (
            len(parts) == 3
            and parts[:2] == ("research", "topics")
            and parts[2].startswith("topics_")
            and Path(relative).suffix == ".yaml"
        )
        or (
            len(parts) == 3
            and parts[:2] == ("research", "signals")
            and parts[2].startswith("signals_")
            and Path(relative).suffix == ".yaml"
        )
        or (
            len(parts) >= 3
            and parts[:2] == ("research", "briefs")
            and Path(relative).suffix == ".md"
        )
        or (
            len(parts) >= 3
            and parts[:2] == ("content", "drafts")
            and Path(relative).suffix == ".md"
        )
    )
    return relative if supported else None


def dashboard_relative_path(path: Path, root: Path) -> str | None:
    """Resolve an existing regular file within the repository, or return None."""
    root = Path(root).resolve()
    try:
        target = Path(path).resolve(strict=True)
        if not target.is_file():
            return None
        relative = target.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    return relative.as_posix()


def dashboard_openable_paths(data: DashboardData, root: Path) -> set[str]:
    """Return repository-relative artifacts currently exposed by the dashboard."""
    root = Path(root).resolve()
    paths: set[str] = set()
    for topic in data.topics:
        paths.update(topic_openable_paths(topic, root))
    for signal in data.unassigned_signals:
        relative = dashboard_artifact_relative_path(signal.signal_file, root)
        if relative is not None:
            paths.add(relative)
    backlog = dashboard_backlog_relative_path(root)
    if backlog is not None:
        paths.add(backlog)
    return paths
