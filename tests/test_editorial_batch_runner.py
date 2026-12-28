import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from editorial_batch import CANONICAL_STAGES, load_and_select_topics
from gauntlet_loop import NORMATIVE_CRITERIA, validate_review


def topic_file(root):
    return root / "research/topics/topics_2026-11-09.yaml"


def topic_status(root):
    return yaml.safe_load(topic_file(root).read_text())["topics"][0]["status"]


@pytest.mark.parametrize("expected,target", [("ready_for_research", "researched"), ("researched", "drafted")])
def test_update_topic_status_atomic_and_idempotent(tmp_path, monkeypatch, expected, target):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    path = topic_file(tmp_path)
    doc = yaml.safe_load(path.read_text())
    doc["metadata"] = {"preserve": "ação"}
    doc["topics"][0].pop("topic_id")
    doc["topics"][0].update(id="topic_a", status=expected)
    path.write_text(yaml.safe_dump(doc))
    before = path.read_bytes()
    calls = []
    original = os.replace
    def observed(source, destination):
        assert Path(source).parent == path.parent
        assert Path(destination) == path
        assert path.read_bytes() == before
        assert yaml.safe_load(Path(source).read_text())["topics"][0]["status"] == target
        calls.append(source)
        original(source, destination)
    monkeypatch.setattr(os, "replace", observed)
    runner.update_topic_status(path.parent, "topic_a", expected, target)
    changed = path.read_bytes()
    runner.update_topic_status(path.parent, "topic_a", expected, target)
    assert len(calls) == 1
    assert path.read_bytes() == changed
    doc["topics"][0]["status"] = target
    assert yaml.safe_load(path.read_text()) == doc
    assert not list(path.parent.glob("*.tmp"))


@pytest.mark.parametrize("damage", ["missing", "duplicate", "duplicate_same_file", "mismatch", "approved", "skip", "unknown", "reverse", "same"])
def test_update_topic_status_rejects_without_writes(tmp_path, damage):
    from editorial_batch_runner import update_topic_status
    fixture_one_ready_topic(tmp_path)
    path = topic_file(tmp_path)
    expected, target, topic = "ready_for_research", "researched", "topic_a"
    if damage == "missing":
        topic = "topic_missing"
    elif damage == "duplicate":
        (path.parent / "topics_duplicate.yaml").write_bytes(path.read_bytes())
    elif damage == "duplicate_same_file":
        doc = yaml.safe_load(path.read_text())
        doc["topics"] *= 2
        path.write_text(yaml.safe_dump(doc))
    elif damage == "mismatch":
        expected, target = "researched", "drafted"
    else:
        expected, target = {"approved": ("drafted", "approved"), "skip": ("ready_for_research", "drafted"),
                            "unknown": ("unknown", "researched"), "reverse": ("researched", "ready_for_research"),
                            "same": ("ready_for_research", "ready_for_research")}[damage]
    before = {p: p.read_bytes() for p in path.parent.iterdir()}
    with pytest.raises(ValueError):
        update_topic_status(path.parent, topic, expected, target)
    assert before == {p: p.read_bytes() for p in path.parent.iterdir()}


def test_topic_replace_failure_preserves_original(tmp_path, monkeypatch):
    from editorial_batch_runner import update_topic_status
    fixture_one_ready_topic(tmp_path)
    path = topic_file(tmp_path)
    before = path.read_bytes()
    def fail(*args):
        raise OSError("replace failed")
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError, match="replace failed"):
        update_topic_status(path.parent, "topic_a", "ready_for_research", "researched")
    assert path.read_bytes() == before
    assert list(path.parent.iterdir()) == [path]


def commit_prefix(root, count):
    from editorial_batch_runner import commit_stage
    for stage in CANONICAL_STAGES[:count]:
        commit_stage(root, root / "runs", "run_001", "topic_a", stage, 1,
                     approved_stage_artifact(root, "topic_a", stage))


@pytest.mark.parametrize("mode", ["callback", "cli"])
def test_topic_transitions_only_after_validated_boundaries(tmp_path, mode):
    from dataclasses import asdict
    fixture_one_ready_topic(tmp_path)
    if mode == "callback":
        def callback(topic, stage, context):
            index = CANONICAL_STAGES.index(stage)
            assert topic_status(tmp_path) == ("ready_for_research" if index <= 1 else "researched")
            return approved_stage_artifact(tmp_path, topic, stage)
        assert run_fixture(tmp_path, callback)["status"] == "completed"
    else:
        prepare(tmp_path)
        for index, stage in enumerate(CANONICAL_STAGES):
            payload = tmp_path / "output.json"
            payload.write_text(json.dumps(asdict(approved_stage_artifact(tmp_path, "topic_a", stage))))
            result = cli(tmp_path, "commit", "--run-id", "run_001", "--topic-id", "topic_a",
                         "--stage", stage, "--cycle", "1", "--input", str(payload))
            assert result.returncode == 0, result.stderr
            assert topic_status(tmp_path) == ("drafted" if index == len(CANONICAL_STAGES) - 1 else
                                              "researched" if index >= 1 else "ready_for_research")
    assert topic_status(tmp_path) == "drafted"


@pytest.mark.parametrize("boundary", [1, len(CANONICAL_STAGES) - 1])
@pytest.mark.parametrize("failure", ["review", "partial"])
def test_topic_boundary_failure_never_updates_status(tmp_path, monkeypatch, boundary, failure):
    from dataclasses import replace
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    commit_prefix(tmp_path, boundary)
    before = topic_file(tmp_path).read_bytes()
    stage = CANONICAL_STAGES[boundary]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    if failure == "review":
        output = replace(output, review={**output.review, "hard_failures": ["blocked"]})
    else:
        monkeypatch.setattr(runner, "persist_stage", lambda *a, **k: {"status": "blocked"})
    with pytest.raises(ValueError):
        runner.commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1, output)
    assert topic_file(tmp_path).read_bytes() == before


@pytest.mark.parametrize("boundary", [1, len(CANONICAL_STAGES) - 1])
@pytest.mark.parametrize("resume", ["callback", "commit"])
def test_topic_reconciles_crash_after_canonical_commit(tmp_path, monkeypatch, boundary, resume):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    commit_prefix(tmp_path, boundary)
    stage = CANONICAL_STAGES[boundary]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    before = topic_file(tmp_path).read_bytes()
    with monkeypatch.context() as patch:
        def crash(*args):
            raise OSError("status interrupted")
        patch.setattr(runner, "update_topic_status", crash)
        with pytest.raises(OSError, match="status interrupted"):
            runner.commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1, output)
    assert topic_file(tmp_path).read_bytes() == before
    canonical = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    if resume == "commit":
        runner.commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1, output)
        assert all(p.read_bytes() == data for p, data in canonical.items())
        assert topic_status(tmp_path) == ("researched" if boundary == 1 else "drafted")
    else:
        def callback(topic, next_stage, context):
            assert CANONICAL_STAGES.index(next_stage) > boundary
            assert topic_status(tmp_path) == "researched"
            return approved_stage_artifact(tmp_path, topic, next_stage)
        assert run_fixture(tmp_path, callback)["status"] == "completed"
        assert topic_status(tmp_path) == "drafted"


@pytest.mark.parametrize("status", ["researched", "drafted", "approved", "blocked", "unknown"])
def test_topic_status_ahead_or_conflicting_checkpoint_fails_closed(tmp_path, status):
    from editorial_batch_runner import commit_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    path = topic_file(tmp_path)
    doc = yaml.safe_load(path.read_text())
    doc["topics"][0]["status"] = status
    path.write_text(yaml.safe_dump(doc))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        run_fixture(tmp_path, lambda *a: pytest.fail("status divergence reached callback"))
    with pytest.raises(ValueError):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1,
                     approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0]))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("damage", ["checkpoint", "event", "payload", "pending_gauntlet", "lag_after_later_stage"])
