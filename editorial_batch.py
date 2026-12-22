"""Small, reusable contracts for selecting and checkpointing editorial batches."""

import math
import os
import re
import tempfile
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

import yaml

from execution_log import ExecutionLogger
from gauntlet_loop import validate_editorial_evidence, validate_review
from novelty_gate import load_published_topics, validate_novelty


CANONICAL_STAGES = [
    "research-topic",
    "brief_review_gauntlet",
    "write-post",
    "critique-post",
    "correction_gauntlet",
    "humanize_gauntlet",
]
# O lote termina em humanize_gauntlet: gera o draft em revisão (drafted).
# A aprovação (approved) é decisão humana no QA (qa-draft) e acontece junto
# com o agendamento; não é um stage do lote.
TERMINAL_STAGE = "humanize_gauntlet"
MAX_CYCLES_BY_STAGE = {"humanize_gauntlet": 3}
DEFAULT_STAGE_MAX_CYCLES = 5
PERSISTENCE_ORDER = ["artifact", "result", "state.yaml", "event", "manifest"]
DEFAULT_METRICS = {
    "queue_size": 0,
    "completed": 0,
    "blocked": 0,
    "cycles_per_stage": {},
    "reviewer_coverage": 0.0,
    "human_writing_conformity": 0.0,
    "time_to_approval": None,
}
VALID_STATE_STATUSES = {"running", "blocked", "completed"}


def max_cycles_for_stage(stage):
    if stage not in CANONICAL_STAGES:
        raise ValueError(f"unknown editorial stage: {stage}")
    return MAX_CYCLES_BY_STAGE.get(stage, DEFAULT_STAGE_MAX_CYCLES)


class TerminalIntegrityError(ValueError):
    """A completed topic is immutable, including when its evidence is corrupt."""

    def __init__(self, code, failure_reasons):
        self.code = code
        self.failure_reasons = failure_reasons
        super().__init__(f"{code}: terminal state cannot transition")

    def as_dict(self):
        return {
            "status": "terminal_integrity_error",
            "state_status": "completed",
            "code": self.code,
            "failure_reasons": self.failure_reasons,
        }


def _valid_id(value, prefix):
    separator = "[-_]" if prefix in {"run_", "topic_"} else "_"
    stem = prefix.rstrip("_-")
    return isinstance(value, str) and re.fullmatch(rf"{stem}{separator}[A-Za-z0-9_]+", value) is not None


def _queue_fingerprint(queue):
    immutable_queue = [
        {"topic_id": item.get("topic_id"), "position": item.get("position"), "score": item.get("score")}
        for item in queue
    ]
    payload = yaml.safe_dump(immutable_queue, sort_keys=True).encode()
    return "sha256:" + sha256(payload).hexdigest()


def _valid_relative_file(root, relative_path):
    if not _clean_relative_path(relative_path):
        return False
    candidate = (root / relative_path).resolve()
    return root in candidate.parents and candidate.is_file()


def _clean_relative_path(value):
    return (
        isinstance(value, str)
        and value
        and not Path(value).is_absolute()
        and all(part not in {".", ".."} for part in Path(value).parts)
    )


def _review_passes(review, artifact_path):
    if not _review_is_structural(review, artifact_path):
        return False
    return (
        review.get("artifact") == artifact_path
        and validate_review(review)["gate_passed"]
    )


def _review_is_structural(review, artifact_path):
    return isinstance(review, dict) and validate_review(review)["valid"] and review.get("artifact") == artifact_path


def _valid_commit_event(event, root=None):
    required = {
        "event_id", "phase", "idempotency_key", "stage", "cycle", "artifact_path",
        "result_path", "review_path", "committed_at", "result", "review",
    }
    if (not isinstance(event, dict) or set(event) != required or event.get("phase") != "commit"
            or not isinstance(event.get("event_id"), str)
            or re.fullmatch(r"evt_[0-9]{4}", event["event_id"]) is None):
        return False
    try:
        committed_at = datetime.fromisoformat(event["committed_at"])
    except (TypeError, ValueError):
        return False
    if committed_at.tzinfo is None or committed_at.utcoffset() is None:
        return False
    key = event["idempotency_key"]
    if (not isinstance(key, list) or len(key) != 4 or not _valid_id(key[0], "run_")
            or not _valid_id(key[1], "topic_") or key[2] not in CANONICAL_STAGES
            or isinstance(key[3], bool) or not isinstance(key[3], int) or key[3] < 1):
        return False
    if event["stage"] != key[2] or event["cycle"] != key[3]:
        return False
    if (not _clean_relative_path(event.get("artifact_path"))
            or event["result_path"] != _canonical_result_path(*key)):
        return False
    expected_review_path = str(_canonical_review_path(key[0], key[1], key[2], key[3]))
    legacy_review_path = str(_legacy_review_path(key[0], key[1], key[3]))
    if event["review_path"] not in {expected_review_path, legacy_review_path}:
        return False
    if (not isinstance(event["result"], dict)
            or event["result"].get("artifact") != event["artifact_path"]
            or not _review_passes(event["review"], event["artifact_path"])):
        return False
    if root is not None:
        try:
            return (_valid_relative_file(root, event["artifact_path"])
                    and _valid_relative_file(root, event["result_path"])
                    and _load_yaml(root / event["result_path"], "result") == event["result"]
                    and _valid_relative_file(root, event["review_path"])
                    and _load_yaml(root / event["review_path"], "review") == event["review"])
        except ValueError:
            return False
    return True


def _is_topic_blocked_event(event):
    """Recognize legacy block records that used the commit phase historically."""
    if not isinstance(event, dict) or event.get("type") != "topic_blocked" or event.get("phase") != "commit":
        return False
    key = event.get("idempotency_key")
    return (
        isinstance(key, list)
        and len(key) == 4
        and _valid_id(key[0], "run_")
        and _valid_id(key[1], "topic_")
        and key[2:] == ["blocked", 0]
    )


def _atomic_write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as handle:
        yaml.safe_dump(value, handle, sort_keys=False)
        temporary = handle.name
    os.replace(temporary, path)


def _atomic_write_bytes(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False) as handle:
        handle.write(value)
        temporary = handle.name
    os.replace(temporary, path)


def _topics_from_files(topics_dir):
    topics = {}
    for path in sorted(Path(topics_dir).glob("topics_*.yaml")):
        document = yaml.safe_load(path.read_text()) or {}
        for topic in document.get("topics", []):
            normalized = dict(topic)
            normalized["topic_id"] = normalized.get("topic_id", normalized.get("id"))
            if "score" not in normalized:
                normalized["score"] = (normalized.get("scores") or {}).get("total")
            if normalized["topic_id"]:
                topics[normalized["topic_id"]] = normalized
    return topics


