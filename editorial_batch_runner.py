"""Public, sequential controller over the canonical editorial batch contracts.

Callbacks own executor/reviewer interaction. Gauntlet controls acceptance/retries;
all durable run writes use editorial_batch. Topic status follows validated commits.
"""

import argparse
from collections.abc import Callable
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

import yaml

from editorial_batch import (
    CANONICAL_STAGES, _canonical_result_path, _canonical_review_path,
    _completed_integrity_reasons, _legacy_review_path, _load_events, _load_manifest,
    _load_yaml, _valid_commit_event, _valid_id, _valid_relative_file, batch_terminal_result,
    checkpoint_valid, _prior_stage_proves_artifact_evolution, _transition_backup, continue_after_failure,
    event_path, freeze_manifest, max_cycles_for_stage,
    load_and_select_topics, persist_stage, resume_stage, state_path,
    _queue_fingerprint, _atomic_write,
    freeze_recovered_run,
)
import gauntlet_loop
from gauntlet_loop import run_gauntlet, validate_review


class ReviewRetryableError(ValueError):
    """A review-only contract failure that is safe to correct before journaling."""


@dataclass(frozen=True)
class StageArtifact:
    artifact_path: str
    artifact_content: str
    result: dict[str, Any]
    # Preserve raw reviewer JSON until attempt preflights run state and paths.
    review: Any

    def __post_init__(self):
        value = self.artifact_path
        if (not isinstance(value, str) or not value.strip() or "\\" in value
                or ":" in value or value.startswith("~") or "\x00" in value
                or Path(value).is_absolute() or Path(value).as_posix() != value
                or value in {".", ".."} or ".." in Path(value).parts):
            raise ValueError("artifact path must be canonical and relative")
        if not isinstance(self.artifact_content, str):
            raise ValueError("artifact_content must be a string")
        if not isinstance(self.result, dict) or self.result.get("artifact") != value:
            raise ValueError("result artifact must match artifact_path")


StageCallback = Callable[[str, str, dict[str, Any]], StageArtifact]

_TOPIC_TRANSITIONS = {
    "brief_review_gauntlet": ("ready_for_research", "researched"),
    "humanize_gauntlet": ("researched", "drafted"),
}


def _find_topic(topics_dir, topic_id):
    if not _valid_id(topic_id, "topic_"):
        raise ValueError("topic id is invalid")
    matches = []
    for path in sorted(Path(topics_dir).glob("topics_*.yaml")):
        if path.is_symlink():
            raise ValueError("topic file must not be a symlink")
        document = _load_yaml(path, "topics")
        topics = document.get("topics")
        if not isinstance(topics, list) or any(not isinstance(topic, dict) for topic in topics):
            raise ValueError("topics must be a list of objects")
        for topic in topics:
            if topic_id in (topic.get("id"), topic.get("topic_id")):
                if topic.get("id", topic_id) != topic.get("topic_id", topic_id):
                    raise ValueError("topic id aliases are divergent")
                matches.append((path, document, topic))
    if len(matches) != 1:
        raise ValueError("topic id must have exactly one match")
    return matches[0]