def test_topic_reconciliation_remains_read_only_until_recovery_gates_pass(tmp_path, damage):
    from dataclasses import replace
    from editorial_batch_runner import commit_stage, next_action
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    commit_prefix(tmp_path, 3 if damage == "lag_after_later_stage" else 2)
    topics = topic_file(tmp_path)
    document = yaml.safe_load(topics.read_text())
    document["topics"][0]["status"] = "ready_for_research"
    topics.write_text(yaml.safe_dump(document))
    if damage == "checkpoint":
        path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
        state = yaml.safe_load(path.read_text())
        state["checkpoint"]["cycle"] = 5
        path.write_text(yaml.safe_dump(state))
    elif damage == "event":
        path = tmp_path / "runs/run_001/events.yaml"
        events = yaml.safe_load(path.read_text())
        events["events"][-1]["review"]["hard_failures"] = ["not approved"]
        path.write_text(yaml.safe_dump(events))
    elif damage == "pending_gauntlet":
        directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet/write-post"
        directory.mkdir(parents=True)
        (directory / "state.yaml").write_text("null")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    if damage == "payload":
        output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[1])
        with pytest.raises(ValueError):
            commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[1], 1,
                         replace(output, artifact_content="divergent payload"))
    else:
        with pytest.raises(ValueError):
            run_fixture(tmp_path, lambda *a: pytest.fail("unsafe recovery reached callback"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    if damage == "payload":
        # Merely observing a valid lag must never reconcile it.
        assert next_action(tmp_path, tmp_path / "runs", "run_001")["stage"] == CANONICAL_STAGES[2]
        assert topics.read_bytes() == before[topics]


def test_run_batch_updates_only_explicit_topics_directory(tmp_path):
    from editorial_batch_runner import run_batch
    fixture_one_ready_topic(tmp_path)
    original = tmp_path / "research/topics"
    custom = tmp_path / "custom_topics"
    original.rename(custom)
    original.mkdir()
    decoy = original / "topics_decoy.yaml"
    decoy.write_text("topics: []\n")
    result = run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md", custom,
                       "1", "run_001", lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    assert result["status"] == "completed"
    assert yaml.safe_load((custom / "topics_2026-11-09.yaml").read_text())["topics"][0]["status"] == "drafted"
    assert decoy.read_text() == "topics: []\n"

def fixture_one_ready_topic(root):
    (root / "content").mkdir()
    (root / "research/topics").mkdir(parents=True)
    (root / "content/backlog.md").write_text(
        "| topic_a | 90 | ready_for_research |\n", encoding="utf-8"
    )
    (root / "research/topics/topics_2026-11-09.yaml").write_text(
        yaml.safe_dump({"topics": [{
            "topic_id": "topic_a",
            "score": 90,
            "status": "ready_for_research",
            "novelty": {"verdict": "new"},
        }]}),
        encoding="utf-8",
    )
    selected = load_and_select_topics(
        root / "content/backlog.md", root / "research/topics", "1"
    )
    assert [topic["topic_id"] for topic in selected] == ["topic_a"]


def approved_review(artifact_path, review_scope=None):
    review = {
        "decision": "approved",
        "coverage": 1.0,
        "criteria": {criterion: 10 for criterion in NORMATIVE_CRITERIA},
        "hard_failures": [],
        "feedback": [],
        "artifact": artifact_path,
    }
    if review_scope is not None:
        review["review_scope"] = review_scope
    assert validate_review(review)["gate_passed"] is True
    return review


def approved_stage_artifact(root, topic_id, stage):
    from editorial_batch_runner import StageArtifact

    # Synthetic controller artifacts, not editorial drafts or real research.
    artifact_path = f"fixtures/{topic_id}/{stage}.md"
    assert (root / artifact_path).resolve().is_relative_to(root.resolve())
    return StageArtifact(
        artifact_path=artifact_path,
        artifact_content=f"Fixture for {topic_id}: {stage}\n",
        result={"artifact": artifact_path},
        review=approved_review(
            artifact_path,
            "humanization" if stage == "humanize_gauntlet" else None,
        ),
    )


def blocked_source_run(root):
    from dataclasses import replace
    from editorial_batch_runner import run_batch

    fixture_one_ready_topic(root)

    def callback(topic_id, stage, context):
        output = approved_stage_artifact(root, topic_id, stage)
        if stage == CANONICAL_STAGES[2]:
            review = {**output.review, "hard_failures": ["fixture terminal review"]}
            return replace(output, review=review)
        return output

    result = run_batch(
        root, root / "runs", root / "content/backlog.md",
        root / "research/topics", "1", "run_001", callback,
    )
    assert result["status"] == "blocked"
    manifest = yaml.safe_load((root / "runs/run_001/manifest.yaml").read_text())
    state = yaml.safe_load(
        (root / "runs/run_001/topics/topic_a/state.yaml").read_text()
    )
    events = yaml.safe_load((root / "runs/run_001/events.yaml").read_text())["events"]
    return manifest, state, events


def test_run_batch_executes_one_topic_in_canonical_order(tmp_path):
    fixture_one_ready_topic(tmp_path)
    from editorial_batch_runner import run_batch

    seen = []

    def callback(topic_id, stage, context):
        assert isinstance(context, dict)
        seen.append((topic_id, stage))
        return approved_stage_artifact(tmp_path, topic_id, stage)

    result = run_batch(
        tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
        tmp_path / "research/topics", "1", "run_001", callback,
    )

    assert seen == [("topic_a", stage) for stage in CANONICAL_STAGES]
    assert result["status"] == "completed"


def test_incomplete_factual_review_does_not_consume_runner_cycle(tmp_path):
    from editorial_batch_runner import (
        StageArtifact, attempt_stage, next_action, prepare_batch,
    )

    fixture_one_ready_topic(tmp_path)
    prepare_batch(
        tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
        tmp_path / "research/topics", "1", "run_001",
    )
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    artifact_path = "fixtures/topic_a/research-topic.md"
    review = approved_review(artifact_path, "factual")
    review["criteria"]["risco de alucinação"] = 8
    output = StageArtifact(
        artifact_path=artifact_path,
        artifact_content="Brief de fixture.",
        result={"artifact": artifact_path},
        review=review,
    )

    with pytest.raises(ValueError, match="invalid review or artifact"):
        attempt_stage(
            tmp_path, tmp_path / "runs", "run_001", action["topic_id"],
            action["stage"], action["cycle"], output,
        )

    after = next_action(tmp_path, tmp_path / "runs", "run_001")
    assert (after["topic_id"], after["stage"], after["cycle"]) == (
        action["topic_id"], action["stage"], action["cycle"],
    )
    assert not (
        tmp_path / "runs/run_001/topics/topic_a/reviews"
        / "research-topic-cycle-01.yaml"
    ).exists()


def test_prepare_cli_returns_run_id_and_queue(tmp_path):
    fixture_one_ready_topic(tmp_path)
    # Import code from the repository, but resolve every data path in tmp_path.
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    process = subprocess.run(
        [sys.executable, "-m", "editorial_batch_runner", "prepare",
         "--selection", "1", "--run-id", "run_001"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30,
    )

    assert process.returncode == 0, process.stderr
    result = json.loads(process.stdout)
    assert result["run_id"] == "run_001"
    assert [item["topic_id"] for item in result["queue"]] == ["topic_a"]


def test_run_batch_rejects_incompatible_manual_manifest(tmp_path):
    fixture_one_ready_topic(tmp_path)
    manifest_path = tmp_path / "runs/run_001/manifest.yaml"
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(
        yaml.safe_dump({"run_id": "run_001", "queue": ["topic_a"]}),
        encoding="utf-8",
    )
    before = manifest_path.read_bytes()
    from editorial_batch_runner import run_batch

    def callback(topic_id, stage, context):
        pytest.fail("An incompatible manifest must fail before any callback")

    with pytest.raises(ValueError, match="manifest"):
        run_batch(
            tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
            tmp_path / "research/topics", "1", "run_001", callback,
        )

    assert manifest_path.read_bytes() == before


def prepare(root, selection="1"):
    from editorial_batch_runner import prepare_batch
    return prepare_batch(root, root / "runs", root / "content/backlog.md",
                         root / "research/topics", selection, "run_001")


def prepare_recovered(root, source="run_001", run_id="run_002", selection="1"):
    from editorial_batch_runner import prepare_batch
    return prepare_batch(root, root / "runs", root / "content/backlog.md",
                         root / "research/topics", selection, run_id,
                         recovered_from=source)


def recover_first_stage_block(root, run_id="run_002"):
    from editorial_batch_runner import continue_after_failure, recover_blocked_run

    fixture_one_ready_topic(root)
    prepare(root)
    continue_after_failure(
        root / "runs", root, "run_001", "topic_a",
        "Reviewer response had an invalid literal evidence anchor.",
    )
    return recover_blocked_run(
        root, root / "runs", "run_001", "topic_a", run_id,
        "Correct the review output and continue the authorized topic.",
        confirm=True,
        topics_dir=root / "research/topics",
    )


def install_first_stage_intent(root, run_id="run_002", *, complete):
    from editorial_batch_runner import StageArtifact

    artifact_path = "research/briefs/topic_a.md"
    artifact_content = (
        "A literal evidence anchor appears here. "
        + "The rest of this factual fixture checks pending intent recovery. " * 10
    )
    review = approved_review(artifact_path, "factual")
    review["evidence"] = {
        "context": "context",
        "causal_chain": "causal chain",
        "decision": "decision",
        "consequence": "consequence",
        "limits": "limits",
        "anchors": ["A literal evidence anchor appears here."],
    }
    output = StageArtifact(
        artifact_path, artifact_content, {"artifact": artifact_path}, review,
    )
    key = [run_id, "topic_a", CANONICAL_STAGES[0], 1]
    result_path = (
        f"runs/{run_id}/topics/topic_a/results/research-topic-cycle-01.yaml"
    )
    review_path = (
        f"runs/{run_id}/topics/topic_a/reviews/research-topic-cycle-01.yaml"
    )
    event = {
        "event_id": "evt_0001",
        "phase": "intent",
        "idempotency_key": key,
        "stage": CANONICAL_STAGES[0],
        "cycle": 1,
        "artifact_path": artifact_path,
        "result_path": result_path,
        "review_path": review_path,
        "result": output.result,
        "review": review,
        "artifact_fingerprint": "sha256:" + hashlib.sha256(
            artifact_content.encode()
        ).hexdigest(),
    }
    events_path = root / f"runs/{run_id}/events.yaml"
    events_path.write_text(yaml.safe_dump({
        "contract_version": "1",
        "events": [event],
    }), encoding="utf-8")
    if complete:
        artifact = root / artifact_path
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(artifact_content, encoding="utf-8")
        result_file = root / result_path
        review_file = root / review_path
        result_file.parent.mkdir(parents=True, exist_ok=True)
        review_file.parent.mkdir(parents=True, exist_ok=True)
        result_file.write_text(yaml.safe_dump(output.result), encoding="utf-8")
        review_file.write_text(yaml.safe_dump(review), encoding="utf-8")
    return output


def test_prepare_recovered_run_preserves_frozen_queue_and_is_idempotent(tmp_path):
    fixture_one_ready_topic(tmp_path)
    source = prepare(tmp_path)
    source_manifest = tmp_path / "runs/run_001/manifest.yaml"
    source_bytes = source_manifest.read_bytes()

    recovered = prepare_recovered(tmp_path)
    recovered_path = tmp_path / "runs/run_002/manifest.yaml"
    recovered_bytes = recovered_path.read_bytes()
    again = prepare_recovered(tmp_path)

    assert recovered["recovered_from"] == "run_001"
    assert recovered["selection"] == source["selection"]
    assert recovered["queue"] == source["queue"]
    assert recovered["queue_fingerprint"] == source["queue_fingerprint"]
    from editorial_batch_runner import StageArtifact, next_action
    assert next_action(tmp_path, tmp_path / "runs", "run_002")["stage"] == CANONICAL_STAGES[0]
    assert again == recovered
    assert recovered_path.read_bytes() == recovered_bytes
    assert source_manifest.read_bytes() == source_bytes


def test_prepare_recovered_run_accepts_invalid_legacy_fingerprint_and_is_idempotent(tmp_path):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    source_manifest = tmp_path / "runs/run_001/manifest.yaml"
    source = yaml.safe_load(source_manifest.read_text())
    source["queue_fingerprint"] = "sha256:" + "0" * 64
    source_manifest.write_text(yaml.safe_dump(source), encoding="utf-8")
    source_bytes = source_manifest.read_bytes()

    recovered = prepare_recovered(tmp_path)
    recovered_path = tmp_path / "runs/run_002/manifest.yaml"
    recovered_bytes = recovered_path.read_bytes()
    again = prepare_recovered(tmp_path)

    assert recovered["recovered_from"] == "run_001"
    assert recovered["queue_fingerprint"] != source["queue_fingerprint"]
    assert again == recovered
    assert recovered_path.read_bytes() == recovered_bytes
    assert source_manifest.read_bytes() == source_bytes


def test_freeze_recovered_run_imports_approved_prefix_without_mutating_source(tmp_path):
    from editorial_batch import (
        _load_events, _load_manifest, _valid_commit_event, freeze_recovered_run,
    )

    manifest, state, events = blocked_source_run(tmp_path)
    source_dir = tmp_path / "runs/run_001"
    topic_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    source_before = {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }

    recovered = freeze_recovered_run(
        tmp_path / "runs", "run_002", "run_001", "topic_a",
        "A corrected review classifies the length issue as fixable.",
        manifest, state, events, CANONICAL_STAGES[2], confirm=True,
    )

    destination_manifest_path = tmp_path / "runs/run_002/manifest.yaml"
    destination_events = _load_events(tmp_path / "runs/run_002/events.yaml")["events"]
    assert _load_manifest(destination_manifest_path, "run_002") == recovered
    assert len(destination_events) == len(CANONICAL_STAGES[:2])
    assert all(_valid_commit_event(event, tmp_path) for event in destination_events)
    recovery = recovered["recovery"]
    assert recovered["metrics"]["reviewer_coverage"] == pytest.approx(1.0)
    assert recovered["metrics"]["cycles_per_stage"] == {
        CANONICAL_STAGES[0]: 1,
        CANONICAL_STAGES[1]: 1,
    }
    assert recovery["recovered_from"] == "run_001"
    assert recovery["topic_id"] == "topic_a"
    assert recovery["restart_stage"] == CANONICAL_STAGES[2]
    assert recovery["reason"] == "A corrected review classifies the length issue as fixable."
    assert recovery["confirmed"] is True
    assert [item["stage"] for item in recovery["inherited_checkpoints"]] == CANONICAL_STAGES[:2]
    assert all(
        {"artifact_fingerprint", "result_fingerprint", "review_fingerprint"} <= item.keys()
        for item in recovery["inherited_checkpoints"]
    )
    assert recovered["queue"] == [{
        "topic_id": "topic_a", "position": 1, "status": "running",
        "current_stage": CANONICAL_STAGES[2], "score": 90,
    }]

    recovered_state = yaml.safe_load(
        (tmp_path / "runs/run_002/topics/topic_a/state.yaml").read_text()
    )
    assert recovered_state["status"] == "running"
    assert recovered_state["current_stage"] == CANONICAL_STAGES[2]
    assert recovered_state["completed_stages"] == CANONICAL_STAGES[:2]
    assert recovered_state["checkpoint"]["stage"] == CANONICAL_STAGES[1]
    assert all(
        (tmp_path / "runs/run_002/topics/topic_a/results"
         / f"{stage}-cycle-01.yaml").is_file()
        for stage in CANONICAL_STAGES[:2]
    )
    assert all(
        (tmp_path / "runs/run_002/topics/topic_a/reviews"
         / f"{stage}-cycle-01.yaml").is_file()
        for stage in CANONICAL_STAGES[:2]
    )
    assert source_before == {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }


@pytest.mark.parametrize(
    "damage",
    ["identity", "non_approved_prefix", "fingerprint", "event_key", "blocked_event"],
)
def test_freeze_recovered_run_rejects_invalid_source_without_partial_destination(
    tmp_path, damage,
):
    from editorial_batch import freeze_recovered_run

    manifest, state, events = blocked_source_run(tmp_path)
    if damage == "identity":
        manifest["run_id"] = "run_other"
    elif damage == "non_approved_prefix":
        event = next(
            item for item in events
            if item.get("stage") == CANONICAL_STAGES[1]
            and item.get("phase") == "commit"
        )
        event["review"] = {**event["review"], "decision": "feedback"}
    elif damage == "fingerprint":
        state["checkpoint"]["input_fingerprint"] = "sha256:" + "0" * 64
    elif damage == "blocked_event":
        events[:] = [event for event in events if event.get("type") != "topic_blocked"]
    else:
        event = next(
            item for item in events
            if item.get("stage") == CANONICAL_STAGES[0]
            and item.get("phase") == "commit"
        )
        event["idempotency_key"] = ["run_wrong", "topic_a", CANONICAL_STAGES[0], 1]

    source_dir = tmp_path / "runs/run_001"
    source_before = {path: path.read_bytes() for path in source_dir.rglob("*") if path.is_file()}
    with pytest.raises(ValueError):
        freeze_recovered_run(
            tmp_path / "runs", "run_002", "run_001", "topic_a", "explicit recovery",
            manifest, state, events, CANONICAL_STAGES[2], confirm=True,
        )

    assert not (tmp_path / "runs/run_002").exists()
    assert source_before == {
        path: path.read_bytes() for path in source_dir.rglob("*") if path.is_file()
    }


def test_freeze_recovered_run_requires_confirmation_and_preserves_occupied_destination(tmp_path):
    from editorial_batch import freeze_recovered_run

    manifest, state, events = blocked_source_run(tmp_path)
    with pytest.raises(ValueError, match="confirm"):
        freeze_recovered_run(
            tmp_path / "runs", "run_002", "run_001", "topic_a", "explicit recovery",
            manifest, state, events, CANONICAL_STAGES[2], confirm=False,
        )
    destination = tmp_path / "runs/run_002"
    destination.mkdir()
    marker = destination / "do-not-overwrite"
    marker.write_text("preserve")
    with pytest.raises(ValueError):
        freeze_recovered_run(
            tmp_path / "runs", "run_002", "run_001", "topic_a", "explicit recovery",
            manifest, state, events, CANONICAL_STAGES[2], confirm=True,
        )
    assert marker.read_text() == "preserve"


def test_freeze_recovered_run_rejects_symlinked_source_evidence(tmp_path):
    from editorial_batch import freeze_recovered_run

    manifest, state, events = blocked_source_run(tmp_path)
    artifact_path = tmp_path / "fixtures/topic_a/research-topic.md"
    artifact_bytes = artifact_path.read_bytes()
    external = tmp_path / "external-artifact.md"
    external.write_bytes(artifact_bytes)
    artifact_path.unlink()
    artifact_path.symlink_to(external)

    with pytest.raises(ValueError, match="symlink"):
        freeze_recovered_run(
            tmp_path / "runs", "run_002", "run_001", "topic_a", "explicit recovery",
            manifest, state, events, CANONICAL_STAGES[2], confirm=True,
        )

    assert artifact_path.is_symlink()
    assert external.read_bytes() == artifact_bytes
    assert not (tmp_path / "runs/run_002").exists()


def test_recover_blocked_run_resumes_at_source_stage_without_mutating_source_or_topic(tmp_path):
    from editorial_batch_runner import next_action, recover_blocked_run

    blocked_source_run(tmp_path)
    source_dir = tmp_path / "runs/run_001"
    topic_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    source_before = {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }

    recovered = recover_blocked_run(
        tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
        "Correctable review classification", confirm=True,
        topics_dir=tmp_path / "research/topics",
    )

    assert recovered["recovered_from"] == "run_001"
    action = next_action(tmp_path, tmp_path / "runs", "run_002")
    assert (action["topic_id"], action["stage"], action["cycle"]) == (
        "topic_a", CANONICAL_STAGES[2], 1,
    )
    assert source_before == {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }
    assert topic_status(tmp_path) == "researched"


def test_recover_first_stage_block_returns_runnable_research_action(tmp_path):
    from editorial_batch_runner import (
        continue_after_failure,
        next_action,
        recover_blocked_run,
    )

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    continue_after_failure(
        tmp_path / "runs", tmp_path, "run_001", "topic_a",
        "Reviewer response had an invalid literal evidence anchor.",
    )
    source_dir = tmp_path / "runs/run_001"
    topic_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    source_before = {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }

    recovered = recover_blocked_run(
        tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
        "Correct the review output and continue the authorized topic.",
        confirm=True,
        topics_dir=tmp_path / "research/topics",
    )

    assert recovered["recovered_from"] == "run_001"
    action = next_action(tmp_path, tmp_path / "runs", "run_002")
    assert (action["topic_id"], action["stage"], action["cycle"]) == (
        "topic_a", CANONICAL_STAGES[0], 1,
    )
    assert source_before == {
        path: path.read_bytes()
        for path in [*source_dir.rglob("*"), topic_path]
        if path.is_file()
    }


def test_recover_first_stage_rejects_later_stage_orphan_intent(tmp_path):
    from editorial_batch_runner import (
        continue_after_failure,
        recover_blocked_run,
    )

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    continue_after_failure(
        tmp_path / "runs", tmp_path, "run_001", "topic_a",
        "Reviewer response had an invalid literal evidence anchor.",
    )

    events_path = tmp_path / "runs/run_001/events.yaml"
    document = yaml.safe_load(events_path.read_text(encoding="utf-8"))
    stage = CANONICAL_STAGES[1]
    artifact_path = f"fixtures/topic_a/{stage}.md"
    document["events"].append({
        "event_id": f"evt_{len(document['events']) + 1:04d}",
        "phase": "intent",
        "idempotency_key": ["run_001", "topic_a", stage, 1],
        "stage": stage,
        "cycle": 1,
        "artifact_path": artifact_path,
        "result_path": (
            f"runs/run_001/topics/topic_a/results/{stage}-cycle-01.yaml"
        ),
        "review_path": (
            f"runs/run_001/topics/topic_a/reviews/{stage}-cycle-01.yaml"
        ),
        "result": {"artifact": artifact_path},
        "review": approved_review(artifact_path),
    })
    events_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    source_before = {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }

    with pytest.raises(ValueError, match="pending intent"):
        recover_blocked_run(
            tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
            "Reject source events that contain an intent beyond the blocked stage.",
            confirm=True,
            topics_dir=tmp_path / "research/topics",
        )

    assert not (tmp_path / "runs/run_002").exists()
    assert source_before == {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }


def test_recovered_first_stage_rejects_source_later_stage_orphan_intent(tmp_path):
    from editorial_batch_runner import next_action

    recover_first_stage_block(tmp_path)
    events_path = tmp_path / "runs/run_001/events.yaml"
    document = yaml.safe_load(events_path.read_text(encoding="utf-8"))
    stage = CANONICAL_STAGES[1]
    artifact_path = f"fixtures/topic_a/{stage}.md"
    document["events"].append({
        "event_id": f"evt_{len(document['events']) + 1:04d}",
        "phase": "intent",
        "idempotency_key": ["run_001", "topic_a", stage, 1],
        "stage": stage,
        "cycle": 1,
        "artifact_path": artifact_path,
        "result_path": (
            f"runs/run_001/topics/topic_a/results/{stage}-cycle-01.yaml"
        ),
        "review_path": (
            f"runs/run_001/topics/topic_a/reviews/{stage}-cycle-01.yaml"
        ),
        "result": {"artifact": artifact_path},
        "review": approved_review(artifact_path),
    })
    events_path.write_text(yaml.safe_dump(document), encoding="utf-8")
    target_before = {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_002").rglob("*")
        if path.is_file()
    }
    source_before = events_path.read_bytes()

    with pytest.raises(ValueError, match="pending intent"):
        next_action(tmp_path, tmp_path / "runs", "run_002")

    assert target_before == {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_002").rglob("*")
        if path.is_file()
    }
    assert events_path.read_bytes() == source_before


@pytest.mark.parametrize(
    "damage",
    [
        "missing_source_ids",
        "self_reference",
        "contradictory_blocked_stage",
        "blank_reason",
        "selection_mismatch",
        "missing_source_block_event",
        "empty_target_checkpoint",
        "empty_source_checkpoint",
    ],
)
def test_recovered_first_stage_rejects_invalid_lineage(tmp_path, damage):
    from editorial_batch_runner import next_action

    recover_first_stage_block(tmp_path)
    manifest_path = tmp_path / "runs/run_002/manifest.yaml"
    manifest = yaml.safe_load(manifest_path.read_text())
    recovery = manifest["recovery"]
    if damage == "missing_source_ids":
        manifest.pop("recovered_from")
        recovery.pop("recovered_from")
    elif damage == "self_reference":
        manifest["recovered_from"] = "run_002"
        recovery["recovered_from"] = "run_002"
    elif damage == "contradictory_blocked_stage":
        recovery["blocked_stage"] = CANONICAL_STAGES[1]
    elif damage == "blank_reason":
        recovery["reason"] = " "
    elif damage == "selection_mismatch":
        manifest["selection"] = "topic_other"
    elif damage == "missing_source_block_event":
        source_events_path = tmp_path / "runs/run_001/events.yaml"
        source_events = yaml.safe_load(source_events_path.read_text())
        source_events["events"] = []
        source_events_path.write_text(
            yaml.safe_dump(source_events), encoding="utf-8",
        )
    elif damage == "empty_target_checkpoint":
        state_path = tmp_path / "runs/run_002/topics/topic_a/state.yaml"
        state = yaml.safe_load(state_path.read_text())
        state["checkpoint"] = {}
        state_path.write_text(yaml.safe_dump(state), encoding="utf-8")
    elif damage == "empty_source_checkpoint":
        state_path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
        state = yaml.safe_load(state_path.read_text())
        state["checkpoint"] = {}
        state_path.write_text(yaml.safe_dump(state), encoding="utf-8")
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")

    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_002")


def test_recovered_first_stage_resumes_complete_pending_intent(tmp_path):
    from editorial_batch_runner import commit_stage, next_action

    recover_first_stage_block(tmp_path)
    output = install_first_stage_intent(tmp_path, complete=True)
    action = next_action(tmp_path, tmp_path / "runs", "run_002")

    assert (action["topic_id"], action["stage"], action["cycle"]) == (
        "topic_a", CANONICAL_STAGES[0], 1,
    )
    assert action["artifact_path"] == output.artifact_path
    commit_stage(
        tmp_path, tmp_path / "runs", "run_002", "topic_a",
        CANONICAL_STAGES[0], 1, output,
    )
    next_action_after_commit = next_action(
        tmp_path, tmp_path / "runs", "run_002",
    )
    assert next_action_after_commit["stage"] == CANONICAL_STAGES[1]


def test_recovered_first_stage_incomplete_pending_intent_stops_without_mutation(tmp_path):
    from editorial_batch_runner import commit_stage, next_action

    recover_first_stage_block(tmp_path)
    output = install_first_stage_intent(tmp_path, complete=False)
    action = next_action(tmp_path, tmp_path / "runs", "run_002")
    assert action["artifact_path"] == output.artifact_path
    before = {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_002").rglob("*")
        if path.is_file()
    }

    with pytest.raises(ValueError, match="pending intent evidence is incomplete"):
        commit_stage(
            tmp_path, tmp_path / "runs", "run_002", "topic_a",
            CANONICAL_STAGES[0], 1, output,
        )

    assert before == {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_002").rglob("*")
        if path.is_file()
    }


def test_recovered_first_stage_rejects_symlinked_source_state_parent(tmp_path):
    from editorial_batch_runner import next_action

    recover_first_stage_block(tmp_path)
    source_run = tmp_path / "runs/run_001"
    source_topics = source_run / "topics"
    external_topics = tmp_path / "external-source-topics"
    external_topic = external_topics / "topic_a"
    external_topic.mkdir(parents=True)
    (external_topic / "state.yaml").write_bytes(
        (source_topics / "topic_a/state.yaml").read_bytes()
    )
    source_topics.rename(tmp_path / "original-source-topics")
    source_topics.symlink_to(external_topics, target_is_directory=True)

    with pytest.raises(ValueError, match="source block evidence"):
        next_action(tmp_path, tmp_path / "runs", "run_002")


@pytest.mark.parametrize(
    "damage",
    ["no_confirmation", "blank_reason", "topic_status", "source_not_blocked",
     "unapproved_prefix", "occupied_destination"],
)
def test_recover_blocked_run_rejects_invalid_recovery_without_partial_destination(
    tmp_path, damage,
):
    from editorial_batch_runner import recover_blocked_run

    blocked_source_run(tmp_path)
    topics_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    if damage == "topic_status":
        document = yaml.safe_load(topics_path.read_text())
        document["topics"][0]["status"] = "ready_for_research"
        topics_path.write_text(yaml.safe_dump(document))
    elif damage == "source_not_blocked":
        state_path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
        state = yaml.safe_load(state_path.read_text())
        state["status"] = "running"
        state_path.write_text(yaml.safe_dump(state))
    elif damage == "unapproved_prefix":
        review_path = (
            tmp_path / "runs/run_001/topics/topic_a/reviews"
            / f"{CANONICAL_STAGES[1]}-cycle-01.yaml"
        )
        review = yaml.safe_load(review_path.read_text())
        review["decision"] = "feedback"
        review_path.write_text(yaml.safe_dump(review))
    elif damage == "occupied_destination":
        destination = tmp_path / "runs/run_002"
        destination.mkdir()
        (destination / "keep").write_text("preserve")

    with pytest.raises(ValueError):
        recover_blocked_run(
            tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
            "" if damage == "blank_reason" else "explicit recovery",
            confirm=damage != "no_confirmation",
            topics_dir=tmp_path / "research/topics",
        )

    assert not (tmp_path / "runs/run_002/manifest.yaml").exists()
    if damage == "occupied_destination":
        assert (tmp_path / "runs/run_002/keep").read_text() == "preserve"


def test_recovered_run_retries_required_fix_without_hard_failure(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import attempt_stage, recover_blocked_run

    blocked_source_run(tmp_path)
    recover_blocked_run(
        tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
        "Correctable review classification", confirm=True,
        topics_dir=tmp_path / "research/topics",
    )
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[2])
    output = replace(output, review=required_fix_review(output.artifact_path))

    result = attempt_stage(
        tmp_path, tmp_path / "runs", "run_002", "topic_a",
        CANONICAL_STAGES[2], 1, output,
        topics_dir=tmp_path / "research/topics",
    )

    assert result["status"] == "retry"
    assert result["feedback"] == output.review["feedback"]


def test_recovered_run_keeps_real_hard_failure_terminal(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import attempt_stage, recover_blocked_run

    blocked_source_run(tmp_path)
    recover_blocked_run(
        tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
        "Correctable review classification", confirm=True,
        topics_dir=tmp_path / "research/topics",
    )
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[2])
    output = replace(output, review={
        **output.review, "hard_failures": ["still a hard failure"],
    })

    result = attempt_stage(
        tmp_path, tmp_path / "runs", "run_002", "topic_a",
        CANONICAL_STAGES[2], 1, output,
        topics_dir=tmp_path / "research/topics",
    )

    assert result["status"] == "blocked"
    recovered_state = yaml.safe_load(
        (tmp_path / "runs/run_002/topics/topic_a/state.yaml").read_text()
    )
    assert recovered_state["status"] == "blocked"
    assert recovered_state["current_stage"] == CANONICAL_STAGES[2]


@pytest.mark.parametrize("link_parent", [False, True])
def test_recover_blocked_run_rejects_symlinked_topics_directory(tmp_path, link_parent):
    from editorial_batch_runner import recover_blocked_run

    blocked_source_run(tmp_path)
    if link_parent:
        external = tmp_path / "external-research"
        external.mkdir()
        (external / "topics").symlink_to(
            tmp_path / "research/topics", target_is_directory=True,
        )
        (tmp_path / "research").rename(tmp_path / "research-original")
        (tmp_path / "research").symlink_to(external, target_is_directory=True)
    else:
        topics_alias = tmp_path / "topics-alias"
        topics_alias.symlink_to(
            tmp_path / "research/topics", target_is_directory=True,
        )

    with pytest.raises(ValueError, match="symlink"):
        recover_blocked_run(
            tmp_path, tmp_path / "runs", "run_001", "topic_a", "run_002",
            "explicit recovery", confirm=True,
            topics_dir=tmp_path / "research/topics" if link_parent else topics_alias,
        )

    assert not (tmp_path / "runs/run_002").exists()


def test_cli_recover_requires_explicit_confirmation_and_creates_recovery_run(tmp_path):
    blocked_source_run(tmp_path)
    args = (
        "recover", "--source-run-id", "run_001", "--topic-id", "topic_a",
        "--run-id", "run_002", "--reason", "Correctable review classification",
    )
    refused = cli(tmp_path, *args)
    assert refused.returncode != 0
    assert not (tmp_path / "runs/run_002").exists()

    accepted = cli(tmp_path, *args, "--confirm")
    assert accepted.returncode == 0, accepted.stderr
    assert json.loads(accepted.stdout)["recovered_from"] == "run_001"
    next_result = cli(tmp_path, "next", "--run-id", "run_002")
    assert json.loads(next_result.stdout)["stage"] == CANONICAL_STAGES[2]


@pytest.mark.parametrize("damage", [
    "identity", "queue_id", "queue_score", "queue_status", "queue_stage",
    "queued_later_stage", "running_without_stage", "blocked_without_stage",
    "completed_with_stage",
])
def test_prepare_recovered_run_rejects_invalid_legacy_source_without_writes(tmp_path, damage):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    source_manifest = tmp_path / "runs/run_001/manifest.yaml"
    source = yaml.safe_load(source_manifest.read_text())
    source["queue_fingerprint"] = "sha256:" + "0" * 64
    if damage == "identity":
        source["run_id"] = "run_other"
    elif damage == "queue_id":
        source["queue"][0]["topic_id"] = "not-a-topic"
    elif damage == "queue_score":
        source["queue"][0]["score"] = True
    elif damage == "queue_status":
        source["queue"][0]["status"] = "unknown"
    elif damage == "queued_later_stage":
        source["queue"][0]["current_stage"] = CANONICAL_STAGES[1]
    elif damage == "running_without_stage":
        source["queue"][0].update(status="running", current_stage=None)
    elif damage == "blocked_without_stage":
        source["queue"][0].update(status="blocked", current_stage=None)
    elif damage == "completed_with_stage":
        source["queue"][0].update(status="completed", current_stage=CANONICAL_STAGES[0])
    else:
        source["queue"][0]["current_stage"] = "unknown"
    source_manifest.write_text(yaml.safe_dump(source), encoding="utf-8")
    before = source_manifest.read_bytes()

    with pytest.raises(ValueError):
        prepare_recovered(tmp_path)

    assert not (tmp_path / "runs/run_002").exists()
    assert source_manifest.read_bytes() == before


def test_prepare_recovered_run_rejects_changed_backlog_before_creating_destination(tmp_path):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    source_manifest = tmp_path / "runs/run_001/manifest.yaml"
    source_bytes = source_manifest.read_bytes()

    topics_path = topic_file(tmp_path)
    document = yaml.safe_load(topics_path.read_text())
    document["topics"].append({
        "topic_id": "topic_b", "score": 80, "status": "ready_for_research",
        "novelty": {"verdict": "new"},
    })
    topics_path.write_text(yaml.safe_dump(document))
    (tmp_path / "content/backlog.md").write_text(
        "| topic_a | 91 | ready_for_research |\n| topic_b | 80 | ready_for_research |\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="source.*queue|queue.*source"):
        prepare_recovered(tmp_path, run_id="run_002", selection="all")

    assert not (tmp_path / "runs/run_002").exists()
    assert source_manifest.read_bytes() == source_bytes


@pytest.mark.parametrize("case", [
    "missing_source", "self_reference", "invalid_source", "occupied_destination",
    "destination_mismatch",
])
def test_prepare_recovered_run_fails_closed(tmp_path, case):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    source = "run_001"
    destination = "run_002"
    if case == "missing_source":
        source = "run_missing"
    elif case == "self_reference":
        destination = source
    elif case == "invalid_source":
        (tmp_path / "runs/run_001/manifest.yaml").write_text("not: [valid")
    elif case == "occupied_destination":
        (tmp_path / "runs/run_002").mkdir(parents=True)
        (tmp_path / "runs/run_002/notes.txt").write_text("preserve")
    elif case == "destination_mismatch":
        from editorial_batch_runner import prepare_batch
        prepare_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                      tmp_path / "research/topics", "1", "run_002")

    before = {path: path.read_bytes() for path in (tmp_path / "runs").rglob("*") if path.is_file()}
    with pytest.raises(ValueError):
        prepare_recovered(tmp_path, source=source, run_id=destination)
    after = {path: path.read_bytes() for path in (tmp_path / "runs").rglob("*") if path.is_file()}
    assert after == before


def test_prepare_cli_accepts_recovered_from(tmp_path):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    process = subprocess.run(
        [sys.executable, "-m", "editorial_batch_runner", "prepare",
         "--selection", "1", "--run-id", "run_002", "--recovered-from", "run_001"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30,
    )
    assert process.returncode == 0, process.stderr
    assert json.loads(process.stdout)["recovered_from"] == "run_001"


def test_stage_artifact_is_frozen_and_validates_fields(tmp_path):
    from dataclasses import FrozenInstanceError, asdict
    from editorial_batch_runner import StageArtifact
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    with pytest.raises(FrozenInstanceError):
        output.artifact_path = "elsewhere.md"
    for field, bad in [("artifact_path", "/absolute.md"),
                       ("artifact_path", "a/../b.md"),
                       ("artifact_path", "./a.md"),
                       ("artifact_path", "a//b.md"),
                       ("artifact_path", "a\\b.md"),
                       ("artifact_path", "C:/a.md"),
                       ("artifact_content", 12), ("result", []),
                       ("result", {"artifact": "wrong.md"})]:
        with pytest.raises(ValueError):
            StageArtifact(**{**asdict(output), field: bad})
    malformed_review = StageArtifact(**{**asdict(output), "review": []})
    assert malformed_review.review == []


def test_prepare_idempotent_and_empty_selection_rejected(tmp_path):
    fixture_one_ready_topic(tmp_path)
    first = prepare(tmp_path)
    manifest = tmp_path / "runs/run_001/manifest.yaml"
    before = manifest.read_bytes()
    assert prepare(tmp_path) == first
    assert manifest.read_bytes() == before
    assert first["queue"][0]["position"] == 1
    with pytest.raises(ValueError):
        prepare(tmp_path, "0")


def test_next_initial_resume_and_idempotent_commit(tmp_path):
    from editorial_batch_runner import next_action, commit_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    assert (action["topic_id"], action["stage"], action["cycle"], action["feedback"]) == (
        "topic_a", CANONICAL_STAGES[0], 1, [])
    output = approved_stage_artifact(tmp_path, "topic_a", action["stage"])
    args = (tmp_path, tmp_path / "runs", "run_001", "topic_a", action["stage"], 1, output)
    commit_stage(*args)
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    commit_stage(*args)
    assert all(p.read_bytes() == value for p, value in before.items())
    from dataclasses import replace
    with pytest.raises(ValueError, match="divergent"):
        commit_stage(*args[:-1], replace(output, artifact_content="different content"))
    assert next_action(tmp_path, tmp_path / "runs", "run_001")["stage"] == CANONICAL_STAGES[1]


def test_same_path_next_stage_replaces_only_artifact_proven_by_prior_checkpoint(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import commit_stage

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    artifact_path = "content/drafts/topic_a.md"
    stages = CANONICAL_STAGES[:6]
    for stage in stages[:-1]:
        output = approved_stage_artifact(tmp_path, "topic_a", stage)
        output = replace(output, artifact_path=artifact_path,
                         artifact_content=f"{stage} content\n",
                         result={"artifact": artifact_path},
                         review=approved_review(artifact_path))
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1, output)

    output = approved_stage_artifact(tmp_path, "topic_a", stages[-1])
    output = replace(output, artifact_path=artifact_path, artifact_content="humanized content\n",
                     result={"artifact": artifact_path},
                     review=approved_review(artifact_path, "humanization"))
    commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stages[-1], 1, output)

    assert (tmp_path / artifact_path).read_bytes() == b"humanized content\n"
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["checkpoint"]["stage"] == "humanize_gauntlet"
    assert state["checkpoint"]["last_artifact"] == artifact_path
    assert state["checkpoint"]["input_fingerprint"] == "sha256:" + hashlib.sha256(
        b"humanized content\n").hexdigest()


def _commit_shared_draft_prefix(root, stop_before):
    from dataclasses import replace
    from editorial_batch_runner import commit_stage

    fixture_one_ready_topic(root)
    prepare(root)
    artifact_path = "content/drafts/topic_a.md"
    for stage in CANONICAL_STAGES[:CANONICAL_STAGES.index(stop_before)]:
        output = approved_stage_artifact(root, "topic_a", stage)
        output = replace(output, artifact_path=artifact_path,
                         artifact_content=f"{stage} content\n",
                         result={"artifact": artifact_path},
                         review=approved_review(artifact_path))
        commit_stage(root, root / "runs", "run_001", "topic_a", stage, 1, output)
    return artifact_path


def test_tampered_prior_artifact_fails_closed_without_changing_any_bytes(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import commit_stage

    artifact_path = _commit_shared_draft_prefix(tmp_path, "humanize_gauntlet")
    artifact = tmp_path / artifact_path
    artifact.write_text("tampered prior artifact\n")
    output = approved_stage_artifact(tmp_path, "topic_a", "humanize_gauntlet")
    output = replace(output, artifact_path=artifact_path, artifact_content="new content\n",
                     result={"artifact": artifact_path},
                     review=approved_review(artifact_path, "humanization"))
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    with pytest.raises(ValueError):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", "humanize_gauntlet", 1, output)

    assert {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()} == before


def test_terminal_approved_candidate_recovers_commit_without_reexecution(tmp_path, monkeypatch):
    from dataclasses import replace
    import editorial_batch_runner as runner

    artifact_path = _commit_shared_draft_prefix(tmp_path, "humanize_gauntlet")
    calls = []
    original_commit = runner.commit_stage

    def interrupt_candidate_commit(*args, **kwargs):
        if args[4] == "humanize_gauntlet":
            raise OSError("canonical commit interrupted")
        return original_commit(*args, **kwargs)

    def first_callback(topic, stage, context):
        calls.append(stage)
        output = approved_stage_artifact(tmp_path, topic, stage)
        return replace(output, artifact_path=artifact_path, artifact_content="durable humanized draft\n",
                       result={"artifact": artifact_path},
                       review=approved_review(artifact_path, "humanization"))

    with monkeypatch.context() as patch:
        patch.setattr(runner, "commit_stage", interrupt_candidate_commit)
        with pytest.raises(OSError, match="canonical commit interrupted"):
            run_fixture(tmp_path, first_callback)

    assert calls == ["humanize_gauntlet"]
    assert (tmp_path / "runs/run_001/topics/topic_a/gauntlet/humanize_gauntlet/candidate.json").is_file()

    resumed = []
    def should_not_reexecute(topic, stage, context):
        assert stage != "humanize_gauntlet", "durable approved candidate reran executor/reviewer"
        resumed.append(stage)
        return approved_stage_artifact(tmp_path, topic, stage)

    assert run_fixture(tmp_path, should_not_reexecute)["status"] == "completed"
    assert resumed == CANONICAL_STAGES[CANONICAL_STAGES.index("humanize_gauntlet") + 1:]
    assert (tmp_path / artifact_path).read_text() == "durable humanized draft\n"


def test_same_path_replacement_crash_recovers_from_intent_bound_previous_artifact(tmp_path, monkeypatch):
    import editorial_batch
    from dataclasses import replace

    artifact_path = _commit_shared_draft_prefix(tmp_path, "humanize_gauntlet")
    previous = (tmp_path / artifact_path).read_bytes()
    original_write = editorial_batch._atomic_write
    def interrupt_after_replace(path, value):
        if Path(path).parent.name == "results" and Path(path).name.startswith("humanize_gauntlet-"):
            raise OSError("after artifact replacement")
        return original_write(path, value)
    output = approved_stage_artifact(tmp_path, "topic_a", "humanize_gauntlet")
    output = replace(output, artifact_path=artifact_path,
                     artifact_content="durable humanized draft\n",
                     result={"artifact": artifact_path},
                     review=approved_review(artifact_path, "humanization"))
    with monkeypatch.context() as patch:
        patch.setattr(editorial_batch, "_atomic_write", interrupt_after_replace)
        from editorial_batch_runner import commit_stage
        with pytest.raises(OSError, match="after artifact replacement"):
            commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a",
                         "humanize_gauntlet", 1, output)

    assert (tmp_path / artifact_path).read_bytes() == b"durable humanized draft\n"
    backup = tmp_path / "runs/run_001/topics/topic_a/backups/humanize_gauntlet-cycle-01.bin"
    assert backup.read_bytes() == previous
    calls = []
    import editorial_batch_runner as runner
    original_commit = runner.commit_stage
    def track_commit(*args, **kwargs):
        calls.append(args[4])
        return original_commit(*args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(runner, "commit_stage", track_commit)
        from editorial_batch_runner import run_batch
        result = run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                           tmp_path / "research/topics", "1", "run_001",
                           lambda topic, stage, context: (
                               pytest.fail("recovery reran executor/reviewer")
                        if stage == "humanize_gauntlet"
                               else approved_stage_artifact(tmp_path, topic, stage)))
    assert result["status"] == "completed"
    assert calls == CANONICAL_STAGES[CANONICAL_STAGES.index("humanize_gauntlet"):]
    assert (tmp_path / artifact_path).read_bytes() == b"durable humanized draft\n"
    assert not backup.exists()


@pytest.mark.parametrize("damage", ["missing_backup", "divergent_backup", "intent"])
def test_interrupted_same_path_transition_corruption_fails_closed_unchanged(tmp_path, monkeypatch, damage):
    import editorial_batch
    from dataclasses import replace

    artifact_path = _commit_shared_draft_prefix(tmp_path, "humanize_gauntlet")
    original_write = editorial_batch._atomic_write
    def interrupt_after_replace(path, value):
        if Path(path).parent.name == "results" and Path(path).name.startswith("humanize_gauntlet-"):
            raise OSError("after artifact replacement")
        return original_write(path, value)
    output = approved_stage_artifact(tmp_path, "topic_a", "humanize_gauntlet")
    output = replace(output, artifact_path=artifact_path, artifact_content="new bytes\n",
                     result={"artifact": artifact_path},
                     review=approved_review(artifact_path, "humanization"))
    from editorial_batch_runner import commit_stage, next_action
    with monkeypatch.context() as patch:
        patch.setattr(editorial_batch, "_atomic_write", interrupt_after_replace)
        with pytest.raises(OSError):
            commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a",
                         "humanize_gauntlet", 1, output)
    backup = tmp_path / "runs/run_001/topics/topic_a/backups/humanize_gauntlet-cycle-01.bin"
    if damage == "missing_backup":
        backup.unlink()
    elif damage == "divergent_backup":
        backup.write_bytes(b"not the previous checkpoint")
    else:
        events_path = tmp_path / "runs/run_001/events.yaml"
        events = yaml.safe_load(events_path.read_text())
        pending = next(event for event in events["events"] if event["phase"] == "intent"
                        and event["stage"] == "humanize_gauntlet")
        pending["artifact_fingerprint"] = "sha256:" + "0" * 64
        events_path.write_text(yaml.safe_dump(events))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_001")
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("damage", ["missing", "divergent", "gap", "manifest", "checkpoint", "events"])
def test_next_rejects_invalid_checkpoint_before_callback(tmp_path, damage):
    from editorial_batch_runner import commit_stage, next_action, run_batch
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
    state = yaml.safe_load(path.read_text())
    if damage == "missing":
        path.unlink()
    elif damage == "divergent":
        (tmp_path / output.artifact_path).write_text("tampered")
    elif damage == "gap":
        state["completed_stages"].append(CANONICAL_STAGES[2])
        path.write_text(yaml.safe_dump(state))
    elif damage == "checkpoint":
        state.pop("checkpoint")
        path.write_text(yaml.safe_dump(state))
    elif damage == "events":
        (tmp_path / "runs/run_001/events.yaml").write_text(
            yaml.safe_dump({"contract_version": "1", "events": ["invalid record"]}))
    else:
        manifest_path = tmp_path / "runs/run_001/manifest.yaml"
        manifest = yaml.safe_load(manifest_path.read_text())
        manifest["queue"][0]["current_stage"] = CANONICAL_STAGES[3]
        manifest_path.write_text(yaml.safe_dump(manifest))
    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_001")
    with pytest.raises(ValueError):
        run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                  tmp_path / "research/topics", "1", "run_001",
                  lambda *args: pytest.fail("invalid checkpoint reached callback"))


def test_commit_rejects_order_review_cycle_and_symlink_escape(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import commit_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    for invalid_stage, cycle, bad_output in [
        (CANONICAL_STAGES[1], 1, output), (stage, True, output), (stage, 0, output),
        (stage, 6, output),
        (stage, 1, replace(output, review=approved_review("other.md"))),
        (stage, 1, replace(output, review={**output.review, "hard_failures": ["blocked"]})),
    ]:
        with pytest.raises(ValueError):
            commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a",
                         invalid_stage, cycle, bad_output)
    (tmp_path / "escape").symlink_to(tmp_path.parent, target_is_directory=True)
    escaped = replace(output, artifact_path="escape/out.md", result={"artifact": "escape/out.md"},
                      review=approved_review("escape/out.md"))
    with pytest.raises(ValueError):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1, escaped)
    assert not (tmp_path / "runs/run_001/events.yaml").exists()