def load_and_select_topics(backlog_path, topics_dir, selection):
    topics = _topics_from_files(topics_dir)
    backlog_ids = re.findall(r"topic_[A-Za-z0-9_]+", Path(backlog_path).read_text())
    eligible = {
        topic_id: topics[topic_id]
        for topic_id in backlog_ids
        if topic_id in topics and topics[topic_id].get("status") == "ready_for_research"
    }

    # Gate de novidade (fail-closed): um topic sem `novelty` válido não entra
    # no lote, mesmo que esteja no backlog como ready_for_research.
    published = load_published_topics(topics_dir)
    blocked = {
        topic_id: validate_novelty(topic, published)
        for topic_id, topic in eligible.items()
        if validate_novelty(topic, published)
    }
    for topic_id in blocked:
        eligible.pop(topic_id, None)

    if selection == "all":
        chosen_ids = sorted(eligible, key=lambda topic_id: (-eligible[topic_id]["score"], topic_id))
    elif selection.isdigit():
        count = int(selection)
        if count == 0:
            raise ValueError("numeric selection must be positive")
        ordered = sorted(eligible, key=lambda topic_id: (-eligible[topic_id]["score"], topic_id))
        chosen_ids = ordered[:count]
    else:
        chosen_ids = [topic_id.strip() for topic_id in selection.split(",") if topic_id.strip()]
        if len(chosen_ids) != len(set(chosen_ids)):
            raise ValueError("explicit selection contains duplicate topic ids")
        invalid = [
            topic_id
            for topic_id in chosen_ids
            if topic_id not in eligible
        ]
        if invalid:
            details = "; ".join(
                f"{topic_id}: {', '.join(blocked[topic_id])}"
                if topic_id in blocked
                else topic_id
                for topic_id in invalid
            )
            raise ValueError(f"invalid or non-ready topic ids: {details}")

    if not chosen_ids:
        if blocked:
            details = "; ".join(
                f"{topic_id}: {', '.join(problems)}"
                for topic_id, problems in sorted(blocked.items())
            )
            raise ValueError(f"selection must not be empty (bloqueados pelo gate de novidade: {details})")
        raise ValueError("selection must not be empty")

    return [dict(eligible[topic_id]) for topic_id in chosen_ids]


def freeze_manifest(runs_dir, run_id, selection, topics):
    path = Path(runs_dir) / run_id / "manifest.yaml"
    if path.exists():
        manifest = _load_manifest(path, run_id)
        if manifest.get("selection") != selection:
            raise ValueError("manifest selection is frozen and does not match requested selection")
        expected_queue = [
            {
                "topic_id": topic["topic_id"],
                "position": position,
                "status": "queued",
                "current_stage": "research-topic",
                "score": topic["score"],
            }
            for position, topic in enumerate(topics, start=1)
        ]
        if _queue_fingerprint(manifest["queue"]) != _queue_fingerprint(expected_queue):
            raise ValueError("manifest queue is frozen and does not match requested queue")
        return manifest

    manifest = {
        "contract_version": "1",
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "selection": selection,
        "queue_frozen": True,
        "queue": [
            {
                "topic_id": topic["topic_id"],
                "position": position,
                "status": "queued",
                "current_stage": "research-topic",
                "score": topic["score"],
            }
            for position, topic in enumerate(topics, start=1)
        ],
        "topics": {},
        "metrics": {**DEFAULT_METRICS, "queue_size": len(topics)},
    }
    manifest["queue_fingerprint"] = _queue_fingerprint(manifest["queue"])
    _atomic_write(path, manifest)
    return manifest