def update_topic_status(topics_dir, topic_id, expected_status, new_status):
    """Apply only the two runner-owned transitions, atomically and idempotently."""
    if (expected_status, new_status) not in _TOPIC_TRANSITIONS.values():
        raise ValueError("topic status transition is not allowed")
    path, document, topic = _find_topic(topics_dir, topic_id)
    if topic.get("status") == new_status:
        return
    if topic.get("status") != expected_status:
        raise ValueError("unexpected topic status")
    topic["status"] = new_status
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            yaml.safe_dump(document, handle, allow_unicode=True, sort_keys=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _topic_status_plan(topics_dir, manifest, states, events):
    """Read-only preflight; a lag is recoverable only at its committed boundary."""
    plan = []
    for item in manifest["queue"]:
        topic_id = item["topic_id"]
        _, _, topic = _find_topic(topics_dir, topic_id)
        completed = (states[topic_id] or {}).get("completed_stages", [])
        expected = "ready_for_research"
        boundary = None
        for stage, transition in _TOPIC_TRANSITIONS.items():
            if stage in completed:
                evidence = [e for e in events if e.get("phase") == "commit"
                            and e.get("idempotency_key", [])[:3] == [manifest["run_id"], topic_id, stage]]
                if len(evidence) != 1 or not validate_review(evidence[0]["review"])["gate_passed"]:
                    raise ValueError("topic transition lacks approved canonical evidence")
                expected = transition[1]
                boundary = stage
        status = topic.get("status")
        if status == expected:
            continue
        if (boundary is not None and completed[-1] == boundary
                and status == _TOPIC_TRANSITIONS[boundary][0]):
            plan.append((topic_id, *_TOPIC_TRANSITIONS[boundary]))
        else:
            raise ValueError("topic status and canonical checkpoint are divergent")
    return plan


def _apply_topic_status_plan(topics_dir, plan):
    for topic_id, expected, target in plan:
        update_topic_status(topics_dir, topic_id, expected, target)


def _locations(workspace_root, runs_dir, run_id):
    root = Path(workspace_root).resolve()
    runs = Path(runs_dir)
    runs = (root / runs).resolve() if not runs.is_absolute() else runs.resolve()
    # Canonical result/review references are workspace-relative runs/... paths.
    if runs != root / "runs":
        raise ValueError("runs_dir must be workspace_root/runs")
    if not _valid_id(run_id, "run_"):
        raise ValueError("run id is invalid")
    if not (runs / run_id).resolve().is_relative_to(runs):
        raise ValueError("run path must stay inside runs_dir")
    return root, runs


def _pending_topic_intents(events, run_id, topic_id):
    committed_keys = {
        tuple(event["idempotency_key"])
        for event in events
        if event.get("phase") == "commit"
        and event.get("type") != "topic_blocked"
        and event.get("idempotency_key", [])[:2] == [run_id, topic_id]
    }
    return [
        event
        for event in events
        if event.get("phase") == "intent"
        and event.get("idempotency_key", [])[:2] == [run_id, topic_id]
        and tuple(event["idempotency_key"]) not in committed_keys
    ]


def _validate_initial_recovery(root, runs, run_id, manifest, item, state, events):
    """Validate the no-prefix recovery lineage and its source block evidence."""
    recovery = manifest.get("recovery")
    source_run_id = manifest.get("recovered_from")
    first_stage = CANONICAL_STAGES[0]
    topic_id = item.get("topic_id")
    if (
        not isinstance(recovery, dict)
        or not _valid_id(source_run_id, "run_")
        or source_run_id == run_id
        or recovery.get("recovered_from") != source_run_id
        or recovery.get("topic_id") != topic_id
        or recovery.get("blocked_stage") != first_stage
        or recovery.get("restart_stage") != first_stage
        or not isinstance(recovery.get("reason"), str)
        or not recovery["reason"].strip()
        or recovery.get("confirmed") is not True
        or recovery.get("inherited_checkpoints") != []
        or manifest.get("selection") != topic_id
        or len(manifest["queue"]) != 1
        or item.get("position") != 1
        or state.get("status") != "running"
        or state.get("current_stage") != first_stage
        or item.get("status") != "running"
        or item.get("current_stage") != first_stage
        or state.get("completed_stages") != []
        or "checkpoint" in state
    ):
        raise ValueError("initial recovery lineage is invalid")

    # The only allowed event before the first checkpoint is the first-stage
    # intent written by persist_stage immediately before canonical file writes.
    if events:
        expected_key = [run_id, topic_id, first_stage, 1]
        if (len(events) != 1 or events[0].get("phase") != "intent"
                or events[0].get("idempotency_key") != expected_key):
            raise ValueError("initial recovery event prefix is invalid")

    source_dir = runs / source_run_id
    source_manifest_path = source_dir / "manifest.yaml"
    source_events_path = event_path(runs, source_run_id)
    source_state_file = state_path(runs, source_run_id, topic_id)
    source_state_parents = (source_dir / "topics", source_state_file.parent)
    if (source_dir.is_symlink() or source_manifest_path.is_symlink()
            or source_events_path.is_symlink() or source_state_file.is_symlink()
            or any(path.is_symlink() for path in source_state_parents)
            or not source_state_file.is_file()):
        raise ValueError("recovery source block evidence is missing or unsafe")
    source_manifest = _load_manifest(source_manifest_path, source_run_id)
    source_events = _load_events(source_events_path)["events"]
    source_topic_ids = {entry["topic_id"] for entry in source_manifest["queue"]}
    for event in source_events:
        _validate_event_envelope(event, source_run_id, source_topic_ids)

    source_items = [
        entry for entry in source_manifest["queue"]
        if entry.get("topic_id") == topic_id
    ]
    if len(source_items) != 1:
        raise ValueError("recovery source topic is not unique")
    source_item = source_items[0]
    source_state = _load_yaml(source_state_file, "state")
    blocked_stage = source_state.get("current_stage")
    completed = source_state.get("completed_stages")
    if (source_state.get("contract_version") != "1"
            or source_state.get("run_id") != source_run_id
            or source_state.get("topic_id") != topic_id
            or source_state.get("status") != "blocked"
            or blocked_stage != first_stage
            or source_item.get("status") != "blocked"
            or source_item.get("current_stage") != first_stage
            or completed != []
            or "checkpoint" in source_state):
        raise ValueError("recovery source is not blocked at the first stage")
    source_commits = [
        event for event in source_events
        if event.get("phase") == "commit"
        and event.get("type") != "topic_blocked"
        and event.get("idempotency_key", [])[:2] == [source_run_id, topic_id]
    ]
    if source_commits:
        raise ValueError("recovery source has an unexpected approved prefix")
    source_intents = _pending_topic_intents(
        source_events, source_run_id, topic_id,
    )
    if source_intents:
        raise ValueError("recovery source has a pending intent")
    block_key = [source_run_id, topic_id, "blocked", 0]
    block_events = [
        event for event in source_events
        if event.get("type") == "topic_blocked"
        and event.get("idempotency_key") == block_key
    ]
    failure = source_state.get("failure")
    if (len(block_events) != 1 or not isinstance(failure, dict)
            or not isinstance(failure.get("error"), str) or not failure["error"].strip()
            or not isinstance(failure.get("failure_reasons"), list)
            or not failure["failure_reasons"]):
        raise ValueError("recovery source block event is missing")
    blocked_event = block_events[0]
    if any(
        blocked_event.get(field) != expected
        for field, expected in (
            ("stage", first_stage),
            ("current_stage", first_stage),
            ("error", failure["error"]),
            ("failure_reasons", failure["failure_reasons"]),
            ("last_review", source_state.get("last_review")),
            ("feedback", source_state.get("feedback", [])),
            ("cycle_count", source_state.get("cycle_count", 0)),
            ("artifact_fingerprint", source_state.get("artifact_fingerprint")),
        )
    ):
        raise ValueError("recovery source block event is divergent")


def _validated_topics_dir(workspace_root, topics_dir):
    """Return a workspace-local topics directory with no symlink components."""
    root = Path(workspace_root).resolve()
    requested = Path(topics_dir or "research/topics")
    candidate = Path(os.path.abspath(requested if requested.is_absolute() else root / requested))
    if not candidate.is_relative_to(root):
        raise ValueError("topics directory must stay inside workspace")
    component = root
    for part in candidate.relative_to(root).parts:
        component = component / part
        if component.is_symlink():
            raise ValueError("topics directory path must not contain symlinks")
    if not candidate.is_dir():
        raise ValueError("topics directory is missing")
    return candidate


def _load_recovery_source(manifest_path, run_id):
    """Load the minimal trusted queue contract without trusting its fingerprint."""
    try:
        source = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError("recovered_from source manifest is unreadable or corrupt") from exc
    if not isinstance(source, dict) or source.get("run_id") != run_id:
        raise ValueError("recovered_from source identity is invalid")
    queue = source.get("queue")
    if not isinstance(queue, list) or not queue:
        raise ValueError("recovered_from source queue is invalid")
    seen = set()
    for position, item in enumerate(queue, start=1):
        if not isinstance(item, dict):
            raise ValueError("recovered_from source queue is invalid")
        topic_id = item.get("topic_id")
        score = item.get("score")
        status = item.get("status")
        current_stage = item.get("current_stage")
        stage_status_is_coherent = (
            (status == "queued" and current_stage == CANONICAL_STAGES[0])
            or (status in {"running", "blocked"} and current_stage in CANONICAL_STAGES)
            or (status == "completed" and current_stage is None)
        )
        if (not _valid_id(topic_id, "topic_") or topic_id in seen
                or isinstance(item.get("position"), bool)
                or not isinstance(item.get("position"), int) or item.get("position") != position
                or isinstance(score, bool) or not isinstance(score, (int, float))
                or (isinstance(score, float) and not math.isfinite(score))
                or not isinstance(status, str)
                or status not in {"queued", "running", "blocked", "completed"}
                or not stage_status_is_coherent):
            raise ValueError("recovered_from source queue is invalid")
        seen.add(topic_id)
    return source


def prepare_batch(workspace_root, runs_dir, backlog_path, topics_dir, selection, run_id,
                  *, recovered_from=None):
    root, runs = _locations(workspace_root, runs_dir, run_id)
    if not isinstance(selection, str) or not selection.strip():
        raise ValueError("selection must be a non-empty string")
    if recovered_from is not None:
        if not _valid_id(recovered_from, "run_"):
            raise ValueError("recovered_from run id is invalid")
        if recovered_from == run_id:
            raise ValueError("recovered run cannot reference itself")
        source_directory = runs / recovered_from
        source_manifest_path = source_directory / "manifest.yaml"
        if (source_directory.is_symlink() or source_manifest_path.is_symlink()
                or not source_manifest_path.is_file()):
            raise ValueError("recovered_from source manifest is missing or invalid")
        source_manifest = _load_recovery_source(source_manifest_path, recovered_from)
    else:
        source_manifest = None

    manifest = runs / run_id / "manifest.yaml"
    if recovered_from is None and manifest.exists():
        _load_manifest(manifest, run_id)  # Reject incompatible manual data unchanged.
    topics = load_and_select_topics(root / backlog_path, root / topics_dir, selection)
    if not topics:
        raise ValueError("selection must not be empty")
    if recovered_from is None:
        return freeze_manifest(runs, run_id, selection, topics)

    expected_queue = [
        {"topic_id": topic["topic_id"], "position": position, "score": topic["score"]}
        for position, topic in enumerate(topics, start=1)
    ]
    for item in expected_queue:
        score = item["score"]
        if (not _valid_id(item["topic_id"], "topic_") or isinstance(score, bool)
                or not isinstance(score, (int, float))
                or (isinstance(score, float) and not math.isfinite(score))):
            raise ValueError("recovery queue is invalid")
    source_queue = source_manifest["queue"]
    source_cursor = 0
    for item in expected_queue:
        while source_cursor < len(source_queue):
            source_item = source_queue[source_cursor]
            source_cursor += 1
            if (source_item["topic_id"] == item["topic_id"]
                    and source_item["score"] == item["score"]):
                break
        else:
            raise ValueError("recovery queue is incompatible with source run queue")

    destination = runs / run_id
    if destination.exists() or destination.is_symlink():
        if manifest.is_symlink() or not manifest.is_file():
            raise ValueError("recovered destination is occupied")
        existing = _load_manifest(manifest, run_id)
        frozen_queue = [
            {"topic_id": item.get("topic_id"), "position": item.get("position"),
             "score": item.get("score")}
            for item in existing["queue"]
        ]
        if (existing.get("recovered_from") != recovered_from
                or existing.get("selection") != selection
                or _queue_fingerprint(frozen_queue) != _queue_fingerprint(expected_queue)):
            raise ValueError("existing recovered run does not match requested source and selection")
        return existing

    with tempfile.TemporaryDirectory(prefix=".recovery-", dir=runs) as staging_root:
        staging_runs = Path(staging_root)
        frozen = freeze_manifest(staging_runs, run_id, selection, topics)
        frozen["recovered_from"] = recovered_from
        staged_manifest = staging_runs / run_id / "manifest.yaml"
        _atomic_write(staged_manifest, frozen)
        os.replace(staging_runs / run_id, destination)
    return frozen


def recover_blocked_run(
    workspace_root, runs_dir, source_run_id, topic_id, new_run_id, reason,
    *, confirm, topics_dir=None,
):
    """Create a new, auditable run that resumes one terminally blocked topic."""
    root, runs = _locations(workspace_root, runs_dir, new_run_id)
    if not isinstance(confirm, bool) or confirm is not True:
        raise ValueError("explicit recovery confirmation is required")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("recovery reason must be non-empty")
    if not _valid_id(source_run_id, "run_") or source_run_id == new_run_id:
        raise ValueError("recovery source run id is invalid")
    if not _valid_id(topic_id, "topic_"):
        raise ValueError("recovery topic id is invalid")

    _, _, manifest, states, events = _snapshot(root, runs, source_run_id)
    topic_root = _validated_topics_dir(root, topics_dir)
    if _topic_status_plan(topic_root, manifest, states, events):
        raise ValueError("source topic status is not synchronized with its checkpoint")
    source_state = states.get(topic_id)
    source_items = [item for item in manifest["queue"] if item["topic_id"] == topic_id]
    if len(source_items) != 1 or source_state is None:
        raise ValueError("recovery topic is missing from source run")
    source_item = source_items[0]
    blocked_stage = source_state.get("current_stage")
    if (source_state.get("status") != "blocked" or source_item.get("status") != "blocked"
            or blocked_stage not in CANONICAL_STAGES
            or source_item.get("current_stage") != blocked_stage):
        raise ValueError("source topic is not terminally blocked")
    pending_intents = _pending_topic_intents(events, source_run_id, topic_id)
    if pending_intents:
        raise ValueError("source topic has an unmatched pending intent")

    return freeze_recovered_run(
        runs, new_run_id, source_run_id, topic_id, reason,
        manifest, source_state, events, blocked_stage, confirm=confirm,
    )


def _snapshot(workspace_root, runs_dir, run_id):
    """Read and validate the whole frozen queue before allowing any callback."""
    root, runs = _locations(workspace_root, runs_dir, run_id)
    manifest = _load_manifest(runs / run_id / "manifest.yaml", run_id)
    events = _load_events(event_path(runs, run_id))["events"]
    topic_ids = {item["topic_id"] for item in manifest["queue"]}
    for event in events:
        _validate_event_envelope(event, run_id, topic_ids)
    states = {}
    for item in manifest["queue"]:
        topic_id = item["topic_id"]
        path = state_path(runs, run_id, topic_id)
        commits = [e for e in events if isinstance(e, dict)
                   and e.get("phase") == "commit" and e.get("type") != "topic_blocked"
                   and e.get("idempotency_key", [])[:2] == [run_id, topic_id]]
        if not path.exists():
            if item["status"] != "queued" or item["current_stage"] != CANONICAL_STAGES[0] or commits:
                raise ValueError("checkpoint state is missing")
            states[topic_id] = None
            continue
        state = _load_yaml(path, "state")
        if (state.get("contract_version") != "1" or state.get("run_id") != run_id
                or state.get("topic_id") != topic_id or state.get("status") != item["status"]
                or state.get("current_stage") != item["current_stage"]):
            raise ValueError("checkpoint state and manifest are divergent")
        completed = state.get("completed_stages")
        if not isinstance(completed, list) or completed != CANONICAL_STAGES[:len(completed)]:
            raise ValueError("checkpoint stages are not a canonical prefix")
        if len(commits) != len(completed) or [e.get("stage") for e in commits] != completed:
            raise ValueError("checkpoint commit history is divergent")
        if any(not _valid_commit_event(e, root) for e in commits):
            raise ValueError("checkpoint commit evidence is invalid")
        if completed:
            # continue_after_failure preserves the NEXT stage on a blocked topic;
            # checkpoint_valid's legacy blocked shape expects the PREVIOUS stage.
            check = dict(state)
            if state["status"] == "blocked":
                check["status"] = "running"
            transition_backup = _transition_backup(root, runs, run_id, topic_id, check, events)
            if not checkpoint_valid(check, root, artifact_bytes=transition_backup):
                raise ValueError("checkpoint is missing or divergent")
        elif "checkpoint" in state:
            raise ValueError("checkpoint is missing")
        elif state["status"] != "blocked":
            _validate_initial_recovery(root, runs, run_id, manifest, item, state, events)
        if state["status"] == "completed":
            if _completed_integrity_reasons(state, item, root, events):
                raise ValueError("completed checkpoint integrity failed")
            resume_stage(state)
        elif len(completed) == len(CANONICAL_STAGES) or state["current_stage"] != resume_stage(state):
            raise ValueError("checkpoint current stage is divergent")
        states[topic_id] = state
    return root, runs, manifest, states, events


def _validate_event_envelope(event, run_id, topic_ids):
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    key = event.get("idempotency_key")
    if (not isinstance(key, list) or len(key) != 4
            or not _valid_id(key[0], "run_") or key[0] != run_id
            or not _valid_id(key[1], "topic_") or key[1] not in topic_ids
            or not isinstance(key[2], str) or isinstance(key[3], bool)
            or not isinstance(key[3], int)
            or not isinstance(event.get("event_id"), str)
            or re.fullmatch(r"evt_[0-9]{4}", event["event_id"]) is None
            or event.get("phase") not in ("intent", "commit")):
        raise ValueError("event envelope or idempotency key is invalid")
    if event.get("type") == "topic_blocked":
        if (key[2:] != ["blocked", 0] or event["phase"] != "commit"
                or event.get("stage") not in CANONICAL_STAGES):
            raise ValueError("blocked event envelope is invalid")
    else:
        if (key[2] not in CANONICAL_STAGES or not 1 <= key[3] <= max_cycles_for_stage(key[2])
                or event.get("stage") != key[2] or isinstance(event.get("cycle"), bool)
                or not isinstance(event.get("cycle"), int) or event["cycle"] != key[3]
                or any(not isinstance(event.get(field), str) for field in ("result_path", "review_path"))):
            raise ValueError("stage event key is invalid")
        StageArtifact(event.get("artifact_path"), "", event.get("result"), event.get("review"))
        if (not validate_review(event["review"])["valid"]
                or event["review"].get("artifact") != event["artifact_path"]):
            raise ValueError("event review is invalid")


def next_action(workspace_root, runs_dir, run_id, *, topics_dir=None):
    root, runs, manifest, states, events = _snapshot(workspace_root, runs_dir, run_id)
    _topic_status_plan(root / (topics_dir or "research/topics"), manifest, states, events)
    for item in manifest["queue"]:
        if item["status"] in {"completed", "blocked"}:
            continue
        state = states[item["topic_id"]] or {}
        stage = resume_stage(state)
        action = {"run_id": run_id, "topic_id": item["topic_id"], "stage": stage,
                  "cycle": 1, "feedback": deepcopy(state.get("feedback", []))}
        intents = [e for e in events if isinstance(e, dict) and e.get("phase") == "intent"
                   and e.get("idempotency_key", [])[:3] == [run_id, item["topic_id"], stage]]
        if intents:
            if len(intents) != 1:
                raise ValueError("pending stage intent is divergent")
            action["cycle"] = intents[0]["cycle"]
            action["artifact_path"] = intents[0].get("artifact_path")
        else:
            directory = _gauntlet_directory(runs, run_id, item["topic_id"], stage)
            if directory.exists():
                reviews, _ = _gauntlet_snapshot(directory, run_id, stage)
                terminal = gauntlet_loop._load_json(directory / "state.yaml", None)
                max_cycles = max_cycles_for_stage(stage)
                action.update(cycle=terminal["cycles"] if terminal else min(len(reviews) + 1, max_cycles),
                              gauntlet_status=terminal["status"] if terminal else "running")
                if reviews:
                    if terminal is None and (len(reviews) == max_cycles or reviews[-1]["hard_failures"]
                                             or validate_review(reviews[-1])["gate_passed"]):
                        action.update(cycle=len(reviews), gauntlet_status="pending_terminal")
                    action.update(last_review=deepcopy(reviews[-1]), feedback=deepcopy(reviews[-1]["feedback"]))
        return action
    if batch_terminal_result(manifest["queue"]) is not None:
        return {"run_id": run_id, "status": "already_complete", "result": "already_complete"}
    return {"run_id": run_id, "status": "blocked", "result": "blocked",
            "blocked": [deepcopy(s) for s in states.values() if s and s["status"] == "blocked"]}


def _validate_output(output, stage=None):
    if not isinstance(output, StageArtifact):
        raise ValueError("output must be StageArtifact")
    output.__post_init__()  # Also validate dictionaries changed since construction.
    if not isinstance(output.review, dict):
        raise ValueError("review must be an object")
    if stage == "humanize_gauntlet" and output.review.get("review_scope") != "humanization":
        raise ValueError("humanize_gauntlet requires review_scope humanization")
    validation = validate_review(output.review)
    if not validation["gate_passed"] or output.review.get("artifact") != output.artifact_path:
        raise ValueError("review gate or artifact is invalid")


def _pending_output(root, runs, action):
    """Prove a complete intent's payload before allowing canonical recovery."""
    key = [action["run_id"], action["topic_id"], action["stage"], action["cycle"]]
    intents = [e for e in _load_events(event_path(runs, action["run_id"]))["events"]
               if e["phase"] == "intent" and e["idempotency_key"] == key]
    if len(intents) != 1:
        raise ValueError("pending intent is missing or divergent")
    intent = intents[0]
    replacing_prior_artifact = bool(intent.get("previous_artifact_backup"))
    if (intent["result_path"] != _canonical_result_path(*key)
            or intent["review_path"] not in {
                str(_canonical_review_path(*key)), str(_legacy_review_path(key[0], key[1], key[3]))}
            or not _valid_relative_file(root, intent["artifact_path"])
            or not replacing_prior_artifact and any(not _valid_relative_file(root, intent[field])
                                                     for field in ("result_path", "review_path"))
            or any(not Path(intent[field]).is_relative_to(Path("."))
                   for field in ("result_path", "review_path"))):
        raise ValueError("pending intent evidence is incomplete or divergent")
    _check_stage_files(root, [root / intent[field] for field in ("artifact_path", "result_path", "review_path")])
    content = (root / intent["artifact_path"]).read_bytes()
    if (intent.get("artifact_fingerprint") != "sha256:" + sha256(content).hexdigest()
            or (root / intent["result_path"]).exists()
            and _load_yaml(root / intent["result_path"], "result") != intent["result"]
            or (root / intent["review_path"]).exists()
            and _load_yaml(root / intent["review_path"], "review") != intent["review"]):
        raise ValueError("pending intent payload is divergent")
    if not replacing_prior_artifact and (not (root / intent["result_path"]).is_file()
                                         or not (root / intent["review_path"]).is_file()):
        raise ValueError("pending intent evidence is incomplete or divergent")
    output = StageArtifact(intent["artifact_path"], content.decode("utf-8"),
                           deepcopy(intent["result"]), deepcopy(intent["review"]))
    _validate_output(output, action["stage"])
    return output


def _check_stage_files(root, paths):
    if any(not path.resolve().is_relative_to(root) for path in paths):
        raise ValueError("stage file path must stay inside workspace")
    if any(p.is_file() for path in paths for p in path.parent.glob("*.tmp")):
        raise ValueError("temporary stage evidence requires inspection")


def commit_stage(workspace_root, runs_dir, run_id, topic_id, stage, cycle, output, *, topics_dir=None):
    if stage not in CANONICAL_STAGES:
        raise ValueError("stage is not canonical")
    _validate_output(output, stage)
    max_cycles = max_cycles_for_stage(stage)
    if isinstance(cycle, bool) or not isinstance(cycle, int) or not 1 <= cycle <= max_cycles:
        raise ValueError(f"cycle must be an integer between 1 and {max_cycles}")
    root, runs, manifest, states, events = _snapshot(workspace_root, runs_dir, run_id)
    topics = root / (topics_dir or "research/topics")
    status_plan = _topic_status_plan(topics, manifest, states, events)
    artifact = (root / output.artifact_path).resolve()
    if not artifact.is_relative_to(root) or output.artifact_path.split("/")[0] == "runs":
        raise ValueError("artifact path must stay inside workspace and outside run metadata")
    key = [run_id, topic_id, stage, cycle]
    committed = [e for e in events if e.get("phase") == "commit" and e.get("idempotency_key") == key]
    if committed:
        event = committed[0]
        if (len(committed) != 1 or event["artifact_path"] != output.artifact_path
                or event["result"] != output.result or event["review"] != output.review
                or not artifact.is_file() or artifact.read_bytes() != output.artifact_content.encode()):
            raise ValueError("checkpoint payload is divergent")
        _apply_topic_status_plan(topics, status_plan)
        return manifest  # Run metadata remains read-only on idempotent recovery.
    action = next_action(root, runs, run_id, topics_dir=topics)
    if ((action.get("topic_id"), action.get("stage")) != (topic_id, stage)
            or "artifact_path" in action and action["cycle"] != cycle):
        raise ValueError("stage does not match next_action")
    if action.get("artifact_path") not in {None, output.artifact_path}:
        raise ValueError("artifact path differs from pending intent")
    if "artifact_path" in action:
        if _pending_output(root, runs, action) != output:
            raise ValueError("pending intent payload is divergent")
    else:
        if "gauntlet_status" in action:
            if action["gauntlet_status"] != "approved" or action["cycle"] != cycle:
                raise ValueError("Gauntlet terminal approval is required before commit")
            reviews, candidate = _gauntlet_snapshot(
                _gauntlet_directory(runs, run_id, topic_id, stage), run_id, stage)
            if len(reviews) > 1:
                candidate = replace(candidate, result={**candidate.result, "gauntlet_reviews": reviews})
            if candidate != output:
                raise ValueError("Gauntlet terminal payload is divergent")
        paths = [artifact, root / _canonical_result_path(*key), root / _canonical_review_path(*key)]
        _check_stage_files(root, paths)
        prior_artifact = (artifact.exists() and artifact.is_file()
                          and artifact.read_bytes() != output.artifact_content.encode()
                          and _prior_stage_proves_artifact_evolution(
                              root, runs, run_id, topic_id, stage, output.artifact_path,
                              states.get(topic_id)))
        if (any(path.exists() for path in paths[1:])
                or artifact.exists() and (not artifact.is_file()
                    or artifact.read_bytes() != output.artifact_content.encode() and not prior_artifact)):
            raise ValueError("orphan stage evidence requires inspection")
    _apply_topic_status_plan(topics, status_plan)
    result = persist_stage(runs, root, run_id, topic_id, stage, cycle,
                           output.artifact_path, output.artifact_content, output.result, output.review)
    if not isinstance(result, dict) or result.get("status") == "blocked":
        raise ValueError("canonical persistence did not commit stage")
    _, _, manifest, states, events = _snapshot(root, runs, run_id)
    state = states[topic_id]
    if (not state or state["status"] == "blocked" or stage not in state["completed_stages"]
            or state["checkpoint"].get("cycle") != cycle
            or state["checkpoint"].get("stage") != stage
            or state["checkpoint"].get("result") != output.result
            or state["checkpoint"].get("review") != output.review
            or not any(e.get("phase") == "commit" and e.get("idempotency_key") == key for e in events)):
        raise ValueError("canonical checkpoint did not advance after commit")
    _apply_topic_status_plan(topics, _topic_status_plan(topics, manifest, states, events))
    return manifest


class _StageFailure(Exception):
    """A callback/output failure, never a canonical persistence failure."""


def _gauntlet_directory(runs, run_id, topic_id, stage):
    directory = runs / run_id / "topics" / topic_id / "gauntlet" / stage
    if directory.resolve() != directory:
        raise ValueError("Gauntlet path must be canonical and confined")
    return directory


def _gauntlet_snapshot(directory, run_id, stage):
    """Read Gauntlet's existing journal before it can write recovery events.

    An executor interrupted without a durable review is ambiguous: never replay
    it as a free attempt. Reviewed cycles are replayed by run_gauntlet itself.
    """
    if not directory.exists():
        return [], None
    if not directory.is_dir() or any(p.is_symlink() for p in directory.iterdir()):
        raise ValueError("Gauntlet directory is invalid")
    max_cycles = max_cycles_for_stage(stage)
    events = gauntlet_loop._load_events(directory / "events.yaml")
    starts = set()
    phases = ("cycle-start", "deterministic-checks", "review")
    for index, event in enumerate(events):
        key = event.get("idempotency_key")
        if (not isinstance(key, list) or len(key) != 4 or key[:2] != [run_id, "candidate.json"]
                or isinstance(key[2], bool) or not isinstance(key[2], int)
                or not 1 <= key[2] <= max_cycles
                or key[2:] != [index // 3 + 1, phases[index % 3]] or event.get("type") != key[3]):
            raise ValueError("Gauntlet event is divergent")
        field = {"cycle-start": "cycle", "deterministic-checks": "checks", "review": "review"}[key[3]]
        if set(event) != {"type", "idempotency_key", field}:
            raise ValueError("Gauntlet event fields are divergent")
        if key[3] == "cycle-start":
            if isinstance(event["cycle"], bool) or event["cycle"] != key[2]:
                raise ValueError("Gauntlet start cycle is divergent")
            starts.add(key[2])
    reviews = []
    output = None
    paths = sorted(directory.glob("cycle-*.yaml"))
    if len(paths) > max_cycles or [p.name for p in paths] != [
            f"cycle-{n:02d}.yaml" for n in range(1, len(paths) + 1)]:
        raise ValueError("Gauntlet reviews are not a canonical prefix")
    for cycle in range(1, len(paths) + 1):
        review, errors = gauntlet_loop._partial_review(directory, run_id, "candidate.json", cycle)
        if errors or cycle not in starts:
            raise ValueError("Gauntlet cycle evidence is divergent")
        if stage == "humanize_gauntlet" and review.get("review_scope") != "humanization":
            raise ValueError("humanization Gauntlet review scope is divergent")
        for event in events:
            if event["type"] == "review" and event["idempotency_key"][2] == cycle and event.get("review") != review:
                raise ValueError("Gauntlet review event is divergent")
            if event["type"] == "deterministic-checks" and event["idempotency_key"][2] == cycle and event["checks"] != []:
                raise ValueError("Gauntlet checks contradict completed review")
        reviews.append(review)
    if any(event["type"] == "review" and event["idempotency_key"][2] > len(reviews) for event in events):
        raise ValueError("Gauntlet review file is missing")
    state = gauntlet_loop._load_json(directory / "state.yaml", None)
    if (directory / "state.yaml").exists() and state is None:
        raise ValueError("Gauntlet state payload is invalid")
    if state is None and starts != set(range(1, len(reviews) + 1)):
        raise ValueError("unfinished unreviewed Gauntlet attempt requires inspection")
    if state is None and len(events) != 3 * len(reviews):
        raise ValueError("incomplete Gauntlet review event requires inspection")
    if state is not None:
        gauntlet_loop._validate_terminal_state(state, "candidate.json", directory)
        if (state["cycles"] != len(starts) or len(reviews) not in {state["cycles"], state["cycles"] - 1}
                or len(reviews) == state["cycles"] and state["last_review"] != reviews[-1]):
            raise ValueError("Gauntlet terminal evidence is divergent")
    candidate = directory / "candidate.json"
    if candidate.exists() and not starts:
        raise ValueError("orphan Gauntlet candidate requires inspection")
    if candidate.exists():
        try:
            output = StageArtifact(**gauntlet_loop._load_json(candidate, None))
        except (TypeError, ValueError) as exc:
            raise ValueError("Gauntlet candidate is invalid") from exc
    if reviews:
        if output is None or {**output.review, "artifact": "candidate.json"} != reviews[-1]:
            raise ValueError("Gauntlet candidate and review are divergent")
        for index, review in enumerate(reviews, 1):
            classified = gauntlet_loop.evaluate_cycle(review, cycle=index, artifact_path="candidate.json",
                                                       workspace_root=directory, max_cycles=max_cycles)
            if index < len(reviews) and classified["status"] != "retry":
                raise ValueError("Gauntlet history continues after a terminal review")
            if (state is None and index == len(reviews) and classified["status"] != "retry"
                    and not (index == max_cycles or review["hard_failures"]
                             or validate_review(review)["gate_passed"])):
                raise ValueError("Gauntlet terminal review requires inspection")
        reviews = [{**review, "artifact": output.artifact_path} for review in reviews]
    return reviews, output


def _stage_gauntlet(callback, topic_id, stage, context, directory):
    """Persist Gauntlet's own journal; commit only through editorial_batch.

    The checked artifact is the existing StageArtifact JSON transport (the CLI
    uses the same four fields). This retains content AND result across restart,
    before the callback's canonical artifact path is known. Only the review's
    artifact reference is mapped to/from that transport; its schema is unchanged.
    """
    reviews, output = _gauntlet_snapshot(directory, context["run_id"], stage)
    persistence_errors = []

    def executor(feedback):
        nonlocal output
        previous = deepcopy(reviews[-1]) if reviews else None
        attempt_context = {**deepcopy(context), "cycle": len(reviews) + 1}
        if previous is not None:
            attempt_context.update(last_review=previous, feedback=deepcopy(previous["feedback"]))
        try:
            candidate = callback(topic_id, stage, attempt_context)
            if not isinstance(candidate, StageArtifact):
                raise ValueError("output must be StageArtifact")
            candidate.__post_init__()
            if not candidate.artifact_content:
                raise ValueError("artifact empty")
            if not isinstance(candidate.review, dict):
                raise ValueError("review must be an object")
            if stage == "humanize_gauntlet" and candidate.review.get("review_scope") != "humanization":
                raise ValueError("humanize_gauntlet requires review_scope humanization")
            if output is not None and candidate.artifact_path != output.artifact_path:
                raise ValueError("artifact differs from expected path")
        except Exception as exc:
            raise _StageFailure(str(exc)) from exc
        try:
            gauntlet_loop._atomic_json(directory / "candidate.json", asdict(candidate))
        except (OSError, TypeError, ValueError) as exc:
            persistence_errors.append(exc)
            raise
        output = candidate
        return "candidate.json"

    def reviewer(artifact, feedback):
        review = deepcopy(output.review)
        reviews.append(review)
        if not validate_review(review)["valid"]:
            return review  # Never repair an invalid original contract in transport.
        if review["artifact"] != output.artifact_path:
            raise ValueError("review artifact differs from stage artifact")
        return {**review, "artifact": "candidate.json"}

    terminal = run_gauntlet(executor, reviewer, max_cycles=max_cycles_for_stage(stage),
                            artifact_path="candidate.json", persistence_dir=directory,
                            workspace_root=directory, run_id=context["run_id"])
    if persistence_errors:
        raise persistence_errors[0]
    if any(reason.startswith(("persistence ", "artifact fingerprint failed", "artifact validation failed"))
           for reason in terminal["failure_reasons"]):
        raise OSError("Gauntlet persistence failed: " + "; ".join(terminal["failure_reasons"]))
    if output is not None:
        terminal["last_artifact"] = output.artifact_path
        terminal["last_review"] = {**terminal["last_review"], "artifact": output.artifact_path}
    if terminal["status"] == "approved" and len(reviews) > 1:
        output = replace(output, result={**output.result, "gauntlet_reviews": deepcopy(reviews)})
    return terminal, output, reviews


def attempt_stage(workspace_root, runs_dir, run_id, topic_id, stage, cycle, output, *, topics_dir=None):
    """Journal one reviewed attempt; advance only on terminal approval."""
    if not isinstance(output, StageArtifact):
        raise ValueError("output must be StageArtifact")
    output.__post_init__()
    root, runs, _, states, _ = _snapshot(workspace_root, runs_dir, run_id)
    action = next_action(root, runs, run_id, topics_dir=topics_dir)
    if (stage not in CANONICAL_STAGES
            or isinstance(cycle, bool) or not isinstance(cycle, int)
            or not 1 <= cycle <= max_cycles_for_stage(stage)
            or (action.get("topic_id"), action.get("stage"), action.get("cycle")) != (topic_id, stage, cycle)
            or "artifact_path" in action
            or action.get("gauntlet_status") not in (None, "running")):
        raise ValueError("attempt does not match live next_action")
    if not output.artifact_content.strip():
        raise ValueError("artifact empty")
    artifact = (root / output.artifact_path).resolve()
    if not artifact.is_relative_to(root) or output.artifact_path.split("/")[0] == "runs":
        raise ValueError("artifact path must stay inside workspace and outside run metadata")
    if artifact.exists() and (
        not artifact.is_file()
        or artifact.read_bytes() != output.artifact_content.encode()
        and not _prior_stage_proves_artifact_evolution(
            root, runs, run_id, topic_id, stage, output.artifact_path,
            states.get(topic_id),
        )
    ):
        raise ValueError("orphan stage artifact requires inspection")
    directory = _gauntlet_directory(runs, run_id, topic_id, stage)
    reviews, previous = _gauntlet_snapshot(directory, run_id, stage)
    max_cycles = max_cycles_for_stage(stage)
    if len(reviews) != cycle - 1 or previous is not None and previous.artifact_path != output.artifact_path:
        raise ValueError("Gauntlet attempt history is divergent")
    for index, prior in enumerate(reviews, 1):
        prior_transport = {**prior, "artifact": "candidate.json"}
        if gauntlet_loop.evaluate_cycle(prior_transport, cycle=index, artifact_path="candidate.json",
                                        workspace_root=directory, max_cycles=max_cycles)["status"] != "retry":
            raise ValueError("Gauntlet attempt history contains a terminal review")
    canonical_paths = [root / _canonical_result_path(run_id, topic_id, stage, cycle),
                       root / _canonical_review_path(run_id, topic_id, stage, cycle)]
    _check_stage_files(root, [artifact, directory / "candidate.json", *canonical_paths])
    if any(path.exists() for path in canonical_paths):
        raise ValueError("orphan stage evidence requires inspection")

    validation = validate_review(output.review)
    review_invalid = (
        not isinstance(output.review, dict)
        or stage == "humanize_gauntlet"
        and isinstance(output.review, dict)
        and output.review.get("review_scope") != "humanization"
        or not validation["valid"]
        or isinstance(output.review, dict)
        and output.review.get("artifact") != output.artifact_path
    )
    evidence = None
    if (not review_invalid
            and output.artifact_path.startswith(("research/briefs/", "content/drafts/"))
            and len(output.artifact_content) >= 500):
        evidence = gauntlet_loop.validate_editorial_evidence(
            output.review, output.artifact_content, output.artifact_path,
        )
    evidence_invalid = evidence is not None and not evidence["valid"]
    if review_invalid or evidence_invalid:
        hard_failures = (
            output.review.get("hard_failures", [])
            if isinstance(output.review, dict) else []
        )
        explicit_hard_failures = [
            failure for failure in hard_failures
            if isinstance(failure, str) and failure.strip()
        ] if isinstance(hard_failures, list) else []
        if explicit_hard_failures:
            reasons = [
                {"code": "review_hard_failure", "message": failure}
                for failure in explicit_hard_failures
            ]
            return {
                "status": "review_block",
                "run_id": run_id,
                "topic_id": topic_id,
                "stage": stage,
                "cycle": cycle,
                "hard_failures": deepcopy(explicit_hard_failures),
                "failure_reasons": reasons,
                "error": "review contains a hard failure and cannot be replaced by retry",
            }
        if review_invalid:
            raise ReviewRetryableError("invalid review or artifact")
        raise ReviewRetryableError(
            "editorial review evidence gate failed: " + "; ".join(evidence["errors"])
        )

    gauntlet_loop._atomic_json(directory / "candidate.json", asdict(output))
    journal_review = {**deepcopy(output.review), "artifact": "candidate.json"}
    outcome = gauntlet_loop.record_cycle(journal_review, cycle=cycle, artifact_path="candidate.json",
                                         persistence_dir=directory, workspace_root=directory, run_id=run_id,
                                         max_cycles=max_cycles)
    reviews.append(deepcopy(output.review))
    if outcome["status"] == "retry":
        return {"status": "retry", "run_id": run_id, "topic_id": topic_id, "stage": stage,
                "cycle": cycle, "next_cycle": cycle + 1, "feedback": deepcopy(output.review["feedback"]),
                "last_review": deepcopy(output.review)}
    if outcome["status"] == "approved":
        if len(reviews) > 1:
            output = replace(output, result={**output.result, "gauntlet_reviews": reviews})
        commit_stage(root, runs, run_id, topic_id, stage, cycle, output, topics_dir=topics_dir)
        return {"status": "approved", "run_id": run_id, "topic_id": topic_id, "stage": stage, "cycle": cycle}
    reasons = [{"code": "gauntlet_failure", "message": reason} for reason in outcome["failure_reasons"]]
    reasons.extend({"code": "gauntlet_review", "message": json.dumps({"cycle": index + 1, "review": review}, ensure_ascii=False)}
                   for index, review in enumerate(reviews))
    remaining = continue_after_failure(runs, root, run_id, topic_id, "; ".join(outcome["failure_reasons"]),
                                       review=output.review, feedback=output.review["feedback"],
                                       cycle_count=cycle, failure_reasons=reasons)
    return {"status": "blocked", "run_id": run_id, "topic_id": topic_id, "stage": stage,
            "cycle": cycle, "failure_reasons": outcome["failure_reasons"], "remaining": remaining}


def run_batch(workspace_root, runs_dir, backlog_path, topics_dir, selection, run_id, callback: StageCallback):
    root, runs = _locations(workspace_root, runs_dir, run_id)
    if not callable(callback):
        raise ValueError("callback must be callable")
    if not (runs / run_id / "manifest.yaml").exists():
        prepare_batch(root, runs, backlog_path, topics_dir, selection, run_id)
    else:
        manifest = _load_manifest(runs / run_id / "manifest.yaml", run_id)
        if manifest["selection"] != selection:
            raise ValueError("manifest selection is frozen")
    while True:
        action = next_action(root, runs, run_id, topics_dir=topics_dir)  # Integrity errors never become stage failures.
        # next_action first validates canonical evidence and any pending Gauntlet.
        # Pending canonical intents must also pass commit_stage's payload gates.
        if "artifact_path" not in action:
            _, _, manifest, states, events = _snapshot(root, runs, run_id)
            topics = root / topics_dir
            _apply_topic_status_plan(topics, _topic_status_plan(topics, manifest, states, events))
        if action.get("status") == "already_complete":
            manifest = _load_manifest(runs / run_id / "manifest.yaml", run_id)
            return batch_terminal_result(manifest["queue"])
        if action.get("status") == "blocked":
            return action
        topic_id, stage = action["topic_id"], action["stage"]
        if "artifact_path" in action:
            output = _pending_output(root, runs, action)
            commit_stage(root, runs, run_id, topic_id, stage, action["cycle"], output, topics_dir=topics_dir)
            continue
        path = state_path(runs, run_id, topic_id)
        context = {**deepcopy(action), "state": _load_yaml(path, "state") if path.exists() else {}}
        directory = _gauntlet_directory(runs, run_id, topic_id, stage)
        terminal, output, reviews = _stage_gauntlet(callback, topic_id, stage, context, directory)
        if terminal["status"] != "approved":
            reasons = [{"code": "gauntlet_failure", "message": reason}
                       for reason in terminal["failure_reasons"]]
            reasons.extend({"code": "gauntlet_review", "message": json.dumps({
                "cycle": index + 1, "review": review}, ensure_ascii=False)}
                for index, review in enumerate(reviews))
            # Gauntlet synthesizes a failure review when an executor raises.
            # Retain the actual last valid review; operational failure belongs
            # in failure_reasons, not in a replacement of editorial feedback.
            last_review = terminal["last_review"]
            if (reviews and validate_review(reviews[-1])["valid"]
                    and reviews[-1].get("artifact") == terminal["last_artifact"]):
                last_review = reviews[-1]
            continue_after_failure(runs, root, run_id, topic_id,
                                   "; ".join(terminal["failure_reasons"]),
                                   review=last_review, feedback=last_review["feedback"],
                                   cycle_count=terminal["cycle_count"], failure_reasons=reasons)
            continue
        # Commit/integrity errors may follow partial writes. Never terminalize
        # them as editorial failures or continue to another topic.
        commit_stage(root, runs, run_id, topic_id, stage, terminal["cycle_count"], output, topics_dir=topics_dir)


class _JSONParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def _input_object(path):
    # Absolute inputs are allowed only when their resolved target is in cwd.
    # Resolve before reading so parent traversal and symlinks cannot escape.
    root = Path.cwd().resolve()
    source = Path(path).resolve()
    if not source.is_relative_to(root):
        raise ValueError("input path must stay inside workspace")
    value = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("input must be a JSON object")
    return value


def _validate_block_metadata(payload, action, state):
    checkpoint = state.get("checkpoint", {})
    if "cycle_count" in payload and (isinstance(payload["cycle_count"], bool)
            or not isinstance(payload["cycle_count"], int) or payload["cycle_count"] != action["cycle"]):
        raise ValueError("block cycle_count must match current action")
    if "artifact_fingerprint" in payload and payload["artifact_fingerprint"] != checkpoint.get("input_fingerprint"):
        raise ValueError("block fingerprint must match current checkpoint")
    if "review" in payload and (not isinstance(payload["review"], dict)
            or not validate_review(payload["review"])["valid"]
            or payload["review"] != state.get("last_review", checkpoint.get("review"))):
        raise ValueError("block review must match current state")
    if "feedback" in payload and (not isinstance(payload["feedback"], list)
            or payload["feedback"] != state.get("feedback", [])):
        raise ValueError("block feedback must match current state")
    if "failure_reasons" in payload:
        reasons = payload["failure_reasons"]
        if not isinstance(reasons, list) or not reasons or any(
            not isinstance(reason, dict) or set(reason) - {"code", "message", "paths"}
            or any(not isinstance(reason.get(field), str) or not reason[field].strip()
                   for field in ("code", "message"))
            or ("paths" in reason and (not isinstance(reason["paths"], list)
                or any(not isinstance(path, str) for path in reason["paths"])))
            for reason in reasons
        ):
            raise ValueError("block failure_reasons must contain structured reasons")


def main(argv=None):
    parser = _JSONParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "next", "attempt", "commit", "block", "recover"):
        command = commands.add_parser(name)
        command.add_argument("--run-id", required=True)
        if name == "prepare":
            command.add_argument("--selection", required=True)
            command.add_argument("--recovered-from")
        if name in {"attempt", "commit", "block", "recover"}:
            command.add_argument("--topic-id", required=True)
        if name in {"attempt", "commit", "block"}:
            command.add_argument("--input", required=True)
        if name in {"attempt", "commit"}:
            command.add_argument("--stage", required=True, choices=CANONICAL_STAGES)
            command.add_argument("--cycle", required=True, type=int)
        if name == "recover":
            command.add_argument("--source-run-id", required=True)
            command.add_argument("--reason", required=True)
            command.add_argument("--confirm", action="store_true")
    try:
        args = parser.parse_args(argv)
        root = Path.cwd()
        runs = root / "runs"
        if args.command == "prepare":
            result = prepare_batch(root, runs, root / "content/backlog.md",
                                   root / "research/topics", args.selection, args.run_id,
                                   recovered_from=args.recovered_from)
        elif args.command == "next":
            result = next_action(root, runs, args.run_id)
        elif args.command in {"attempt", "commit"}:
            payload = _input_object(args.input)
            if set(payload) != {"artifact_path", "artifact_content", "result", "review"}:
                raise ValueError("commit input must contain exactly the StageArtifact fields")
            operation = attempt_stage if args.command == "attempt" else commit_stage
            result = operation(root, runs, args.run_id, args.topic_id, args.stage,
                               args.cycle, StageArtifact(**payload))
        elif args.command == "recover":
            result = recover_blocked_run(
                root, runs, args.source_run_id, args.topic_id, args.run_id, args.reason,
                confirm=args.confirm,
            )
        else:
            payload = _input_object(args.input)
            allowed = {"error", "artifact_fingerprint", "review", "feedback", "cycle_count", "failure_reasons"}
            if (set(payload) - allowed or not isinstance(payload.get("error"), str)
                    or not payload["error"].strip()):
                raise ValueError("block input must contain error and only failure metadata")
            action = next_action(root, runs, args.run_id)
            if (action.get("status") is not None or action.get("stage") not in CANONICAL_STAGES
                    or action.get("topic_id") != args.topic_id):
                raise ValueError("block topic must match a live stage action")
            path = state_path(runs, args.run_id, args.topic_id)
            state = _load_yaml(path, "state") if path.exists() else {}
            _validate_block_metadata(payload, action, state)
            remaining = continue_after_failure(runs, root, args.run_id, args.topic_id, **payload)
            result = {"status": "blocked", "run_id": args.run_id, "topic_id": args.topic_id,
                      "remaining": remaining}
        print(json.dumps(result))
        return 0
    except ReviewRetryableError as exc:
        print(json.dumps({
            "status": "review_retry",
            "retryable": True,
            "state_unchanged": True,
            "run_id": args.run_id,
            "topic_id": args.topic_id,
            "stage": args.stage,
            "cycle": args.cycle,
            "error": str(exc),
        }))
        return 0
    except (ValueError, TypeError, OSError, KeyError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