def cli(root, *args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    return subprocess.run([sys.executable, "-m", "editorial_batch_runner", *args],
                          cwd=root, env=env, capture_output=True, text=True, timeout=30)


def test_cli_invalid_editorial_anchor_returns_retry_without_mutation(tmp_path):
    from dataclasses import asdict
    from editorial_batch_runner import next_action

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    artifact_path = "research/briefs/topic_a.md"
    review = approved_review(artifact_path, "factual")
    review["evidence"] = {
        "context": "context",
        "causal_chain": "causal chain",
        "decision": "decision",
        "consequence": "consequence",
        "limits": "limits",
        "anchors": ["This exact quote does not appear in the artifact."],
    }
    from editorial_batch_runner import StageArtifact

    output = StageArtifact(
        artifact_path,
        ("A factual brief with enough content for editorial evidence validation. " * 10),
        {"artifact": artifact_path},
        review,
    )
    payload = tmp_path / "invalid-review.json"
    payload.write_text(json.dumps(asdict(output)))
    before = {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }
    topic_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    topic_before = topic_path.read_bytes()

    result = cli(
        tmp_path,
        "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
        "--stage", action["stage"], "--cycle", str(action["cycle"]),
        "--input", str(payload),
    )

    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["status"] == "review_retry"
    assert response["retryable"] is True
    assert (response["topic_id"], response["stage"], response["cycle"]) == (
        "topic_a", action["stage"], action["cycle"],
    )
    assert before == {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }
    assert topic_path.read_bytes() == topic_before
    assert next_action(tmp_path, tmp_path / "runs", "run_001") == action

    corrected_review = {
        **review,
        "evidence": {
            "context": "context",
            "causal_chain": "causal chain",
            "decision": "decision",
            "consequence": "consequence",
            "limits": "limits",
            "anchors": [
                "A factual brief with enough content for editorial evidence validation."
            ],
        },
    }
    corrected_payload = StageArtifact(
        artifact_path,
        "A factual brief with enough content for editorial evidence validation. " * 10,
        {"artifact": artifact_path},
        corrected_review,
    )
    payload.write_text(json.dumps(asdict(corrected_payload)))
    assert next_action(tmp_path, tmp_path / "runs", "run_001") == action
    corrected = cli(
        tmp_path,
        "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
        "--stage", action["stage"], "--cycle", str(action["cycle"]),
        "--input", str(payload),
    )
    assert corrected.returncode == 0, corrected.stderr
    assert json.loads(corrected.stdout)["status"] == "approved"
    assert (tmp_path / artifact_path).read_text() == corrected_payload.artifact_content
    events = yaml.safe_load(
        (tmp_path / "runs/run_001/events.yaml").read_text()
    )["events"]
    stage_commits = [
        event for event in events
        if event.get("phase") == "commit" and event.get("stage") == action["stage"]
    ]
    assert len(stage_commits) == 1


@pytest.mark.parametrize(
    "damage,expected_status",
    [
        ("hard_failure", "review_block"),
        ("malformed_scope", "review_retry"),
        ("non_object_review", "review_retry"),
        ("oversized_number", "review_retry"),
        ("journal", "error"),
        ("stale_cycle", "error"),
        ("cycle_limit", "error"),
        ("blank_artifact", "error"),
        ("orphan", "error"),
        ("orphan_artifact", "error"),
    ],
)
def test_review_retry_classification_follows_hard_failure_and_preflight(
    tmp_path, damage, expected_status,
):
    from dataclasses import asdict
    from editorial_batch_runner import StageArtifact, next_action

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    artifact_path = "research/briefs/topic_a.md"
    review = approved_review(artifact_path, "factual")
    review["evidence"] = {
        "context": "context",
        "causal_chain": "causal chain",
        "decision": "decision",
        "consequence": "consequence",
        "limits": "limits",
        "anchors": ["This exact quote does not appear in the artifact."],
    }
    if damage == "hard_failure":
        review["hard_failures"] = ["Primary source cannot be independently verified."]
    if damage == "malformed_scope":
        review["review_scope"] = ["factual"]
    if damage == "oversized_number":
        review["coverage"] = 10 ** 309
    if damage == "blank_artifact":
        review["criteria"] = {}
    if damage == "journal":
        directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet" / action["stage"]
        directory.mkdir(parents=True)
        (directory / "events.yaml").write_text("not json")
    if damage == "orphan":
        orphan = (
            tmp_path / "runs/run_001/topics/topic_a/results"
            / "research-topic-cycle-01.yaml"
        )
        orphan.parent.mkdir(parents=True)
        orphan.write_text("orphan evidence")
    if damage == "orphan_artifact":
        artifact = tmp_path / artifact_path
        artifact.parent.mkdir(parents=True)
        artifact.write_text("unrelated existing artifact")
    artifact_content = "" if damage == "blank_artifact" else (
        "A factual brief with enough content for evidence checks. " * 10
    )
    output = StageArtifact(
        artifact_path,
        artifact_content,
        {"artifact": artifact_path},
        review,
    )
    payload = tmp_path / "invalid-review-preflight.json"
    payload_data = asdict(output)
    if damage == "non_object_review":
        payload_data["review"] = ["review must be an object"]
    payload.write_text(json.dumps(payload_data))
    before = {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }
    topic_path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    topic_before = topic_path.read_bytes()
    cycle = (
        action["cycle"] + 1 if damage == "stale_cycle"
        else 9 if damage == "cycle_limit"
        else action["cycle"]
    )

    process = cli(
        tmp_path,
        "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
        "--stage", action["stage"], "--cycle", str(cycle), "--input", str(payload),
    )

    if expected_status in {"review_block", "review_retry"}:
        assert process.returncode == 0, process.stderr
        response = json.loads(process.stdout)
        assert response["status"] == expected_status
        if expected_status == "review_block":
            assert response["hard_failures"] == review["hard_failures"]
            assert response["failure_reasons"][0]["message"].endswith(
                "Primary source cannot be independently verified."
            )
        else:
            assert response["retryable"] is True
            assert response["state_unchanged"] is True
    else:
        assert process.returncode != 0
        assert json.loads(process.stderr)["status"] == expected_status
    assert before == {
        path: path.read_bytes()
        for path in (tmp_path / "runs/run_001").rglob("*")
        if path.is_file()
    }
    assert topic_path.read_bytes() == topic_before


def test_hard_failure_review_block_preserves_original_reason_without_artifact_commit(tmp_path):
    from dataclasses import asdict
    from editorial_batch_runner import StageArtifact, next_action

    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    artifact_path = "research/briefs/topic_a.md"
    hard_failure = "Primary source cannot be independently verified."
    review = approved_review(artifact_path, "factual")
    review["hard_failures"] = [hard_failure]
    review["evidence"] = {
        "context": "context",
        "causal_chain": "causal chain",
        "decision": "decision",
        "consequence": "consequence",
        "limits": "limits",
        "anchors": ["This exact quote does not appear in the artifact."],
    }
    output = StageArtifact(
        artifact_path,
        "A factual brief with enough content for evidence checks. " * 10,
        {"artifact": artifact_path},
        review,
    )
    payload = tmp_path / "hard-failure-review.json"
    payload.write_text(json.dumps(asdict(output)))

    attempted = cli(
        tmp_path,
        "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
        "--stage", action["stage"], "--cycle", str(action["cycle"]),
        "--input", str(payload),
    )

    assert attempted.returncode == 0, attempted.stderr
    response = json.loads(attempted.stdout)
    assert response["status"] == "review_block"
    assert response["hard_failures"] == [hard_failure]
    assert response["failure_reasons"] == [
        {"code": "review_hard_failure", "message": hard_failure}
    ]
    assert next_action(tmp_path, tmp_path / "runs", "run_001") == action
    block_payload = tmp_path / "hard-failure-block.json"
    block_payload.write_text(json.dumps({
        "error": response["error"],
        "failure_reasons": response["failure_reasons"],
    }))
    blocked = cli(
        tmp_path,
        "block", "--run-id", "run_001", "--topic-id", "topic_a",
        "--input", str(block_payload),
    )

    assert blocked.returncode == 0, blocked.stderr
    state = yaml.safe_load(
        (tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text()
    )
    assert state["status"] == "blocked"
    assert state["failure"]["failure_reasons"] == response["failure_reasons"]
    assert not (tmp_path / artifact_path).exists()


def test_cli_next_commit_block_and_structured_errors(tmp_path):
    from dataclasses import asdict
    fixture_one_ready_topic(tmp_path)
    assert cli(tmp_path, "prepare", "--selection", "1", "--run-id", "run_001").returncode == 0
    action = cli(tmp_path, "next", "--run-id", "run_001")
    assert json.loads(action.stdout)["stage"] == CANONICAL_STAGES[0]
    payload = tmp_path / "output.json"
    payload.write_text(json.dumps(asdict(approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0]))))
    committed = cli(tmp_path, "commit", "--run-id", "run_001", "--topic-id", "topic_a",
                    "--stage", CANONICAL_STAGES[0], "--cycle", "1", "--input", str(payload))
    assert committed.returncode == 0, committed.stderr
    assert isinstance(json.loads(committed.stdout), dict)
    payload.write_text(json.dumps({"error": "manual stop", "feedback": []}))
    blocked = cli(tmp_path, "block", "--run-id", "run_001", "--topic-id", "topic_a", "--input", str(payload))
    assert blocked.returncode == 0, blocked.stderr
    assert json.loads(blocked.stdout)["status"] == "blocked"
    for args in [("next", "--run-id", "run_missing"), ("commit",), ("unknown",),
                 ("block", "--run-id", "run_001", "--topic-id", "topic_a", "--input", str(payload))]:
        payload.write_text("error: YAML is not accepted")
        failed = cli(tmp_path, *args)
        assert failed.returncode != 0
        assert not failed.stdout
        assert json.loads(failed.stderr)["status"] == "error"