def freeze_recovered_run(
    runs_dir, new_run_id, source_run_id, topic_id, reason,
    source_manifest, source_state, source_events, blocked_stage, *, confirm,
):
    """Create an immutable, lineage-linked run starting at a blocked stage."""
    runs_input = Path(runs_dir)
    if runs_input.is_symlink():
        raise ValueError("recovery runs directory must not be a symlink")
    runs = runs_input.resolve()
    if (not isinstance(confirm, bool) or confirm is not True):
        raise ValueError("explicit recovery confirmation is required")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("recovery reason must be non-empty")
    if (not _valid_id(new_run_id, "run_") or not _valid_id(source_run_id, "run_")
            or not _valid_id(topic_id, "topic_") or new_run_id == source_run_id):
        raise ValueError("recovery identities are invalid")
    if blocked_stage not in CANONICAL_STAGES:
        raise ValueError("recovery stage is not canonical")

    root = runs.parent
    source_dir = runs / source_run_id
    source_manifest_path = source_dir / "manifest.yaml"
    source_state_path = source_dir / "topics" / topic_id / "state.yaml"
    source_events_path = source_dir / "events.yaml"
    destination = runs / new_run_id
    for path in (runs, source_dir, source_manifest_path, source_state_path, source_events_path):
        if path.is_symlink():
            raise ValueError("recovery source paths must not be symlinks")
    if not source_dir.is_dir() or destination.exists() or destination.is_symlink():
        raise ValueError("recovery source is missing or destination is occupied")
    for path in (source_manifest_path, source_state_path, source_events_path):
        relative = path.relative_to(source_dir)
        component = source_dir
        if any((component := component / part).is_symlink() for part in relative.parts):
            raise ValueError("recovery source paths must not contain symlinks")

    persisted_manifest = _load_manifest(source_manifest_path, source_run_id)
    persisted_state = _load_yaml(source_state_path, "source state")
    persisted_events = _load_events(source_events_path)["events"]
    if (persisted_manifest != source_manifest or persisted_state != source_state
            or persisted_events != source_events):
        raise ValueError("recovery source snapshot is divergent")

    queue_items = [
        item for item in persisted_manifest["queue"]
        if item.get("topic_id") == topic_id
    ]
    if len(queue_items) != 1:
        raise ValueError("recovery topic must occur exactly once in source queue")
    source_item = queue_items[0]
    if (source_item.get("status") != "blocked"
            or source_item.get("current_stage") != blocked_stage
            or persisted_state.get("status") != "blocked"
            or persisted_state.get("current_stage") != blocked_stage
            or persisted_state.get("run_id") != source_run_id
            or persisted_state.get("topic_id") != topic_id):
        raise ValueError("source topic is not terminally blocked at the requested stage")
    blocking_events = [
        event for event in persisted_events
        if isinstance(event, dict)
        and event.get("type") == "topic_blocked"
        and event.get("phase") == "commit"
        and event.get("idempotency_key") == [source_run_id, topic_id, "blocked", 0]
    ]
    if len(blocking_events) != 1 or blocking_events[0].get("stage") != blocked_stage:
        raise ValueError("source run lacks a unique blocked-stage event")

    blocked_index = CANONICAL_STAGES.index(blocked_stage)
    completed = persisted_state.get("completed_stages")
    expected_prefix = CANONICAL_STAGES[:blocked_index]
    if completed != expected_prefix:
        raise ValueError("blocked source does not have the canonical approved prefix")

    inherited_events = []
    inherited_checkpoints = []
    for stage in expected_prefix:
        matching = [
            event for event in persisted_events
            if isinstance(event, dict)
            and event.get("phase") == "commit"
            and event.get("idempotency_key", [])[:3] == [source_run_id, topic_id, stage]
        ]
        for event in matching:
            for field in ("artifact_path", "result_path", "review_path"):
                if not _clean_relative_path(event.get(field)):
                    raise ValueError("recovery source event path is invalid")
                component = root
                if any((component := component / part).is_symlink()
                       for part in Path(event[field]).parts):
                    raise ValueError("recovery source evidence must not contain symlinks")
        if len(matching) != 1 or not _valid_commit_event(matching[0], root):
            raise ValueError(f"source prefix has no unique valid commit for {stage}")
        event = matching[0]
        if not _review_passes(event["review"], event["artifact_path"]):
            raise ValueError(f"source prefix review is not approved for {stage}")
        inherited_events.append(event)

    if expected_prefix:
        checkpoint = persisted_state.get("checkpoint")
        last_stage = expected_prefix[-1]
        last_event = inherited_events[-1]
        if (
            not isinstance(checkpoint, dict)
            or checkpoint.get("stage") != last_stage
            or checkpoint.get("result") != last_event["result"]
            or checkpoint.get("review") != last_event["review"]
            or checkpoint.get("last_artifact") != last_event["artifact_path"]
        ):
            raise ValueError("source checkpoint does not match the approved prefix")
        running_source_state = deepcopy(persisted_state)
        running_source_state.update(status="running", current_stage=blocked_stage)
        if not checkpoint_valid(running_source_state, root):
            raise ValueError("source checkpoint is invalid")
    elif persisted_state.get("checkpoint") is not None:
        raise ValueError("source state has a checkpoint without a completed prefix")

    source_score = source_item.get("score")
    if (isinstance(source_score, bool) or not isinstance(source_score, (int, float))
            or not math.isfinite(source_score)):
        raise ValueError("source queue score is invalid")

    with tempfile.TemporaryDirectory(prefix=".recovery-", dir=runs) as staging_root:
        staging_runs = Path(staging_root)
        staged_run = staging_runs / new_run_id
        imported_events = []
        imported_metadata = []
        for index, source_event in enumerate(inherited_events, start=1):
            stage = source_event["stage"]
            cycle = source_event["cycle"]
            key = [new_run_id, topic_id, stage, cycle]
            result_path = _canonical_result_path(*key)
            review_path = str(_canonical_review_path(*key))
            result = deepcopy(source_event["result"])
            review = deepcopy(source_event["review"])
            _atomic_write(staged_run / result_path.removeprefix(f"runs/{new_run_id}/"), result)
            _atomic_write(staged_run / review_path.removeprefix(f"runs/{new_run_id}/"), review)
            imported = {
                "event_id": f"evt_{index:04d}",
                "phase": "commit",
                "idempotency_key": key,
                "stage": stage,
                "cycle": cycle,
                "artifact_path": source_event["artifact_path"],
                "result_path": result_path,
                "review_path": review_path,
                "committed_at": source_event["committed_at"],
                "result": result,
                "review": review,
            }
            imported_events.append(imported)
            artifact_bytes = (root / source_event["artifact_path"]).read_bytes()
            result_bytes = (root / source_event["result_path"]).read_bytes()
            review_bytes = (root / source_event["review_path"]).read_bytes()
            imported_metadata.append({
                "stage": stage,
                "cycle": cycle,
                "source_event_id": source_event["event_id"],
                "source_result_path": source_event["result_path"],
                "source_review_path": source_event["review_path"],
                "artifact_fingerprint": "sha256:" + sha256(artifact_bytes).hexdigest(),
                "result_fingerprint": "sha256:" + sha256(result_bytes).hexdigest(),
                "review_fingerprint": "sha256:" + sha256(review_bytes).hexdigest(),
            })

        queue = [{
            "topic_id": topic_id,
            "position": 1,
            "status": "running",
            "current_stage": blocked_stage,
            "score": source_score,
        }]
        manifest = {
            "contract_version": "1",
            "run_id": new_run_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "selection": topic_id,
            "queue_frozen": True,
            "queue": queue,
            "topics": {},
            "metrics": {**DEFAULT_METRICS, "queue_size": 1},
            "queue_fingerprint": _queue_fingerprint(queue),
            "recovered_from": source_run_id,
            "recovery": {
                "recovered_from": source_run_id,
                "topic_id": topic_id,
                "blocked_stage": blocked_stage,
                "restart_stage": blocked_stage,
                "reason": reason.strip(),
                "confirmed": True,
                "inherited_checkpoints": imported_metadata,
            },
        }
        inherited_reviews = [event["review"] for event in imported_events]
        coverages = [
            review["coverage"] for review in inherited_reviews
            if isinstance(review.get("coverage"), (int, float))
        ]
        human_coverages = [
            event["review"]["coverage"] for event in imported_events
            if event["stage"] == "humanize_gauntlet"
            and isinstance(event["review"].get("coverage"), (int, float))
        ]
        cycles_per_stage = {}
        for event in imported_events:
            stage = event["stage"]
            cycles_per_stage[stage] = max(
                cycles_per_stage.get(stage, 0), event["cycle"],
            )
        manifest["metrics"]["reviewer_coverage"] = (
            sum(coverages) / len(coverages) if coverages else 0.0
        )
        manifest["metrics"]["human_writing_conformity"] = (
            sum(human_coverages) / len(human_coverages) if human_coverages else 0.0
        )
        manifest["metrics"]["cycles_per_stage"] = cycles_per_stage
        recovered_state = {
            "contract_version": "1",
            "run_id": new_run_id,
            "topic_id": topic_id,
            "status": "running",
            "current_stage": blocked_stage,
            "completed_stages": list(expected_prefix),
        }
        if expected_prefix:
            checkpoint = deepcopy(persisted_state["checkpoint"])
            last_event = imported_events[-1]
            checkpoint["result_path"] = last_event["result_path"]
            checkpoint["review_path"] = last_event["review_path"]
            checkpoint["paths"] = [
                last_event["artifact_path"],
                last_event["result_path"],
                last_event["review_path"],
            ]
            recovered_state["checkpoint"] = checkpoint

        _atomic_write(staged_run / "manifest.yaml", manifest)
        _atomic_write(staged_run / "events.yaml", {
            "contract_version": "1",
            "events": imported_events,
        })
        _atomic_write(
            staged_run / "topics" / topic_id / "state.yaml",
            recovered_state,
        )
        os.replace(staged_run, destination)
    return manifest