def test_sequential_queue_failure_isolation_and_terminal_noop(tmp_path):
    from editorial_batch_runner import run_batch, next_action, commit_stage
    fixture_one_ready_topic(tmp_path)
    path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    doc = yaml.safe_load(path.read_text())
    doc["topics"].append({**doc["topics"][0], "topic_id": "topic_b", "score": 80})
    path.write_text(yaml.safe_dump(doc))
    (tmp_path / "content/backlog.md").write_text("topic_b topic_a")
    seen = []
    def callback(topic_id, stage, context):
        seen.append((topic_id, stage))
        context["feedback"].append("isolated mutation")
        if topic_id == "topic_a":
            raise RuntimeError("fixture failure")
        return approved_stage_artifact(tmp_path, topic_id, stage)
    args = (tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
            tmp_path / "research/topics", "all", "run_001")
    result = run_batch(*args, callback)
    assert result["status"] == "blocked"
    assert seen == [("topic_a", CANONICAL_STAGES[0])] + [("topic_b", s) for s in CANONICAL_STAGES]
    assert next_action(tmp_path, tmp_path / "runs", "run_001")["status"] == "blocked"
    # A fully completed batch is read-only on resume, including the terminal commit.
    other = tmp_path / "other"
    other.mkdir()
    fixture_one_ready_topic(other)
    args = (other, other / "runs", other / "content/backlog.md", other / "research/topics", "1", "run_001")
    run_batch(*args, lambda t, s, c: approved_stage_artifact(other, t, s))
    assert next_action(other, other / "runs", "run_001")["status"] == "already_complete"
    before = {p: p.read_bytes() for p in other.rglob("*") if p.is_file()}
    assert run_batch(*args, lambda *a: pytest.fail("completed callback"))["status"] == "completed"
    terminal = approved_stage_artifact(other, "topic_a", CANONICAL_STAGES[-1])
    commit_stage(other, other / "runs", "run_001", "topic_a", CANONICAL_STAGES[-1], 1, terminal)
    assert all(p.read_bytes() == data for p, data in before.items())


def test_all_stages_without_terminal_status_fails_closed(tmp_path):
    from editorial_batch_runner import run_batch, next_action
    fixture_one_ready_topic(tmp_path)
    run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
              tmp_path / "research/topics", "1", "run_001",
              lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
    state = yaml.safe_load(path.read_text())
    state["status"] = "running"
    path.write_text(yaml.safe_dump(state))
    path = tmp_path / "runs/run_001/manifest.yaml"
    manifest = yaml.safe_load(path.read_text())
    manifest["queue"][0]["status"] = "running"
    path.write_text(yaml.safe_dump(manifest))
    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_001")


def test_blocking_review_stops_only_its_topic_and_preserves_metadata(tmp_path):
    from dataclasses import replace
    from editorial_batch_runner import run_batch
    fixture_one_ready_topic(tmp_path)
    seen = []
    def callback(topic_id, stage, context):
        assert context["feedback"] == []
        seen.append(stage)
        output = approved_stage_artifact(tmp_path, topic_id, stage)
        if stage == CANONICAL_STAGES[1]:
            return replace(output, review={**output.review, "hard_failures": ["fixture gate failure"]})
        return output
    result = run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                       tmp_path / "research/topics", "1", "run_001", callback)
    assert result["status"] == "blocked"
    assert seen == CANONICAL_STAGES[:2]
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["last_review"]["hard_failures"] == ["fixture gate failure"]
    assert state["failure"]["error"]
    assert state["completed_stages"] == CANONICAL_STAGES[:1]