def checkpoint_valid(state, workspace_root, *, artifact_bytes=None):
    checkpoint = state.get("checkpoint", {})
    if (state.get("contract_version") != "1" or not _valid_id(state.get("run_id"), "run_")
            or not _valid_id(state.get("topic_id"), "topic_")):
        return False
    result = checkpoint.get("result")
    if not isinstance(result, dict) or not result or not checkpoint.get("last_artifact"):
        return False
    if (
        isinstance(checkpoint.get("cycle"), bool)
        or not isinstance(checkpoint.get("cycle"), int)
        or checkpoint["cycle"] < 1
    ):
        return False
    fingerprint = checkpoint.get("input_fingerprint", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", fingerprint):
        return False
    stage = checkpoint.get("stage")
    if (not checkpoint.get("saved_at") or stage not in CANONICAL_STAGES
            or stage not in state.get("completed_stages", [])
            or state.get("status") not in VALID_STATE_STATUSES
            or not isinstance(state.get("completed_stages"), list)
            or any(item not in CANONICAL_STAGES for item in state["completed_stages"])):
        return False
    expected_current = None if stage == CANONICAL_STAGES[-1] else CANONICAL_STAGES[CANONICAL_STAGES.index(stage) + 1]
    if state.get("status") == "completed" and expected_current is not None:
        return False
    if state.get("status") == "running" and state.get("current_stage") != expected_current:
        return False
    if state.get("status") == "blocked" and state.get("current_stage") != stage:
        return False
    if result.get("artifact") != checkpoint.get("last_artifact"):
        return False
    root = Path(workspace_root).resolve()
    expected_review_path = str(_canonical_review_path(
        state["run_id"], state["topic_id"], stage, checkpoint["cycle"]
    ))
    legacy_review_path = str(_legacy_review_path(
        state["run_id"], state["topic_id"], checkpoint["cycle"]
    ))
    if checkpoint.get("result_path") != _canonical_result_path(
        state["run_id"], state["topic_id"], stage, checkpoint["cycle"]
    ) or checkpoint.get("review_path") not in {expected_review_path, legacy_review_path}:
        return False
    paths = checkpoint.get("paths")
    if paths != [checkpoint["last_artifact"], checkpoint["result_path"], checkpoint["review_path"]]:
        return False
    paths = [checkpoint["last_artifact"], *paths[1:]]
    for relative_path in paths:
        if not _clean_relative_path(relative_path):
            return False
        candidate = (root / relative_path).resolve()
        if root not in candidate.parents or not candidate.is_file():
            return False
    result_path = checkpoint.get("result_path")
    expected_result_path = _canonical_result_path(
        state["run_id"], state["topic_id"], checkpoint["stage"], checkpoint["cycle"]
    )
    if result_path != expected_result_path or Path(result_path).is_absolute():
        return False
    result_file = (root / result_path).resolve()
    if root not in result_file.parents or not result_file.is_file():
        return False
    try:
        if _load_yaml(result_file, "result") != checkpoint["result"]:
            return False
    except ValueError:
        return False
    if artifact_bytes is None:
        artifact_bytes = (root / checkpoint["last_artifact"]).read_bytes()
    if fingerprint != "sha256:" + sha256(artifact_bytes).hexdigest():
        return False
    review_path_value = (root / checkpoint["review_path"]).resolve()
    try:
        review = _load_yaml(review_path_value, "review")
        if review != checkpoint.get("review") or not _review_passes(review, checkpoint["last_artifact"]):
            return False
    except ValueError:
        return False
    return True


def _transition_backup(root, runs_dir, run_id, topic_id, state, events):
    """Return validated prior bytes for the single in-flight same-path transition."""
    checkpoint = state.get("checkpoint", {})
    if not isinstance(checkpoint, dict):
        return None
    following = CANONICAL_STAGES.index(checkpoint.get("stage")) + 1 if checkpoint.get("stage") in CANONICAL_STAGES else len(CANONICAL_STAGES)
    if following >= len(CANONICAL_STAGES):
        return None
    stage = CANONICAL_STAGES[following]
    intents = [e for e in events if e.get("phase") == "intent"
               and e.get("idempotency_key", [])[:3] == [run_id, topic_id, stage]]
    if not intents:
        return None
    if len(intents) != 1:
        raise ValueError("pending stage intent is divergent")
    intent = intents[0]
    backup_path = intent.get("previous_artifact_backup")
    expected_path = f"runs/{run_id}/topics/{topic_id}/backups/{stage}-cycle-{intent.get('cycle', 0):02d}.bin"
    if (intent.get("artifact_path") != checkpoint.get("last_artifact")
            or backup_path != expected_path
            or intent.get("previous_artifact_fingerprint") != checkpoint.get("input_fingerprint")
            or not _valid_relative_file(root, backup_path)):
        raise ValueError("same-path transition backup is missing or divergent")
    previous = (root / backup_path).read_bytes()
    current = (root / checkpoint["last_artifact"]).read_bytes()
    if ("sha256:" + sha256(previous).hexdigest() != checkpoint.get("input_fingerprint")
            or "sha256:" + sha256(current).hexdigest() != intent.get("artifact_fingerprint")):
        raise ValueError("same-path transition artifacts are divergent")
    return previous


def _prior_stage_proves_artifact_evolution(
    root, runs_dir, run_id, topic_id, stage, artifact_path, state=None
):
    """Prove that a differing artifact is the same topic's immediate prior checkpoint."""
    if stage not in CANONICAL_STAGES or CANONICAL_STAGES.index(stage) == 0:
        return False
    root = Path(root).resolve()
    if not _clean_relative_path(artifact_path):
        return False
    component = root
    for part in Path(artifact_path).parts:
        component = component / part
        if component.is_symlink():
            return False
    if not _valid_relative_file(root, artifact_path):
        return False
    state_file = state_path(runs_dir, run_id, topic_id)
    try:
        prior = state if state is not None else _load_yaml(state_file, "state")
        previous_stage = CANONICAL_STAGES[CANONICAL_STAGES.index(stage) - 1]
        checkpoint = prior.get("checkpoint", {})
        if (prior.get("run_id") != run_id or prior.get("topic_id") != topic_id
                or checkpoint.get("stage") != previous_stage
                or checkpoint.get("last_artifact") != artifact_path
                or prior.get("completed_stages") != CANONICAL_STAGES[:CANONICAL_STAGES.index(stage)]
                or not checkpoint_valid(prior, root)):
            return False
        events = _load_events(event_path(runs_dir, run_id))["events"]
        key = [run_id, topic_id, previous_stage, checkpoint["cycle"]]
        matching = [event for event in events
                    if event.get("phase") == "commit" and event.get("idempotency_key") == key]
        if (len(matching) != 1 or not _valid_commit_event(matching[0], root)
                or matching[0].get("artifact_path") != artifact_path
                or matching[0].get("result") != checkpoint.get("result")
                or matching[0].get("review") != checkpoint.get("review")):
            return False
        return True
    except (OSError, TypeError, ValueError, KeyError):
        return False


def _completed_integrity_reasons(state, queue_item, workspace_root, events):
    reasons = []
    root = Path(workspace_root).resolve()
    checkpoint = state.get("checkpoint") if isinstance(state, dict) else None

    if not isinstance(checkpoint, dict) or not checkpoint_valid(state, root):
        reasons.append({
            "code": "completed_checkpoint_invalid",
            "message": "completed state checkpoint is missing or divergent",
            "paths": checkpoint.get("paths", []) if isinstance(checkpoint, dict) else [],
        })
    if not isinstance(queue_item, dict) or queue_item.get("status") != "completed" or queue_item.get("current_stage") is not None:
        reasons.append({
            "code": "completed_manifest_divergence",
            "message": "completed state does not match the terminal manifest entry",
            "paths": [],
        })

    if isinstance(checkpoint, dict):
        key = list(idempotency_key(
            state.get("run_id"), state.get("topic_id"),
            checkpoint.get("stage"), checkpoint.get("cycle"),
        ))
        matching = [
            event for event in events
            if isinstance(event, dict) and event.get("phase") == "commit"
            and event.get("idempotency_key") == key
        ]
        if len(matching) != 1 or not _valid_commit_event(matching[0], root):
            reasons.append({
                "code": "completed_commit_invalid",
                "message": "completed state has no single valid canonical commit",
                "paths": [checkpoint.get("result_path"), checkpoint.get("review_path")],
            })
        elif (matching[0].get("result") != checkpoint.get("result")
              or matching[0].get("review") != checkpoint.get("review")
              or matching[0].get("artifact_path") != checkpoint.get("last_artifact")
              or matching[0].get("result_path") != checkpoint.get("result_path")
              or matching[0].get("review_path") != checkpoint.get("review_path")):
            reasons.append({
                "code": "completed_commit_divergence",
                "message": "completed commit does not match the checkpoint payload",
                "paths": [checkpoint.get("last_artifact"), checkpoint.get("result_path"), checkpoint.get("review_path")],
            })
    return reasons


def _raise_for_completed_state(state, queue_item, workspace_root, events):
    reasons = _completed_integrity_reasons(state, queue_item, workspace_root, events)
    if reasons:
        raise TerminalIntegrityError("completed_state_integrity", reasons)
    raise TerminalIntegrityError("terminal_state", [{
        "code": "terminal_state",
        "message": "terminal state cannot transition",
        "paths": [],
    }])


def resume_stage(state):
    completed_stages = state.get("completed_stages", [])
    completed = set(completed_stages)
    remaining = [stage for stage in CANONICAL_STAGES if stage not in completed]

    if state.get("status") == "completed" and remaining:
        raise TerminalIntegrityError("completed_state_integrity", [{
            "code": "completed_stages_incomplete",
            "message": "completed state still has stages remaining",
            "paths": [],
        }])

    if not remaining:
        if (
            state.get("status") != "completed"
            or state.get("current_stage") is not None
            or completed_stages != CANONICAL_STAGES
        ):
            raise TerminalIntegrityError("completed_state_integrity", [{
                "code": "completed_terminal_state_invalid",
                "message": "all stages are terminalized but completed state is inconsistent",
                "paths": [],
            }])
        return {
            "status": "already_complete",
            "result": "already_complete",
            "run_id": state.get("run_id"),
            "topic_id": state.get("topic_id"),
        }

    return remaining[0]


def batch_terminal_result(queue):
    """Return a side-effect-free terminal result when the frozen queue is done."""
    if not isinstance(queue, list):
        raise ValueError("queue must be a list")
    if not queue or all(
        isinstance(item, dict)
        and item.get("status") == "completed"
        and item.get("current_stage") is None
        for item in queue
    ):
        return {"status": "completed", "result": "completed", "queue_size": len(queue)}
    return None


def idempotency_key(run_id, topic_id, stage, cycle):
    return run_id, topic_id, stage, cycle


def _load_manifest(manifest_path, run_id):
    try:
        manifest = yaml.safe_load(manifest_path.read_text())
    except (FileNotFoundError, yaml.YAMLError) as exc:
        raise ValueError("manifest is corrupt or missing") from exc
    if not isinstance(manifest, dict) or manifest.get("contract_version") != "1":
        raise ValueError("manifest contract_version must be 1")
    if (manifest.get("run_id") != run_id or not _valid_id(run_id, "run_")
            or not manifest.get("queue_frozen") or not isinstance(manifest.get("queue"), list)
            or manifest.get("queue_fingerprint") != _queue_fingerprint(manifest["queue"])):
        raise ValueError("manifest ids or frozen queue are invalid")
    for position, item in enumerate(manifest["queue"], start=1):
        if (not isinstance(item, dict) or not _valid_id(item.get("topic_id"), "topic_")
                or item.get("position") != position or item.get("status") not in {"queued", "running", "blocked", "completed"}
                or item.get("current_stage") not in CANONICAL_STAGES + [None]):
            raise ValueError("manifest frozen queue is invalid")
    return manifest


def _load_events(events_path):
    if not events_path.exists():
        return {"contract_version": "1", "events": []}
    try:
        events = yaml.safe_load(events_path.read_text())
    except yaml.YAMLError as exc:
        raise ValueError("events are corrupt") from exc
    if not isinstance(events, dict) or events.get("contract_version") != "1" or not isinstance(events.get("events"), list):
        raise ValueError("events are invalid")
    return events


def _load_yaml(path, label):
    try:
        value = yaml.safe_load(path.read_text())
    except (FileNotFoundError, yaml.YAMLError) as exc:
        raise ValueError(f"{label} is corrupt or missing") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} is invalid")
    return value


def _canonical_result_path(run_id, topic_id, stage, cycle):
    return str(Path("runs") / run_id / "topics" / topic_id / "results" / f"{stage}-cycle-{cycle:02d}.yaml")


def _valid_review(review, artifact_path):
    return _review_passes(review, artifact_path)


def _update_metrics(manifest, events, root):
    metrics = manifest.setdefault("metrics", {**DEFAULT_METRICS, "queue_size": len(manifest["queue"])})
    valid_events = [event for event in events if _valid_commit_event(event, root)]
    reviews = [event["review"] for event in valid_events]
    coverages = [review["coverage"] for review in reviews if isinstance(review.get("coverage"), (int, float))]
    metrics["reviewer_coverage"] = sum(coverages) / len(coverages) if coverages else 0.0
    human = [
        event["review"]["coverage"] for event in valid_events
        if event.get("stage") == "humanize_gauntlet"
        and isinstance(event["review"].get("coverage"), (int, float))
    ]
    metrics["human_writing_conformity"] = sum(human) / len(human) if human else 0.0
    committed_cycles = {
        event.get("stage"): event.get("cycle")
        for event in valid_events
    }
    metrics["cycles_per_stage"] = {
        stage: max(
            event["cycle"]
            for event in valid_events
            if event.get("stage") == stage
        )
        for stage in committed_cycles
    }
    approval = next((event for event in valid_events if event.get("stage") == TERMINAL_STAGE), None)
    if approval:
        try:
            started = datetime.fromisoformat(manifest["created_at"])
            finished = datetime.fromisoformat(approval["committed_at"])
            seconds = max(0, int((finished - started).total_seconds()))
            metrics["time_to_approval"] = f"PT{seconds}S"
        except (KeyError, TypeError, ValueError):
            metrics["time_to_approval"] = None