def test_prepare_uses_ready_novelty_gate_and_score_order(tmp_path):
    fixture_one_ready_topic(tmp_path)
    path = tmp_path / "research/topics/topics_2026-11-09.yaml"
    doc = yaml.safe_load(path.read_text())
    base = doc["topics"][0]
    doc["topics"].extend([
        {**base, "topic_id": "topic_b", "score": 95},
        {**base, "topic_id": "topic_drafted", "score": 100, "status": "drafted"},
        {**base, "topic_id": "topic_invalid", "score": 100, "novelty": {}},
    ])
    path.write_text(yaml.safe_dump(doc))
    (tmp_path / "content/backlog.md").write_text("topic_invalid topic_a topic_drafted topic_b")
    assert [item["topic_id"] for item in prepare(tmp_path, "all")["queue"]] == ["topic_b", "topic_a"]


@pytest.mark.parametrize("payload", ["artifact_path: fixtures/test.md", "[]", "{}",
    json.dumps({"artifact_path": "/absolute.md", "artifact_content": "x",
                "result": {"artifact": "/absolute.md"}, "review": {}})])
def test_cli_commit_rejects_non_contract_input_without_writing(tmp_path, payload):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    path = tmp_path / "input.json"
    path.write_text(payload)
    process = cli(tmp_path, "commit", "--run-id", "run_001", "--topic-id", "topic_a",
                  "--stage", CANONICAL_STAGES[0], "--cycle", "1", "--input", str(path))
    assert process.returncode != 0
    assert not process.stdout
    assert json.loads(process.stderr)["status"] == "error"
    assert not (tmp_path / "runs/run_001/events.yaml").exists()


@pytest.mark.parametrize("metadata", [
    {"cycle_count": True}, {"cycle_count": 2}, {"review": []},
    {"review": approved_review("unknown.md")}, {"feedback": "bad"},
    {"feedback": [{"criterion": "clareza", "message": "not current feedback"}]},
    {"artifact_fingerprint": "sha256:" + "0" * 64},
    {"failure_reasons": "bad"}, {"failure_reasons": [{}]},
])
def test_block_rejects_invalid_or_divergent_metadata_without_writes(tmp_path, metadata):
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    path = tmp_path / "input.json"
    path.write_text(json.dumps({"error": "manual stop", **metadata}))
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    process = cli(tmp_path, "block", "--run-id", "run_001", "--topic-id", "topic_a", "--input", str(path))
    assert process.returncode != 0
    assert json.loads(process.stderr)["status"] == "error"
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("command", ["commit", "block"])
@pytest.mark.parametrize("outside_path", ["absolute", "parent", "symlink"])
def test_cli_rejects_input_outside_workspace(tmp_path, command, outside_path):
    from dataclasses import asdict
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    external = tmp_path.parent / (tmp_path.name + "-input.json")
    external.write_text(json.dumps({"error": "manual stop"} if command == "block" else
        asdict(approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0]))))
    if outside_path == "symlink":
        (tmp_path / "link.json").symlink_to(external)
        input_path = "link.json"
    else:
        input_path = str(external) if outside_path == "absolute" else "../" + external.name
    args = [command, "--run-id", "run_001", "--topic-id", "topic_a", "--input", input_path]
    if command == "commit":
        args += ["--stage", CANONICAL_STAGES[0], "--cycle", "1"]
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    process = cli(tmp_path, *args)
    assert process.returncode != 0
    assert json.loads(process.stderr)["status"] == "error"
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("key", [
    [[], "topic_a", "research-topic", 1], ["run_001", {}, "research-topic", 1],
    ["run_001", "topic_a", [], 1], ["run_001", "topic_a", "research-topic", True],
    ["run_other", "topic_a", "research-topic", 1],
    ["run_001", "topic_a", "research-topic", "1"],
])
def test_malformed_event_keys_fail_closed_before_callback_and_cli(tmp_path, key):
    from editorial_batch_runner import next_action, run_batch
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    path = tmp_path / "runs/run_001/events.yaml"
    path.write_text(yaml.safe_dump({"contract_version": "1", "events": [{
        "event_id": "evt_0001", "phase": "intent", "idempotency_key": key,
        "stage": "research-topic", "cycle": 1,
        "artifact_path": "fixtures/topic_a/research-topic.md",
        "result_path": "runs/run_001/topics/topic_a/results/research-topic-cycle-01.yaml",
        "review_path": "runs/run_001/topics/topic_a/reviews/research-topic-cycle-01.yaml",
        "result": {"artifact": "fixtures/topic_a/research-topic.md"},
        "review": approved_review("fixtures/topic_a/research-topic.md"),
    }]}))
    before = path.read_bytes()
    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_001")
    with pytest.raises(ValueError):
        run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                  tmp_path / "research/topics", "1", "run_001", lambda *a: pytest.fail("callback"))
    process = cli(tmp_path, "next", "--run-id", "run_001")
    assert process.returncode != 0
    assert not process.stdout
    assert json.loads(process.stderr)["status"] == "error"
    assert path.read_bytes() == before


@pytest.mark.parametrize("error", [OSError("partial persistence"), ValueError("integrity failure")])
def test_commit_failures_propagate_without_converting_to_block(tmp_path, monkeypatch, error):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    partial = tmp_path / "runs/run_001/partial.tmp"
    def broken_persist(*args, **kwargs):
        partial.write_text("partial write must remain untouched")
        raise error
    monkeypatch.setattr(runner, "persist_stage", broken_persist)
    monkeypatch.setattr(runner, "continue_after_failure", lambda *a, **k: pytest.fail("must not block persistence failures"))
    with pytest.raises(type(error), match=str(error)):
        runner.run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                         tmp_path / "research/topics", "1", "run_001",
                         lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    assert partial.read_text() == "partial write must remain untouched"
    assert not (tmp_path / "runs/run_001/topics/topic_a/state.yaml").exists()


def test_block_requires_live_sequential_action(tmp_path):
    from editorial_batch_runner import run_batch
    fixture_one_ready_topic(tmp_path)
    topics = tmp_path / "research/topics/topics_2026-11-09.yaml"
    document = yaml.safe_load(topics.read_text())
    document["topics"].append({**document["topics"][0], "topic_id": "topic_b", "score": 80})
    topics.write_text(yaml.safe_dump(document))
    (tmp_path / "content/backlog.md").write_text("topic_a topic_b")
    prepare(tmp_path, "all")
    path = tmp_path / "input.json"
    path.write_text(json.dumps({"error": "manual stop"}))
    for topic in ("topic_b",):
        assert cli(tmp_path, "block", "--run-id", "run_001", "--topic-id", topic,
                   "--input", str(path)).returncode != 0
    run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
              tmp_path / "research/topics", "all", "run_001",
              lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    process = cli(tmp_path, "block", "--run-id", "run_001", "--topic-id", "topic_a", "--input", str(path))
    assert process.returncode != 0
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_block_accepts_matching_checkpoint_metadata_and_rejects_reblocking(tmp_path):
    from editorial_batch_runner import commit_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    state_path = tmp_path / "runs/run_001/topics/topic_a/state.yaml"
    state = yaml.safe_load(state_path.read_text())
    payload = {"error": "manual stop", "cycle_count": 1, "review": state["checkpoint"]["review"],
               "artifact_fingerprint": state["checkpoint"]["input_fingerprint"], "feedback": [],
               "failure_reasons": [{"code": "manual_stop", "message": "author requested stop"}]}
    path = tmp_path / "input.json"
    path.write_text(json.dumps(payload))
    args = ("block", "--run-id", "run_001", "--topic-id", "topic_a", "--input", str(path))
    process = cli(tmp_path, *args)
    assert process.returncode == 0, process.stderr
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    assert cli(tmp_path, *args).returncode != 0
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_malformed_commit_path_is_integrity_value_error(tmp_path):
    from editorial_batch_runner import commit_stage, next_action
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1,
                 approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0]))
    path = tmp_path / "runs/run_001/events.yaml"
    document = yaml.safe_load(path.read_text())
    document["events"][-1]["review_path"] = ["malformed"]
    path.write_text(yaml.safe_dump(document))
    with pytest.raises(ValueError):
        next_action(tmp_path, tmp_path / "runs", "run_001")


def run_fixture(root, callback):
    from editorial_batch_runner import run_batch
    return run_batch(root, root / "runs", root / "content/backlog.md",
                     root / "research/topics", "1", "run_001", callback)


def required_fix_review(path):
    return {**approved_review(path), "decision": "feedback", "review_scope": "editorial",
            "feedback": [{"criterion": "clareza", "message": "Explain the mechanism fully",
                          "kind": "required_fix"},
                         {"criterion": "densidade", "message": "Optional example",
                          "kind": "optional_suggestion"}]}


def test_cli_attempt_retries_then_commits_approved_review(tmp_path):
    from dataclasses import asdict, replace
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    path = tmp_path / "input.json"
    path.write_text(json.dumps(asdict(replace(output, review=required_fix_review(output.artifact_path)))))
    args = ("--run-id", "run_001", "--topic-id", "topic_a", "--stage", stage)
    attempt = cli(tmp_path, "attempt", *args, "--cycle", "1", "--input", str(path))
    assert attempt.returncode == 0, attempt.stderr
    result = json.loads(attempt.stdout)
    assert result["status"] == "retry"
    assert result["feedback"] == required_fix_review(output.artifact_path)["feedback"]
    assert not (tmp_path / "runs/run_001/events.yaml").exists()
    action = json.loads(cli(tmp_path, "next", "--run-id", "run_001").stdout)
    assert action["cycle"] == 2
    assert action["feedback"] == result["feedback"]
    path.write_text(json.dumps(asdict(output)))
    attempt = cli(tmp_path, "attempt", *args, "--cycle", "2", "--input", str(path))
    assert attempt.returncode == 0, attempt.stderr
    assert json.loads(attempt.stdout)["status"] == "approved"
    events = yaml.safe_load((tmp_path / "runs/run_001/events.yaml").read_text())["events"]
    assert len([e for e in events if e["phase"] == "commit"]) == 1


def test_cli_attempt_fifth_retry_blocks_without_commit(tmp_path):
    from dataclasses import asdict, replace
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    path = tmp_path / "input.json"
    path.write_text(json.dumps(asdict(replace(output, review=required_fix_review(output.artifact_path)))))
    for cycle in range(1, 6):
        process = cli(tmp_path, "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
                      "--stage", stage, "--cycle", str(cycle), "--input", str(path))
        assert process.returncode == 0, process.stderr
        assert json.loads(process.stdout)["status"] == ("blocked" if cycle == 5 else "retry")
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["cycle_count"] == 5
    assert state["completed_stages"] == []


@pytest.mark.parametrize("damage", ["schema", "journal"])
def test_cli_attempt_invalid_input_or_journal_is_read_only(tmp_path, damage):
    from dataclasses import asdict
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = asdict(approved_stage_artifact(tmp_path, "topic_a", stage))
    if damage == "schema":
        output["review"]["criteria"] = {}
    else:
        directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet" / stage
        directory.mkdir(parents=True)
        (directory / "events.yaml").write_text("not json")
    path = tmp_path / "input.json"
    path.write_text(json.dumps(output))
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    process = cli(tmp_path, "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
                  "--stage", stage, "--cycle", "1", "--input", str(path))
    if damage == "schema":
        assert process.returncode == 0, process.stderr
        assert json.loads(process.stdout)["status"] == "review_retry"
    else:
        assert process.returncode != 0
        assert json.loads(process.stderr)["status"] == "error"
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_cli_attempt_missing_review_event_fails_before_candidate_write(tmp_path):
    from dataclasses import asdict, replace
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    path = tmp_path / "input.json"
    path.write_text(json.dumps(asdict(replace(output, review=required_fix_review(output.artifact_path)))))
    def attempt(cycle):
        return cli(tmp_path, "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
                   "--stage", stage, "--cycle", str(cycle), "--input", str(path))
    assert attempt(1).returncode == 0
    events = tmp_path / "runs/run_001/topics/topic_a/gauntlet" / stage / "events.yaml"
    events.write_text(json.dumps(json.loads(events.read_text())[:-1]))
    changed = replace(output, artifact_content="A different second attempt",
                      review=required_fix_review(output.artifact_path))
    path.write_text(json.dumps(asdict(changed)))
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    assert attempt(2).returncode != 0
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_cli_attempt_historical_nonretry_review_fails_before_mutation(tmp_path):
    from dataclasses import asdict, replace
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    output = approved_stage_artifact(tmp_path, "topic_a", stage)
    path = tmp_path / "input.json"
    path.write_text(json.dumps(asdict(replace(output, review=required_fix_review(output.artifact_path)))))
    def attempt(cycle):
        return cli(tmp_path, "attempt", "--run-id", "run_001", "--topic-id", "topic_a",
                   "--stage", stage, "--cycle", str(cycle), "--input", str(path))
    assert attempt(1).returncode == 0
    directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet" / stage
    candidate = json.loads((directory / "candidate.json").read_text())
    # Valid schema, but a coverage gap lacking its related required fix is terminal.
    review = {**candidate["review"], "coverage": 0.98, "coverage_gaps": ["densidade"]}
    candidate["review"] = review
    (directory / "candidate.json").write_text(json.dumps(candidate))
    journal_review = {**review, "artifact": "candidate.json"}
    cycle_file = directory / "cycle-01.yaml"
    cycle_data = json.loads(cycle_file.read_text())
    cycle_data["review"] = journal_review
    cycle_file.write_text(json.dumps(cycle_data))
    events_file = directory / "events.yaml"
    events = json.loads(events_file.read_text())
    events[-1]["review"] = journal_review
    events_file.write_text(json.dumps(events))
    path.write_text(json.dumps(asdict(replace(output, artifact_content="changed"))))
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    assert cli(tmp_path, "next", "--run-id", "run_001").returncode != 0
    assert attempt(2).returncode != 0
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_attempt_rejects_unanchored_editorial_review_before_journal(tmp_path):
    from editorial_batch_runner import StageArtifact, attempt_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    artifact = "research/briefs/topic_a.md"
    review = {**approved_review(artifact), "evidence": {
        "context": "context", "causal_chain": "causal", "decision": "decision",
        "consequence": "consequence", "limits": "limits", "anchors": ["absent quote"]}}
    output = StageArtifact(artifact, "Actual content " * 50, {"artifact": artifact}, review)
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="evidence"):
        attempt_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_attempt_persistence_error_is_not_converted_to_block(tmp_path, monkeypatch):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    def fail(*args, **kwargs):
        raise OSError("journal interrupted")
    monkeypatch.setattr(runner.gauntlet_loop, "_journal_review", fail)
    monkeypatch.setattr(runner, "continue_after_failure", lambda *a, **k: pytest.fail("must not block"))
    with pytest.raises(OSError, match="journal interrupted"):
        runner.attempt_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    assert not (tmp_path / "runs/run_001/topics/topic_a/state.yaml").exists()
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        runner.next_action(tmp_path, tmp_path / "runs", "run_001")
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_attempt_orphan_canonical_result_is_read_only(tmp_path):
    from editorial_batch_runner import attempt_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    stage = CANONICAL_STAGES[0]
    orphan = tmp_path / "runs/run_001/topics/topic_a/results/research-topic-cycle-01.yaml"
    orphan.parent.mkdir(parents=True)
    orphan.write_text("unresolved evidence")
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="orphan"):
        attempt_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", stage, 1,
                      approved_stage_artifact(tmp_path, "topic_a", stage))
    assert {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()} == before


def test_gauntlet_retry_passes_full_feedback_and_commits_only_terminal_approval(tmp_path, monkeypatch):
    from dataclasses import replace
    import editorial_batch_runner as runner
    from gauntlet_loop import run_gauntlet
    fixture_one_ready_topic(tmp_path)
    calls, gauntlets = [], []
    def observed_gauntlet(*args, **kwargs):
        gauntlets.append(kwargs)
        return run_gauntlet(*args, **kwargs)
    monkeypatch.setattr(runner, "run_gauntlet", observed_gauntlet, raising=False)
    first_review = None
    def callback(topic, stage, context):
        nonlocal first_review
        calls.append((stage, context["cycle"]))
        output = approved_stage_artifact(tmp_path, topic, stage)
        if stage == CANONICAL_STAGES[0]:
            assert not (tmp_path / output.artifact_path).exists()
            assert not (tmp_path / "runs/run_001/topics/topic_a/state.yaml").exists()
            if context["cycle"] == 1:
                first_review = required_fix_review(output.artifact_path)
                return replace(output, review=first_review)
            assert context["feedback"] == first_review["feedback"]
            assert context["last_review"] == first_review
        return output
    assert run_fixture(tmp_path, callback)["status"] == "completed"
    assert calls == [(CANONICAL_STAGES[0], 1), (CANONICAL_STAGES[0], 2)] + [
        (s, 1) for s in CANONICAL_STAGES[1:]]
    assert len(gauntlets) == len(CANONICAL_STAGES)
    result = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/results/research-topic-cycle-02.yaml").read_text())
    assert result["gauntlet_reviews"] == [first_review, approved_review(first_review["artifact"])]
    events = yaml.safe_load((tmp_path / "runs/run_001/events.yaml").read_text())["events"]
    assert [(e["stage"], e["cycle"]) for e in events if e["phase"] == "commit"] == [
        (CANONICAL_STAGES[0], 2)] + [(s, 1) for s in CANONICAL_STAGES[1:]]


def test_humanization_gauntlet_has_three_total_reviews_and_stays_blocked(tmp_path):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    humanize_index = CANONICAL_STAGES.index("humanize_gauntlet")
    commit_prefix(tmp_path, humanize_index)
    calls = []

    def callback(topic, stage, context):
        if stage != "humanize_gauntlet":
            return approved_stage_artifact(tmp_path, topic, stage)
        calls.append((stage, context["cycle"]))
        if context["cycle"] == 1:
            assert "last_review" not in context
        else:
            assert context["last_review"]["review_scope"] == "humanization"
            assert context["feedback"] == context["last_review"]["feedback"]
        output = approved_stage_artifact(tmp_path, topic, stage)
        review = {
            **output.review,
            "decision": "feedback",
            "review_scope": "humanization",
            "criteria": {**output.review["criteria"], "tom humano": 9},
            "feedback": [{
                "criterion": "tom humano",
                "message": "Remova apenas a fórmula genérica; preserve o contexto e a voz.",
                "kind": "required_fix",
            }],
        }
        return replace(output, review=review)

    result = run_fixture(tmp_path, callback)

    assert result["status"] == "blocked"
    assert calls == [("humanize_gauntlet", 1), ("humanize_gauntlet", 2),
                     ("humanize_gauntlet", 3)]
    state = yaml.safe_load(
        (tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text()
    )
    assert state["cycle_count"] == 3
    assert state["completed_stages"] == CANONICAL_STAGES[:humanize_index]
    assert topic_status(tmp_path) == "researched"


def test_humanization_stage_rejects_a_review_from_another_scope(tmp_path):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)

    def callback(topic, stage, context):
        output = approved_stage_artifact(tmp_path, topic, stage)
        if stage == "humanize_gauntlet":
            return replace(output, review=approved_review(output.artifact_path, "editorial"))
        return output

    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    state = yaml.safe_load(
        (tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text()
    )
    assert state["status"] == "blocked"
    assert state["completed_stages"] == CANONICAL_STAGES[:-1]
    assert topic_status(tmp_path) == "researched"


@pytest.mark.parametrize("failure", ["hard_failure", "schema", "json", "object",
                                     "coverage_absent", "coverage_mismatch", "exhausted"])
def test_gauntlet_fail_closed_persists_audit_and_never_calls_later_stage(tmp_path, failure):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    seen, reviews = [], []
    def callback(topic, stage, context):
        seen.append((stage, context["cycle"]))
        output = approved_stage_artifact(tmp_path, topic, stage)
        review = required_fix_review(output.artifact_path)
        if failure == "hard_failure":
            review = {**output.review, "hard_failures": ["untraceable evidence"]}
        elif failure == "schema":
            review = {**output.review, "criteria": {"clareza": 10}}
        elif failure == "json":
            return "{invalid json"
        elif failure == "object":
            # Model an invalid reviewer payload after the frozen shell was built.
            output.review.clear()
            output.review.update({"decision": []})
            review = output.review
        elif failure.startswith("coverage"):
            review = {**output.review, "review_scope": "editorial", "coverage": 0.98,
                      "coverage_gaps": ["clareza"]}
            if failure == "coverage_mismatch":
                review["feedback"] = [{"criterion": "densidade", "message": "Unrelated fix",
                                       "kind": "required_fix"}]
        reviews.append(review)
        if context["cycle"] > 1:
            assert context["feedback"] == reviews[-2]["feedback"]
        return replace(output, review=review)
    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    count = 5 if failure == "exhausted" else 1
    assert seen == [(CANONICAL_STAGES[0], n) for n in range(1, count + 1)]
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["status"] == "blocked"
    assert state["cycle_count"] == count
    assert state["completed_stages"] == []
    assert state["failure"]["error"]
    if reviews:
        audited = [json.loads(r["message"])["review"] for r in state["failure"]["failure_reasons"]
                   if r["code"] == "gauntlet_review"]
        assert audited == reviews
    assert not list((tmp_path / "runs").rglob("results/*.yaml"))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert run_fixture(tmp_path, lambda *a: pytest.fail("blocked topic was retried"))["status"] == "blocked"
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_restart_after_committed_stage_skips_it_and_corruption_is_read_only(tmp_path, monkeypatch):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    original = runner.commit_stage
    def interrupted_commit(*args, **kwargs):
        result = original(*args, **kwargs)
        raise KeyboardInterrupt("after committed stage")
    with monkeypatch.context() as patch:
        patch.setattr(runner, "commit_stage", interrupted_commit)
        with pytest.raises(KeyboardInterrupt):
            run_fixture(tmp_path, lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    seen = []
    def resumed(topic, stage, context):
        seen.append(stage)
        return approved_stage_artifact(tmp_path, topic, stage)
    with monkeypatch.context() as patch:
        patch.setattr(runner, "commit_stage", interrupted_commit)
        with pytest.raises(KeyboardInterrupt):
            run_fixture(tmp_path, resumed)
    assert seen == CANONICAL_STAGES[1:2]
    path = tmp_path / "runs/run_001/events.yaml"
    document = yaml.safe_load(path.read_text())
    document["events"][-1]["cycle"] = 5
    path.write_text(yaml.safe_dump(document))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        run_fixture(tmp_path, lambda *a: pytest.fail("corruption reached callback"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("cycle", range(1, 6))
def test_cli_accepts_terminal_approved_cycles_one_to_five(tmp_path, cycle):
    from dataclasses import asdict
    from editorial_batch_runner import next_action
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    payload = tmp_path / "output.json"
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    payload.write_text(json.dumps(asdict(output)))
    args = ("commit", "--run-id", "run_001", "--topic-id", "topic_a", "--stage",
            CANONICAL_STAGES[0], "--cycle", str(cycle), "--input", str(payload))
    process = cli(tmp_path, *args)
    assert process.returncode == 0, process.stderr
    assert next_action(tmp_path, tmp_path / "runs", "run_001")["stage"] == CANONICAL_STAGES[1]
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    assert cli(tmp_path, *args).returncode == 0
    assert before == {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}


@pytest.mark.parametrize("failure", ["exception", "invalid_output"])
def test_retry_callback_failure_preserves_last_review_and_actionable_feedback(tmp_path, failure):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    last_review = None
    def callback(topic, stage, context):
        nonlocal last_review
        if context["cycle"] == 2:
            if failure == "invalid_output":
                return {}
            raise RuntimeError("reviewer unavailable on retry")
        output = approved_stage_artifact(tmp_path, topic, stage)
        last_review = required_fix_review(output.artifact_path)
        return replace(output, review=last_review)
    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["cycle_count"] == 2
    assert ("reviewer unavailable on retry" if failure == "exception" else "StageArtifact") in state["failure"]["error"]
    assert state["last_review"] == last_review
    assert state["feedback"] == last_review["feedback"]


def test_fifth_attempt_can_approve_without_a_sixth_callback(tmp_path):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    cycles = []
    def callback(topic, stage, context):
        output = approved_stage_artifact(tmp_path, topic, stage)
        if stage == CANONICAL_STAGES[0]:
            cycles.append(context["cycle"])
            if context["cycle"] < 5:
                return replace(output, review=required_fix_review(output.artifact_path))
        return output
    assert run_fixture(tmp_path, callback)["status"] == "completed"
    assert cycles == [1, 2, 3, 4, 5]
    path = tmp_path / "runs/run_001/topics/topic_a/results/research-topic-cycle-05.yaml"
    assert len(yaml.safe_load(path.read_text())["gauntlet_reviews"]) == 5


@pytest.mark.parametrize("cycle", [2, 5])
def test_pending_approved_intent_preserves_cycle_and_recovers_canonically(tmp_path, monkeypatch, cycle):
    import editorial_batch
    from editorial_batch_runner import commit_stage, next_action
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    original_write = editorial_batch._atomic_write
    def interrupt_state_write(path, value):
        if Path(path).name == "state.yaml":
            raise OSError("interrupted canonical commit")
        return original_write(path, value)
    with monkeypatch.context() as patch:
        patch.setattr(editorial_batch, "_atomic_write", interrupt_state_write)
        with pytest.raises(OSError, match="interrupted canonical commit"):
            commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], cycle, output)
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    assert action["cycle"] == cycle
    assert action["artifact_path"] == output.artifact_path
    before = {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="next_action"):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    assert before == {p: p.read_bytes() for p in (tmp_path / "runs").rglob("*") if p.is_file()}
    commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], cycle, output)
    assert next_action(tmp_path, tmp_path / "runs", "run_001")["stage"] == CANONICAL_STAGES[1]