def continue_after_failure(
    runs_dir, workspace_root, run_id, topic_id, error, *,
    artifact_fingerprint=None, review=None, feedback=None, cycle_count=0,
    failure_reasons=None,
):
    manifest_path = Path(runs_dir) / run_id / "manifest.yaml"
    manifest = _load_manifest(manifest_path, run_id)
    item = next((item for item in manifest["queue"] if item["topic_id"] == topic_id), None)
    if item is None:
        raise ValueError("topic is not in manifest")
    state_file = state_path(runs_dir, run_id, topic_id)
    state = _load_yaml(state_file, "state") if state_file.exists() else {
        "contract_version": "1", "run_id": run_id, "topic_id": topic_id,
        "completed_stages": [],
    }
    if state.get("status") == "completed":
        try:
            events = _load_events(event_path(runs_dir, run_id))["events"]
        except ValueError as exc:
            raise TerminalIntegrityError("completed_state_integrity", [{
                "code": "completed_events_invalid", "message": str(exc), "paths": [str(event_path(runs_dir, run_id))],
            }]) from exc
        _raise_for_completed_state(state, item, workspace_root, events)
    if (state.get("contract_version") != "1" or state.get("run_id") != run_id
            or state.get("topic_id") != topic_id):
        raise ValueError("state ids are invalid")
    if state.get("status") == "blocked" and state.get("current_stage") not in CANONICAL_STAGES:
        raise ValueError("blocked current_stage is invalid")
    checkpoint = state.get("checkpoint", {})
    state.update(
        status="blocked",
        current_stage=state.get("current_stage") or checkpoint.get("stage") or item.get("current_stage"),
        failure={"error": error, "failure_reasons": failure_reasons or [{"code": "stage_failure", "message": error}]},
        artifact_fingerprint=artifact_fingerprint or checkpoint.get("input_fingerprint"),
        last_review=review if review is not None else state.get("last_review"),
        feedback=feedback if feedback is not None else state.get("feedback", []),
        cycle_count=cycle_count or state.get("cycle_count") or checkpoint.get("cycle", 0),
    )
    if state["status"] == "blocked" and state.get("current_stage") not in CANONICAL_STAGES:
        raise ValueError("blocked current_stage is invalid")
    _atomic_write(state_file, state)
    events_path = event_path(runs_dir, run_id)
    events = _load_events(events_path)
    key = list(idempotency_key(run_id, topic_id, "blocked", 0))
    if not any(event.get("idempotency_key") == key and event.get("phase") == "commit" for event in events["events"]):
        events["events"].append({
            "event_id": f"evt_{len(events['events']) + 1:04d}",
            "type": "topic_blocked", "phase": "commit", "idempotency_key": key,
            "error": error, "artifact_fingerprint": state.get("artifact_fingerprint"),
            "last_review": state.get("last_review"), "feedback": state.get("feedback", []),
            "failure_reasons": state["failure"].get("failure_reasons", []),
            "cycle_count": state.get("cycle_count", 0),
            "stage": state.get("current_stage") or checkpoint.get("stage") or item.get("current_stage"),
            "current_stage": state.get("current_stage") or checkpoint.get("stage") or item.get("current_stage"),
        })
        _atomic_write(events_path, events)
    item.update(status="blocked", current_stage=state.get("current_stage"), error=error)
    metrics = manifest.setdefault("metrics", {**DEFAULT_METRICS, "queue_size": len(manifest["queue"])})
    metrics["queue_size"] = len(manifest["queue"])
    metrics["completed"] = sum(entry["status"] == "completed" for entry in manifest["queue"])
    metrics["blocked"] = sum(entry["status"] == "blocked" for entry in manifest["queue"])
    _update_metrics(manifest, events["events"], workspace_root)
    _atomic_write(manifest_path, manifest)
    return [entry["topic_id"] for entry in manifest["queue"] if entry["status"] == "queued"]


def event_path(runs_dir, run_id):
    return Path(runs_dir) / run_id / "events.yaml"


def state_path(runs_dir, run_id, topic_id):
    return Path(runs_dir) / run_id / "topics" / topic_id / "state.yaml"


def _legacy_review_path(run_id, topic_id, cycle):
    return Path("runs") / run_id / "topics" / topic_id / "reviews" / f"cycle-{cycle:02d}.yaml"


def _canonical_review_path(run_id, topic_id, stage, cycle):
    return Path("runs") / run_id / "topics" / topic_id / "reviews" / f"{stage}-cycle-{cycle:02d}.yaml"


def review_path(runs_dir, run_id, topic_id, cycle, stage=None):
    if stage is None:
        # Backward compatibility for callers inspecting legacy run folders.
        relative = _legacy_review_path(run_id, topic_id, cycle)
    else:
        relative = _canonical_review_path(run_id, topic_id, stage, cycle)
    return Path(runs_dir) / relative.relative_to("runs")


def _blocked_partial_cycle(
    runs_dir, workspace_root, run_id, topic_id, stage, cycle, reasons,
):
    continue_after_failure(
        runs_dir,
        workspace_root,
        run_id,
        topic_id,
        "partial cycle recovery is unsafe",
        feedback=[],
        cycle_count=cycle,
        failure_reasons=reasons,
    )
    return {
        "status": "blocked",
        "failure_reasons": reasons,
        "last_artifact": None,
        "cycle_count": cycle,
    }


def persist_stage(
    runs_dir,
    workspace_root,
    run_id,
    topic_id,
    stage,
    cycle,
    artifact_path,
    artifact_content,
    result,
    review,
    usage=None,
):
    if not _valid_id(run_id, "run_") or not _valid_id(topic_id, "topic_"):
        raise ValueError("run or topic id is invalid")
    if stage not in CANONICAL_STAGES:
        raise ValueError(f"unknown stage: {stage}")
    if not _clean_relative_path(artifact_path):
        raise ValueError("artifact path must be clean relative path")
    if not _review_is_structural(review, artifact_path):
        raise ValueError("review is invalid")
    if (artifact_path.startswith(("research/briefs/", "content/drafts/"))
            and isinstance(artifact_content, str) and len(artifact_content) >= 500):
        evidence_check = validate_editorial_evidence(review, artifact_content, artifact_path)
        if not evidence_check["valid"]:
            raise ValueError("editorial review evidence gate failed: " + "; ".join(evidence_check["errors"]))
    if not _review_passes(review, artifact_path):
        raise ValueError("review quality gate failed")
    if not isinstance(result, dict) or result.get("artifact") != artifact_path:
        raise ValueError("result artifact is invalid")
    stage_result = dict(result)
    if usage is not None:
        if not isinstance(usage, dict):
            raise ValueError("usage must be an object")
        allowed_usage = {"model", "input_tokens", "output_tokens", "cached_input_tokens"}
        if set(usage) - allowed_usage:
            raise ValueError("usage contains unsupported fields")
        for field in allowed_usage - {"model"}:
            value = usage.get(field)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                raise ValueError(f"usage.{field} must be a non-negative integer")
        if "model" in usage and (not isinstance(usage["model"], str) or not usage["model"].strip()):
            raise ValueError("usage.model must be a non-empty string")
        stage_result["usage"] = dict(usage)
    root = Path(workspace_root).resolve()
    artifact = (root / artifact_path).resolve()
    if root not in artifact.parents:
        raise ValueError("artifact path must stay inside workspace")
    manifest_path = Path(runs_dir) / run_id / "manifest.yaml"
    manifest = _load_manifest(manifest_path, run_id)
    queue_item = next((item for item in manifest["queue"] if item["topic_id"] == topic_id), None)
    if queue_item is None:
        raise ValueError("manifest ids do not match stage")
    state_file = state_path(runs_dir, run_id, topic_id)
    state = _load_yaml(state_file, "state") if state_file.exists() else {
        "contract_version": "1", "run_id": run_id, "topic_id": topic_id,
        "status": "running", "current_stage": queue_item.get("current_stage", "research-topic"),
        "completed_stages": [],
    }
    if (state.get("contract_version") != "1" or state.get("run_id") != run_id
            or state.get("topic_id") != topic_id):
        raise ValueError("state ids are invalid")
    if state.get("status") not in {None, *VALID_STATE_STATUSES}:
        raise ValueError("state status is invalid")
    events = event_path(runs_dir, run_id)
    if state.get("status") == "completed":
        _raise_for_completed_state(state, queue_item, root, _load_events(events)["events"])
    if state.get("status") == "blocked":
        raise ValueError("terminal state cannot transition")
    existing = _load_events(events)
    if any(
        event.get("phase") == "commit"
        and not _is_topic_blocked_event(event)
        and not _valid_commit_event(event)
        for event in existing["events"]
    ):
        raise ValueError("event commit is invalid")
    key = list(idempotency_key(run_id, topic_id, stage, cycle))
    result_file = Path(runs_dir) / run_id / "topics" / topic_id / "results" / f"{stage}-cycle-{cycle:02d}.yaml"
    result_relative = _canonical_result_path(run_id, topic_id, stage, cycle)
    review_file = review_path(runs_dir, run_id, topic_id, cycle, stage=stage)
    review_relative = str(review_file.resolve().relative_to(root))
    pending_intent = next(
        (event for event in existing["events"] if event.get("idempotency_key") == key and event.get("phase") == "intent"),
        None,
    )
    # Resume legacy intents using their original review path. New stages always
    # use a stage-qualified path so cycle-01 from one stage cannot collide with
    # cycle-01 from another stage.
    legacy_review_file = review_path(runs_dir, run_id, topic_id, cycle)
    legacy_review_relative = str(legacy_review_file.resolve().relative_to(root))
    if pending_intent and pending_intent.get("review_path") == legacy_review_relative:
        review_file = legacy_review_file
        review_relative = legacy_review_relative
    expected_intent = {
        "idempotency_key": key, "stage": stage, "cycle": cycle,
        "artifact_path": artifact_path, "result_path": result_relative,
        "review_path": review_relative, "result": stage_result, "review": review,
        "artifact_fingerprint": "sha256:" + sha256(str(artifact_content).encode()).hexdigest(),
    }
    if pending_intent:
        intent_paths = ("idempotency_key", "stage", "cycle", "artifact_path", "result_path", "review_path")
        if pending_intent.get("artifact_path") not in {None, artifact_path}:
            raise ValueError("intent path or payload is divergent")
        if any(name not in pending_intent for name in intent_paths):
            return _blocked_partial_cycle(
                runs_dir, root, run_id, topic_id, stage, cycle,
                [{"code": "intent_incomplete", "message": "intent is missing canonical cycle fields",
                  "paths": []}],
            )
        if any(pending_intent.get(name) != expected_intent[name] for name in intent_paths):
            raise ValueError("intent path or payload is divergent")
        if any(pending_intent.get(name) != expected_intent[name] for name in ("result", "review")):
            return _blocked_partial_cycle(
                runs_dir, root, run_id, topic_id, stage, cycle,
                [{"code": "intent_payload_divergence", "message": "intent payload differs from the requested cycle",
                  "paths": [result_relative, review_relative]}],
            )
    pending_paths = [artifact, result_file, review_file]
    temporary_paths = sorted({
        path
        for parent in {path.parent for path in pending_paths}
        for path in parent.glob("*.tmp")
        if path.is_file()
    })
    if temporary_paths:
        return _blocked_partial_cycle(
            runs_dir, root, run_id, topic_id, stage, cycle,
            [{"code": "temporary_file_present", "message": "temporary checkpoint file requires manual inspection",
              "paths": [str(path.relative_to(root)) for path in temporary_paths]}],
        )
    for event in existing["events"]:
        if event.get("idempotency_key") == key and event.get("phase") == "commit":
            if pending_intent is None:
                return _blocked_partial_cycle(
                    runs_dir, root, run_id, topic_id, stage, cycle,
                    [{"code": "commit_without_intent", "message": "commit event has no matching intent", "paths": []}],
                )
            expected_paths = {
                "artifact_path": artifact_path,
                "result_path": result_relative,
                "review_path": review_relative,
            }
            if any(event.get(name) != value for name, value in expected_paths.items()):
                raise ValueError("checkpoint is divergent")
            stored_result = _load_yaml(root / event["result_path"], "result")
            stored_review = _load_yaml(root / event["review_path"], "review")
            if (stored_result != stage_result or stored_review != review or event.get("result") != stage_result
                    or event.get("review") != review):
                raise ValueError("checkpoint payload is divergent")
            state = _load_yaml(state_file, "state")
            if not checkpoint_valid(state, root) or state["checkpoint"].get("stage") != stage:
                raise ValueError("checkpoint fingerprint is divergent")
            return manifest
    expected_stage = state.get("current_stage", queue_item.get("current_stage"))
    if stage != expected_stage:
        raise ValueError("stage does not match current_stage")
    if any(prerequisite not in state.get("completed_stages", []) for prerequisite in CANONICAL_STAGES[:CANONICAL_STAGES.index(stage)]):
        raise ValueError("stage prerequisites are incomplete")
    existing_paths = []
    replace_prior_artifact = False
    for path in pending_paths:
        if not path.exists():
            continue
        if path == artifact and path.is_file():
            try:
                if (not pending_intent
                        and path.read_bytes() == str(artifact_content).encode()):
                    continue
                if (not pending_intent and _prior_stage_proves_artifact_evolution(
                        root, runs_dir, run_id, topic_id, stage, artifact_path, state)):
                    replace_prior_artifact = True
                    continue
            except OSError:
                pass
        existing_paths.append(path)
    if existing_paths:
        if pending_intent is None:
            return _blocked_partial_cycle(
                runs_dir, root, run_id, topic_id, stage, cycle,
                [{"code": "orphan_cycle_files", "message": "cycle files exist without intent or commit",
                  "paths": [str(path.relative_to(root)) for path in existing_paths]}],
            )
        try:
            complete_payload = (
                artifact.is_file()
                and pending_intent.get("artifact_fingerprint", "") == "sha256:" + sha256(artifact.read_bytes()).hexdigest()
                and (result_file.is_file() and _load_yaml(result_file, "result") == stage_result
                     or pending_intent.get("previous_artifact_backup") and not result_file.exists())
                and (review_file.is_file() and _load_yaml(review_file, "review") == review
                     or pending_intent.get("previous_artifact_backup") and not review_file.exists())
            )
        except (OSError, UnicodeDecodeError, ValueError):
            complete_payload = False
        if not complete_payload:
            return _blocked_partial_cycle(
                runs_dir, root, run_id, topic_id, stage, cycle,
                [{"code": "partial_cycle_files", "message": "existing cycle files do not prove the complete requested payload",
                  "paths": [str(path.relative_to(root)) for path in existing_paths]}],
            )

    intent = pending_intent or {
        "event_id": f"evt_{len(existing['events']) + 1:04d}",
        "phase": "intent", "idempotency_key": key, "stage": stage, "cycle": cycle,
        "artifact_path": artifact_path, "result_path": result_relative,
        "review_path": review_relative, "result": stage_result, "review": review,
        "artifact_fingerprint": "sha256:" + sha256(str(artifact_content).encode()).hexdigest(),
    }
    backup_path = None
    previous_bytes = None
    previous_fingerprint = None
    if replace_prior_artifact or pending_intent and pending_intent.get("previous_artifact_backup"):
        backup_path = f"runs/{run_id}/topics/{topic_id}/backups/{stage}-cycle-{cycle:02d}.bin"
        if pending_intent:
            if pending_intent.get("previous_artifact_backup") != backup_path:
                raise ValueError("same-path transition backup path is divergent")
            previous_fingerprint = pending_intent.get("previous_artifact_fingerprint")
            backup = root / backup_path
            if backup.exists():
                previous_bytes = backup.read_bytes()
            else:
                raise ValueError("same-path transition backup is missing")
        else:
            previous_bytes = artifact.read_bytes()
            previous_fingerprint = "sha256:" + sha256(previous_bytes).hexdigest()
            intent["previous_artifact_backup"] = backup_path
            intent["previous_artifact_fingerprint"] = previous_fingerprint
        if "sha256:" + sha256(previous_bytes).hexdigest() != previous_fingerprint:
            raise ValueError("same-path transition backup is divergent")
    if pending_intent is None:
        existing["events"].append(intent)
        _atomic_write(events, existing)

    state["status"] = "completed" if stage == TERMINAL_STAGE else "running"
    if backup_path and not (root / backup_path).exists():
        _atomic_write_bytes(root / backup_path, previous_bytes)
    if not artifact.exists() or replace_prior_artifact:
        _atomic_write_bytes(artifact, str(artifact_content).encode())
    if not result_file.exists():
        _atomic_write(result_file, stage_result)
    digest = "sha256:" + sha256(artifact.read_bytes()).hexdigest()
    if not review_file.exists():
        _atomic_write(review_file, review)
    state["completed_stages"] = [*state.get("completed_stages", []), stage]
    state["current_stage"] = None if stage == TERMINAL_STAGE else CANONICAL_STAGES[CANONICAL_STAGES.index(stage) + 1]
    state["checkpoint"] = {
        "stage": stage, "cycle": cycle, "result": stage_result,
        "review": review,
        "last_artifact": artifact_path, "input_fingerprint": digest,
        "result_path": result_relative, "review_path": review_relative,
        "paths": [artifact_path, result_relative] + ([review_relative] if review is not None else []),
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    _atomic_write(state_file, state)
    commit = {name: intent[name] for name in (
        "event_id", "idempotency_key", "stage", "cycle", "artifact_path",
        "result_path", "review_path", "result", "review",
    )}
    commit["event_id"] = f"evt_{len(existing['events']) + 1:04d}"
    commit["phase"] = "commit"
    commit.update({"artifact_path": artifact_path, "result_path": result_relative, "review_path": review_relative})
    commit["committed_at"] = datetime.now(timezone.utc).isoformat()
    commit["result"] = stage_result
    commit["review"] = review
    existing["events"].append(commit)
    _atomic_write(events, existing)
    manifest["persistence_order"] = PERSISTENCE_ORDER
    for item in manifest["queue"]:
        if item["topic_id"] == topic_id:
            item["status"] = "completed" if stage == TERMINAL_STAGE else "running"
            item["current_stage"] = state["current_stage"]
    metrics = manifest.setdefault("metrics", {**DEFAULT_METRICS, "queue_size": len(manifest["queue"])})
    metrics["queue_size"] = len(manifest["queue"])
    metrics["completed"] = sum(item["status"] == "completed" for item in manifest["queue"])
    metrics["blocked"] = sum(item["status"] == "blocked" for item in manifest["queue"])
    metrics["cycles_per_stage"][stage] = max(metrics["cycles_per_stage"].get(stage, 0), cycle)
    existing["events"][-1]["stage"] = stage
    existing["events"][-1]["review"] = review
    _update_metrics(manifest, existing["events"], root)
    _atomic_write(events, existing)
    _atomic_write(manifest_path, manifest)
    if backup_path:
        (root / backup_path).unlink()
    if usage is not None:
        logger = ExecutionLogger(Path(runs_dir) / run_id / "token-usage.jsonl", run_id=run_id)
        logger.finish(stage, "completed", **stage_result["usage"])
    return manifest