def pending_intent_fixture(root, monkeypatch, selection="1"):
    import editorial_batch
    from editorial_batch_runner import commit_stage
    fixture_one_ready_topic(root)
    if selection == "all":
        path = root / "research/topics/topics_2026-11-09.yaml"
        document = yaml.safe_load(path.read_text())
        document["topics"].append({**document["topics"][0], "topic_id": "topic_b", "score": 80})
        path.write_text(yaml.safe_dump(document))
        (root / "content/backlog.md").write_text("topic_a topic_b")
    prepare(root, selection)
    output = approved_stage_artifact(root, "topic_a", CANONICAL_STAGES[0])
    original = editorial_batch._atomic_write
    def interrupted(path, value):
        if Path(path).name == "state.yaml":
            raise OSError("interrupted commit")
        return original(path, value)
    with monkeypatch.context() as patch:
        patch.setattr(editorial_batch, "_atomic_write", interrupted)
        with pytest.raises(OSError):
            commit_stage(root, root / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 2, output)
    return output


def test_run_batch_recovers_pending_intent_without_reexecuting_stage(tmp_path, monkeypatch):
    pending_intent_fixture(tmp_path, monkeypatch)
    seen = []
    def callback(topic, stage, context):
        seen.append(stage)
        assert stage != CANONICAL_STAGES[0], "approved research must not rerun"
        return approved_stage_artifact(tmp_path, topic, stage)
    assert run_fixture(tmp_path, callback)["status"] == "completed"
    assert seen == CANONICAL_STAGES[1:]


@pytest.mark.parametrize("damage", ["missing_artifact", "missing_result", "missing_review",
                                     "artifact", "result", "review", "fingerprint", "temporary"])
def test_run_batch_rejects_unsafe_pending_evidence_without_any_writes(tmp_path, monkeypatch, damage):
    output = pending_intent_fixture(tmp_path, monkeypatch)
    base = tmp_path / "runs/run_001/topics/topic_a"
    files = {"artifact": tmp_path / output.artifact_path,
             "result": base / "results/research-topic-cycle-02.yaml",
             "review": base / "reviews/research-topic-cycle-02.yaml"}
    if damage.startswith("missing_"):
        files[damage.removeprefix("missing_")].unlink()
    elif damage == "fingerprint":
        path = tmp_path / "runs/run_001/events.yaml"
        events = yaml.safe_load(path.read_text())
        events["events"][0]["artifact_fingerprint"] = "sha256:" + "0" * 64
        path.write_text(yaml.safe_dump(events))
    elif damage == "temporary":
        (base / "reviews/unresolved.tmp").write_text("interrupted write")
    else:
        files[damage].write_text("tampered evidence")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        run_fixture(tmp_path, lambda *a: pytest.fail("pending intent reached callback"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_runner_rejects_blocked_persist_result_without_continuing(tmp_path, monkeypatch):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    seen = []
    monkeypatch.setattr(runner, "persist_stage", lambda *a, **k: {"status": "blocked"})
    def callback(topic, stage, context):
        seen.append(stage)
        if len(seen) > 1:
            pytest.fail("partial persistence must stop the runner")
        return approved_stage_artifact(tmp_path, topic, stage)
    with pytest.raises(ValueError, match="commit|persist|checkpoint"):
        run_fixture(tmp_path, callback)
    assert seen == CANONICAL_STAGES[:1]


def test_incomplete_pending_intent_never_reaches_later_queued_topic(tmp_path, monkeypatch):
    from editorial_batch_runner import run_batch
    pending_intent_fixture(tmp_path, monkeypatch, "all")
    (tmp_path / "runs/run_001/topics/topic_a/reviews/research-topic-cycle-02.yaml").unlink()
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        run_batch(tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
                  tmp_path / "research/topics", "all", "run_001",
                  lambda *a: pytest.fail("neither pending nor later queued topic may execute"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_durable_gauntlet_resumes_feedback_and_remaining_lifetime_budget(tmp_path, monkeypatch):
    from dataclasses import replace
    import gauntlet_loop
    fixture_one_ready_topic(tmp_path)
    seen = []
    def callback(topic, stage, context):
        seen.append(context["cycle"])
        output = approved_stage_artifact(tmp_path, topic, stage)
        review = required_fix_review(output.artifact_path)
        if context["cycle"] > 1:
            assert context["feedback"] == review["feedback"]
            assert context["last_review"] == review
        return replace(output, review=review)
    original = gauntlet_loop._persist_event
    def interrupted(directory, run_id, artifact, cycle, event_type, payload):
        original(directory, run_id, artifact, cycle, event_type, payload)
        if cycle == 2 and event_type == "review":
            raise KeyboardInterrupt("review durably written")
    with monkeypatch.context() as patch:
        patch.setattr(gauntlet_loop, "_persist_event", interrupted)
        with pytest.raises(KeyboardInterrupt, match="durably written"):
            run_fixture(tmp_path, callback)
    assert seen == [1, 2]
    directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet/research-topic"
    assert (directory / "cycle-01.yaml").is_file()
    assert (directory / "cycle-02.yaml").is_file()
    from editorial_batch_runner import next_action, commit_stage
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    assert action["cycle"] == 3
    assert action["feedback"] == required_fix_review("fixture.md")["feedback"]
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="Gauntlet|terminal"):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 3,
                     approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0]))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    assert seen == [1, 2, 3, 4, 5]
    assert len(list(directory.glob("cycle-*.yaml"))) == 5
    state = yaml.safe_load((tmp_path / "runs/run_001/topics/topic_a/state.yaml").read_text())
    assert state["cycle_count"] == 5
    assert state["feedback"] == required_fix_review("fixture.md")["feedback"]
    assert [json.loads(r["message"])["cycle"] for r in state["failure"]["failure_reasons"]
            if r["code"] == "gauntlet_review"] == [1, 2, 3, 4, 5]


def test_approved_gauntlet_terminal_recovers_before_canonical_intent_without_callback(tmp_path, monkeypatch):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    with monkeypatch.context() as patch:
        def interrupted(*args, **kwargs):
            raise OSError("before canonical intent")
        patch.setattr(runner, "commit_stage", interrupted)
        with pytest.raises(OSError, match="before canonical intent"):
            run_fixture(tmp_path, lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    seen = []
    def callback(topic, stage, context):
        seen.append(stage)
        assert stage != CANONICAL_STAGES[0], "durably approved output must not rerun"
        return approved_stage_artifact(tmp_path, topic, stage)
    assert run_fixture(tmp_path, callback)["status"] == "completed"
    assert seen == CANONICAL_STAGES[1:]


def test_started_unreviewed_attempt_fails_closed_on_restart_without_reexecution(tmp_path):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    def callback(topic, stage, context):
        if context["cycle"] == 2:
            raise KeyboardInterrupt("ambiguous attempt")
        output = approved_stage_artifact(tmp_path, topic, stage)
        return replace(output, review=required_fix_review(output.artifact_path))
    with pytest.raises(KeyboardInterrupt):
        run_fixture(tmp_path, callback)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="unfinished|unreviewed|incomplete"):
        run_fixture(tmp_path, lambda *a: pytest.fail("ambiguous attempt repeated"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("damage", ["null_state", "malformed_event", "orphan_candidate",
                                     "review_event", "candidate", "missing_candidate",
                                     "checks_event", "event_gap", "state_review"])
def test_gauntlet_recovery_corruption_is_rejected_without_writes(tmp_path, monkeypatch, damage):
    import editorial_batch_runner as runner
    fixture_one_ready_topic(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(runner, "commit_stage", lambda *a, **k: (_ for _ in ()).throw(OSError("interruption")))
        with pytest.raises(OSError):
            run_fixture(tmp_path, lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    directory = tmp_path / "runs/run_001/topics/topic_a/gauntlet/research-topic"
    if damage == "null_state":
        (directory / "state.yaml").write_text("null")
    elif damage == "malformed_event":
        path = directory / "events.yaml"
        events = json.loads(path.read_text())
        events[0]["idempotency_key"][3] = []
        path.write_text(json.dumps(events))
    elif damage == "orphan_candidate":
        for path in directory.iterdir():
            if path.name != "candidate.json":
                path.unlink()
    elif damage == "review_event":
        path = directory / "events.yaml"
        events = json.loads(path.read_text())
        events[-1]["review"]["coverage"] = 0.8
        path.write_text(json.dumps(events))
    elif damage in {"checks_event", "event_gap"}:
        path = directory / "events.yaml"
        events = json.loads(path.read_text())
        if damage == "checks_event":
            events[1]["checks"] = ["unexpected failure"]
        else:
            events.pop(1)
        path.write_text(json.dumps(events))
    elif damage == "state_review":
        path = directory / "state.yaml"
        state = json.loads(path.read_text())
        state["last_review"]["criteria"]["clareza"] = 9
        path.write_text(json.dumps(state))
    elif damage == "missing_candidate":
        (directory / "candidate.json").unlink()
    else:
        path = directory / "candidate.json"
        candidate = json.loads(path.read_text())
        candidate["artifact_content"] = "tampered"
        path.write_text(json.dumps(candidate))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        run_fixture(tmp_path, lambda *a: pytest.fail("corruption reached callback"))
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_transport_does_not_allow_empty_editorial_artifacts(tmp_path):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    def callback(topic, stage, context):
        output = approved_stage_artifact(tmp_path, topic, stage)
        return replace(output, artifact_content="")
    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    assert not (tmp_path / "fixtures/topic_a/research-topic.md").exists()


@pytest.mark.parametrize("orphan", ["artifact", "result", "review"])
def test_commit_orphan_evidence_is_rejected_without_blocking_writes(tmp_path, orphan):
    from editorial_batch_runner import commit_stage
    fixture_one_ready_topic(tmp_path)
    prepare(tmp_path)
    output = approved_stage_artifact(tmp_path, "topic_a", CANONICAL_STAGES[0])
    path = {"artifact": tmp_path / output.artifact_path,
            "result": tmp_path / "runs/run_001/topics/topic_a/results/research-topic-cycle-01.yaml",
            "review": tmp_path / "runs/run_001/topics/topic_a/reviews/research-topic-cycle-01.yaml"}[orphan]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("unproven original data")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(ValueError):
        commit_stage(tmp_path, tmp_path / "runs", "run_001", "topic_a", CANONICAL_STAGES[0], 1, output)
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("artifact", ["wrong.md", "candidate.json", None])
def test_transport_never_repairs_invalid_review_artifact_references(tmp_path, artifact):
    from dataclasses import replace
    fixture_one_ready_topic(tmp_path)
    seen = []
    def callback(topic, stage, context):
        seen.append(stage)
        output = approved_stage_artifact(tmp_path, topic, stage)
        review = {**output.review, "artifact": artifact}
        if artifact is None:
            review.pop("artifact")
        return replace(output, review=review)
    assert run_fixture(tmp_path, callback)["status"] == "blocked"
    assert seen == CANONICAL_STAGES[:1]
    assert not (tmp_path / "fixtures/topic_a/research-topic.md").exists()


@pytest.mark.parametrize("filename", ["events.yaml", "candidate.json", "cycle-01.yaml", "state.yaml"])
def test_gauntlet_journal_io_failure_never_becomes_editorial_block(tmp_path, monkeypatch, filename):
    import editorial_batch_runner as runner
    import gauntlet_loop
    fixture_one_ready_topic(tmp_path)
    original = gauntlet_loop._atomic_json
    def broken(path, value):
        if Path(path).name == filename:
            raise OSError("journal IO failure")
        return original(path, value)
    monkeypatch.setattr(gauntlet_loop, "_atomic_json", broken)
    monkeypatch.setattr(runner, "continue_after_failure", lambda *a, **k: pytest.fail("IO must not block topic"))
    with pytest.raises(OSError, match="journal IO failure"):
        run_fixture(tmp_path, lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    assert not (tmp_path / "runs/run_001/topics/topic_a/state.yaml").exists()


def test_reviewed_approval_recovers_when_terminal_state_write_was_interrupted(tmp_path, monkeypatch):
    import gauntlet_loop
    from editorial_batch_runner import next_action
    fixture_one_ready_topic(tmp_path)
    original = gauntlet_loop._atomic_json
    def broken(path, value):
        if Path(path).name == "state.yaml":
            raise OSError("terminal state interruption")
        return original(path, value)
    with monkeypatch.context() as patch:
        patch.setattr(gauntlet_loop, "_atomic_json", broken)
        with pytest.raises(OSError):
            run_fixture(tmp_path, lambda t, s, c: approved_stage_artifact(tmp_path, t, s))
    action = next_action(tmp_path, tmp_path / "runs", "run_001")
    assert action["cycle"] == 1
    assert action["gauntlet_status"] == "pending_terminal"
    def callback(topic, stage, context):
        assert stage != CANONICAL_STAGES[0], "reviewed approval was repeated"
        return approved_stage_artifact(tmp_path, topic, stage)
    assert run_fixture(tmp_path, callback)["status"] == "completed"
