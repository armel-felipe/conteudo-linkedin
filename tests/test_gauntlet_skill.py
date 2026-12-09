from pathlib import Path
import math
import json
import inspect
from hashlib import sha256

import pytest

from gauntlet_loop import NORMATIVE_CRITERIA, run_gauntlet, validate_review


SKILL = Path(".agents/skills/gauntlet-loop/SKILL.md")


def test_gauntlet_defines_five_round_limit_and_hard_gate():
    text = SKILL.read_text()
    assert "5 rodadas" in text
    assert "99%" in text
    assert "9/10" in text
    assert "executor" in text and "revisor" in text


def test_gauntlet_documents_isolated_cycle_and_structured_review_contract():
    text = SKILL.read_text()
    assert "cycle-start" in text
    assert "executor" in text
    assert "deterministic checks" in text
    assert "fresh reviewer" in text
    assert "structured result" in text
    assert "valid JSON" in text
    assert "task" in text


def test_gauntlet_documents_fail_closed_inputs_feedback_and_terminal_block():
    text = SKILL.read_text()
    assert "fail-closed" in text
    assert "missing artifact" in text
    assert "failed validation" in text
    assert "complete feedback" in text
    assert "blocked" in text
    assert "failure reasons" in text
    assert "failed criteria" in text
    assert "last artifact" in text
    assert "cycle count" in text
    assert "caller" in text


def test_quality_gate_returns_feedback_and_retries_instead_of_blocking():
    text = SKILL.read_text().lower()
    assert "coverage <99%" in text
    assert "criteria <9/10" in text
    assert "feedback" in text
    assert "nao bloqueia" in text
    assert "cada criterio" in text


def test_strict_json_contract_defines_root_types_and_bounds():
    text = SKILL.read_text().lower()
    required_phrases = (
        "objeto raiz",
        "tipos corretos",
        "coverage finito",
        "entre 0 e 1",
        "criteria objeto",
        "numeros 0-10",
        "hard_failures",
        "feedback listas",
        "artifact string nao vazia",
        "decision enum",
    )
    for phrase in required_phrases:
        assert phrase in text


def test_retry_limit_and_terminal_categories_are_explicitly_distinguished():
    text = SKILL.read_text().lower()
    assert "ate 5" in text
    assert "sem sexta rodada" in text
    assert "falha estrutural" in text
    assert "hard failure" in text
    assert "json invalido" in text
    assert "executor/revisor indisponivel" in text
    assert "artifact ausente" in text
    assert "coverage <99%" in text
    assert "criteria <9/10" in text


def review(*, coverage=1.0, criteria=None, decision="approved", hard_failures=None, feedback=None, artifact="mapa.md"):
    if criteria is None:
        criteria = {name: 10 for name in NORMATIVE_CRITERIA}
    elif set(criteria) == {"clarity"}:
        clarity_score = criteria["clarity"]
        criteria = {name: 10 for name in NORMATIVE_CRITERIA}
        criteria["clareza"] = clarity_score
    if feedback:
        feedback = [
            (
                {**item, "criterion": "clareza" if item.get("criterion") == "clarity" else item.get("criterion")}
                if isinstance(item, dict)
                else item
            )
            for item in feedback
        ]
    return {
        "decision": decision,
        "coverage": coverage,
        "criteria": criteria,
        "hard_failures": [] if hard_failures is None else hard_failures,
        "feedback": [] if feedback is None else feedback,
        "artifact": artifact,
    }


def test_run_gauntlet_retries_quality_feedback_five_times_without_sixth_call():
    executor_calls = []
    reviewer_calls = []

    def executor(feedback):
        executor_calls.append(feedback)
        return "mapa.md"

    def reviewer(artifact, feedback):
        reviewer_calls.append((artifact, feedback))
        return review(
            coverage=0.98,
            criteria={"clarity": 8},
            decision="approved",
            feedback=[{"criterion": "clarity", "message": "Make the opening specific."}],
        )

    result = run_gauntlet(executor, reviewer, artifact_path="mapa.md")

    assert result["status"] == "blocked"
    assert result["cycle_count"] == 5
    assert len(executor_calls) == len(reviewer_calls) == 5
    assert len(reviewer_calls) != 6
    assert all(call[1] for call in reviewer_calls[1:])


def test_run_gauntlet_approves_after_quality_retry_and_passes_feedback():
    seen_feedback = []
    reviews = iter([
        review(
            coverage=0.98,
            criteria={"clarity": 8},
            decision="feedback",
            feedback=[{"criterion": "clarity", "message": "Use one concrete example."}],
        ),
        review(),
    ])

    def executor(feedback):
        seen_feedback.append(feedback)
        return "mapa.md"

    result = run_gauntlet(executor, lambda artifact, feedback: next(reviews), artifact_path="mapa.md")

    assert result["status"] == "approved"
    assert result["cycle_count"] == 2
    assert seen_feedback[1] == [{"criterion": "clareza", "message": "Use one concrete example."}]


def test_run_gauntlet_stops_on_hard_failure_without_retry():
    calls = []

    def executor(feedback):
        calls.append("executor")
        return "mapa.md"

    def reviewer(artifact, feedback):
        calls.append("reviewer")
        return review(hard_failures=["evidence missing"])

    result = run_gauntlet(executor, reviewer, artifact_path="mapa.md")

    assert result["status"] == "blocked"
    assert result["cycle_count"] == 1
    assert calls == ["executor", "reviewer"]


@pytest.mark.parametrize(
    "bad_review",
    [
        [],
        "not json",
        {"decision": "approved"},
        review(coverage=True),
        review(coverage=math.nan),
        review(coverage=math.inf),
        review(coverage=-0.01),
        review(coverage=1.01),
        review(criteria={}),
        review(criteria={"clarity": True}),
        review(criteria={"clarity": 11}),
        review(feedback=["unassociated feedback"]),
        {**review(), "extra": True},
    ],
)
def test_validate_review_rejects_invalid_json_root_types_values_and_extra_fields(bad_review):
    validation = validate_review(bad_review)
    assert validation["valid"] is False
    assert validation["terminal"] is True
    assert validation["errors"]


def test_validate_review_accepts_strict_review_and_quality_failure_is_not_terminal():
    quality = validate_review(
        review(
            coverage=0.98,
            criteria={"clarity": 8},
            feedback=[{"criterion": "clarity", "message": "Add a concrete example."}],
        )
    )
    assert quality["valid"] is True
    assert quality["terminal"] is False
    assert quality["errors"] == []
    assert quality["quality_feedback"] == ["clareza"]
    assert quality["review_scope"] == "strict"
    assert quality["gate_passed"] is False


def test_schema_is_strict_and_feedback_is_criterion_associated():
    schema = json.loads(Path("docs/schemas/gauntlet-review.json").read_text())
    assert schema["additionalProperties"] is False
    assert schema["properties"]["coverage"]["minimum"] == 0
    assert schema["properties"]["coverage"]["maximum"] == 1
    assert schema["properties"]["coverage_gaps"]["uniqueItems"] is True
    assert set(schema["properties"]["coverage_gaps"]["items"]["enum"]) == set(
        schema["properties"]["criteria"]["propertyNames"]["enum"]
    )
    coverage_condition = schema["allOf"][0]
    assert coverage_condition["then"]["required"] == ["coverage_gaps"]
    assert schema["properties"]["criteria"]["minProperties"] == 14
    assert schema["properties"]["criteria"]["additionalProperties"]["type"] == "number"
    assert schema["properties"]["feedback"]["items"]["required"] == ["criterion", "message"]
    assert schema["properties"]["review_scope"]["enum"] == [
        "strict", "factual", "editorial", "humanization",
    ]
    assert schema["properties"]["feedback"]["items"]["properties"]["kind"]["enum"] == [
        "required_fix", "optional_suggestion"
    ]


def test_run_gauntlet_rejects_absolute_or_unexpected_artifacts_before_reviewer():
    reviewer_calls = []

    def reviewer(artifact, feedback):
        reviewer_calls.append(artifact)
        return review()

    absolute = run_gauntlet(lambda feedback: "/tmp/mapa.md", reviewer, artifact_path="mapa.md")
    different = run_gauntlet(lambda feedback: "other.md", reviewer, artifact_path="mapa.md")

    assert absolute["status"] == different["status"] == "blocked"
    assert reviewer_calls == []
    assert all("artifact" in reason for result in (absolute, different) for reason in result["failure_reasons"])


def test_blocked_after_five_cycles_contains_complete_terminal_payload():
    def executor(feedback):
        return "mapa.md"

    def reviewer(artifact, feedback):
        return review(
            coverage=0.98,
            criteria={"clarity": 8},
            feedback=[{"criterion": "clarity", "message": "Use a concrete example."}],
        )

    result = run_gauntlet(executor, reviewer, artifact_path="mapa.md")

    assert result["status"] == "blocked"
    assert result["cycles"] == 5
    assert result["cycle_count"] == 5
    assert result["failed_criteria"] == ["clareza"]
    assert result["last_artifact"] == "mapa.md"
    assert result["last_review"]["artifact"] == "mapa.md"
    assert result["feedback"] == result["last_review"]["feedback"]


def test_run_gauntlet_persists_cycles_events_state_atomically_and_idempotently(tmp_path):
    calls = {"executor": 0, "reviewer": 0}
    reviews = iter([
        review(
            coverage=0.98,
            criteria={"clarity": 8},
            decision="feedback",
            feedback=[{"criterion": "clarity", "message": "Add evidence."}],
        ),
        review(),
    ])

    def executor(feedback):
        calls["executor"] += 1
        return "mapa.md"

    def reviewer(artifact, feedback):
        calls["reviewer"] += 1
        return next(reviews)

    first = run_gauntlet(
        executor,
        reviewer,
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        run_id="run-1",
    )
    second = run_gauntlet(
        executor,
        reviewer,
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        run_id="run-1",
    )

    assert first == second
    assert calls == {"executor": 2, "reviewer": 2}
    assert (tmp_path / "cycle-01.yaml").exists()
    assert (tmp_path / "cycle-02.yaml").exists()
    assert (tmp_path / "events.yaml").exists()
    assert (tmp_path / "state.yaml").exists()
    events = json.loads((tmp_path / "events.yaml").read_text())
    assert [event["type"] for event in events] == [
        "cycle-start", "deterministic-checks", "review",
        "cycle-start", "deterministic-checks", "review",
    ]
    assert len({tuple(event["idempotency_key"]) for event in events}) == len(events)


def test_callbacks_receive_separate_contexts_and_checks_precede_reviewer():
    observations = []
    reviews = iter([
        review(
            coverage=0.98,
            criteria={"clarity": 8},
            feedback=[{"criterion": "clarity", "message": "Be specific."}],
        ),
        review(),
    ])

    def executor(feedback):
        observations.append(("executor", id(feedback), list(feedback)))
        feedback.append({"criterion": "mutated", "message": "must not leak"})
        return "mapa.md"

    def reviewer(artifact, feedback):
        observations.append(("reviewer", id(feedback), list(feedback)))
        return next(reviews)

    run_gauntlet(executor, reviewer, artifact_path="mapa.md")

    assert observations[0][0] == "executor"
    assert observations[1] == ("reviewer", observations[1][1], [])
    assert observations[0][1] != observations[1][1]
    assert observations[2][0] == "executor"
    assert observations[3][0] == "reviewer"
    assert observations[3][2] == [{"criterion": "clareza", "message": "Be specific."}]


def test_deterministic_checks_require_existing_regular_nonempty_artifact(tmp_path):
    reviewer_calls = []
    empty = tmp_path / "empty.md"
    empty.write_text("")

    def reviewer(artifact, feedback):
        reviewer_calls.append(artifact)
        return review(artifact="draft.md")

    missing = run_gauntlet(
        lambda feedback: "missing.md", reviewer, artifact_path="missing.md", workspace_root=tmp_path
    )
    empty_result = run_gauntlet(
        lambda feedback: "empty.md", reviewer, artifact_path="empty.md", workspace_root=tmp_path
    )

    assert missing["status"] == empty_result["status"] == "blocked"
    assert missing["failure_reasons"] == ["artifact missing"]
    assert empty_result["failure_reasons"] == ["artifact empty"]
    assert reviewer_calls == []


def test_artifact_must_be_inside_root_and_rejects_windows_paths(tmp_path):
    (tmp_path / "draft.md").write_text("draft")
    reviewer = lambda artifact, feedback: review(artifact="draft.md")

    outside = run_gauntlet(
        lambda feedback: "../draft.md", reviewer, artifact_path="../draft.md", workspace_root=tmp_path
    )
    windows = run_gauntlet(
        lambda feedback: r"draft\file.md", reviewer, artifact_path=r"draft\file.md", workspace_root=tmp_path
    )
    drive = run_gauntlet(
        lambda feedback: "C:/draft.md", reviewer, artifact_path="C:/draft.md", workspace_root=tmp_path
    )

    assert outside["status"] == windows["status"] == drive["status"] == "blocked"
    assert "root" in outside["failure_reasons"][0]
    assert "path" in windows["failure_reasons"][0]


def test_executor_and_reviewer_must_be_distinct_callbacks():
    def callback(*args):
        return "mapa.md"

    result = run_gauntlet(callback, callback, artifact_path="mapa.md")

    assert result["status"] == "blocked"
    assert "distinct" in result["failure_reasons"][0]


def test_partial_cycle_with_divergent_payload_fails_without_overwriting(tmp_path):
    original = {"idempotency_key": ["run-1", "mapa.md", 1], "review": {"old": True}}
    cycle = tmp_path / "cycle-01.yaml"
    cycle.write_text(json.dumps(original))

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        run_id="run-1",
    )

    assert result["status"] == "blocked"
    assert "divergent" in result["failure_reasons"][0]
    assert json.loads(cycle.read_text()) == original


def test_divergent_existing_terminal_state_fails_closed_without_reusing_it(tmp_path):
    state = {"status": "blocked", "cycles": 5, "last_artifact": "other.md"}
    state_path = tmp_path / "state.yaml"
    state_path.write_text(json.dumps(state))
    calls = []

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        run_id="run-1",
    )

    assert result["status"] == "blocked"
    assert "state" in result["failure_reasons"][0]
    assert calls == []
    assert json.loads(state_path.read_text()) == state


def test_invalid_persistence_dir_returns_blocked_instead_of_raising(tmp_path):
    persistence_file = tmp_path / "persistence"
    persistence_file.write_text("not a directory")

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=persistence_file,
    )

    assert result["status"] == "blocked"
    assert "persistence" in result["failure_reasons"][0]


def test_malformed_terminal_state_is_rejected_fail_closed_without_raising(tmp_path):
    state_path = tmp_path / "state.yaml"
    state = {"status": "blocked", "cycles": "five"}
    state_path.write_text(json.dumps(state))

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
    )

    assert result["status"] == "blocked"
    assert "state" in result["failure_reasons"][0]
    assert json.loads(state_path.read_text()) == state


@pytest.mark.parametrize(
    "field,value",
    [
        ("cycles", "1"),
        ("cycles", -1),
        ("cycles", True),
        ("cycle_count", "1"),
        ("cycle_count", -1),
        ("cycle_count", False),
        ("feedback", ["invalid"]),
        ("failed_criteria", [1]),
    ],
)
def test_terminal_state_rejects_invalid_types_values_and_feedback_without_overwriting(tmp_path, field, value):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    state = {
        "status": "approved",
        "cycles": 1,
        "cycle_count": 1,
        "last_artifact": "mapa.md",
        "last_review": review(),
        "feedback": [],
        "failed_criteria": [],
        "artifact_fingerprint": "sha256:" + sha256(artifact.read_bytes()).hexdigest(),
    }
    state[field] = value
    state_path = tmp_path / "state.yaml"
    state_path.write_text(json.dumps(state))
    original = state_path.read_text()

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert result["status"] == "blocked"
    assert state_path.read_text() == original


def test_blocked_result_is_persisted_and_resumed_without_rerunning_callbacks(tmp_path):
    calls = []

    def executor(feedback):
        calls.append("executor")
        return "missing.md"

    def reviewer(artifact, feedback):
        calls.append("reviewer")
        return review(artifact=artifact)

    first = run_gauntlet(
        executor,
        reviewer,
        artifact_path="missing.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )
    state_before = (tmp_path / "state.yaml").read_text()
    second = run_gauntlet(
        executor,
        reviewer,
        artifact_path="missing.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert first["status"] == second["status"] == "blocked"
    assert first["last_review"]["artifact"] == "missing.md"
    assert first["artifact_fingerprint"] is None
    assert second == first
    assert calls == ["executor"]
    assert (tmp_path / "state.yaml").read_text() == state_before


def test_terminal_state_accepts_failed_criteria_in_different_order(tmp_path):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    last_review = review(coverage=0.98, decision="feedback")
    last_review["criteria"]["clareza"] = 8
    last_review["criteria"]["originalidade"] = 8
    last_review["feedback"] = [
        {"criterion": "clareza", "message": "Be specific."},
        {"criterion": "originalidade", "message": "Add a distinct angle."},
    ]
    state = {
        "status": "blocked",
        "cycles": 1,
        "cycle_count": 1,
        "last_artifact": "mapa.md",
        "last_review": last_review,
        "feedback": last_review["feedback"],
        "failed_criteria": ["originalidade", "clareza"],
        "failure_reasons": ["quality gates not met"],
        "artifact_fingerprint": "sha256:" + sha256(artifact.read_bytes()).hexdigest(),
    }
    state_path = tmp_path / "state.yaml"
    state_path.write_text(json.dumps(state))

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert result == state
    assert state_path.read_text() == json.dumps(state)


def test_invalid_persistence_bytes_fail_closed_without_overwriting(tmp_path):
    state_path = tmp_path / "state.yaml"
    state_path.write_bytes(b"\xff\xfe\xfd")
    original = state_path.read_bytes()

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
    )

    assert result["status"] == "blocked"
    assert "persistence" in result["failure_reasons"][0].lower()
    assert state_path.read_bytes() == original


@pytest.mark.parametrize("read_error", [OSError, PermissionError, UnicodeDecodeError])
def test_terminal_resume_artifact_read_errors_block_without_overwriting(tmp_path, monkeypatch, read_error):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )
    state_path = tmp_path / "state.yaml"
    original = state_path.read_text()
    original_read_bytes = Path.read_bytes

    def failing_read_bytes(path):
        if path == artifact:
            if read_error is UnicodeDecodeError:
                raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid")
            raise read_error("artifact read failed")
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", failing_read_bytes)
    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert result["status"] == "blocked"
    assert "artifact" in result["failure_reasons"][0]
    assert state_path.read_text() == original


@pytest.mark.parametrize("artifact_operation", ["exists", "is_file", "stat"])
def test_terminal_resume_artifact_metadata_errors_block_without_overwriting(tmp_path, monkeypatch, artifact_operation):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )
    state_path = tmp_path / "state.yaml"
    original = state_path.read_text()
    original_operation = getattr(Path, artifact_operation)

    def failing_operation(path, *args, **kwargs):
        if path == artifact:
            raise OSError("artifact metadata failed")
        return original_operation(path, *args, **kwargs)

    monkeypatch.setattr(Path, artifact_operation, failing_operation)
    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert result["status"] == "blocked"
    assert "artifact" in result["failure_reasons"][0]
    assert state_path.read_text() == original


def test_terminal_state_without_failure_reasons_is_rejected_without_overwriting(tmp_path):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )
    state_path = tmp_path / "state.yaml"
    state = json.loads(state_path.read_text())
    state.pop("failure_reasons", None)
    state_path.write_text(json.dumps(state))
    original = state_path.read_text()

    result = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
        workspace_root=tmp_path,
    )

    assert result["status"] == "blocked"
    assert state_path.read_text() == original


def test_accepts_099_coverage_but_hard_failures_and_critical_questions_block(tmp_path):
    (tmp_path / "mapa.md").write_text("artifact")

    approved = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(coverage=0.99),
        artifact_path="mapa.md",
        workspace_root=tmp_path,
    )
    blocked = run_gauntlet(
        lambda feedback: "mapa.md",
        lambda artifact, feedback: review(
            coverage=1.0,
            hard_failures=["critical question remains unanswered"],
        ),
        artifact_path="mapa.md",
        workspace_root=tmp_path,
    )

    assert approved["status"] == "approved"
    assert blocked["status"] == "blocked"
    assert blocked["failure_reasons"] == ["critical question remains unanswered"]


def test_run_gauntlet_signature_exposes_artifact_persistence_and_run_identity():
    parameters = inspect.signature(run_gauntlet).parameters

    assert parameters["artifact_path"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parameters["persistence_dir"].default is None
    assert parameters["run_id"].default == "run"
    assert parameters["workspace_root"].default is None


@pytest.mark.parametrize("artifact_operation", ["exists", "is_file", "stat"])
def test_fresh_artifact_validation_metadata_errors_block_and_skip_reviewer(
    tmp_path, monkeypatch, artifact_operation
):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    calls = []
    original_operation = getattr(Path, artifact_operation)

    def failing_operation(path, *args, **kwargs):
        if path == artifact:
            raise PermissionError(f"artifact {artifact_operation} denied")
        return original_operation(path, *args, **kwargs)

    monkeypatch.setattr(Path, artifact_operation, failing_operation)

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path / "run",
        workspace_root=tmp_path,
    )

    state_path = tmp_path / "run" / "state.yaml"
    assert result["status"] == "blocked"
    assert result["failure_reasons"] == [f"artifact validation failed: artifact {artifact_operation} denied"]
    assert calls == ["executor"]
    assert json.loads(state_path.read_text())["status"] == "blocked"


def test_final_artifact_fingerprint_error_blocks_without_corrupting_state_or_reexecuting_reviewer(
    tmp_path, monkeypatch
):
    artifact = tmp_path / "mapa.md"
    artifact.write_text("artifact")
    run_dir = tmp_path / "run"
    calls = []
    original_read_bytes = Path.read_bytes

    def failing_read_bytes(path, *args, **kwargs):
        if path == artifact:
            raise OSError("artifact fingerprint denied")
        return original_read_bytes(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_bytes", failing_read_bytes)

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=run_dir,
        workspace_root=tmp_path,
    )

    state_path = run_dir / "state.yaml"
    assert result["status"] == "blocked"
    assert result["failure_reasons"] == ["artifact fingerprint failed: artifact fingerprint denied"]
    assert calls == ["executor", "reviewer"]
    assert json.loads(state_path.read_text())["failure_reasons"] == result["failure_reasons"]


def test_persistence_directory_exists_error_blocks_without_callbacks_or_state_overwrite(tmp_path, monkeypatch):
    persistence_dir = tmp_path / "run"
    persistence_dir.mkdir()
    state_path = persistence_dir / "state.yaml"
    original_state = '{"sentinel": true}\n'
    state_path.write_text(original_state)
    original_exists = Path.exists
    calls = []

    def failing_exists(path, *args, **kwargs):
        if path == persistence_dir:
            raise OSError("persistence metadata denied")
        return original_exists(path, *args, **kwargs)

    monkeypatch.setattr(Path, "exists", failing_exists)

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=persistence_dir,
    )

    assert result["status"] == "blocked"
    assert result["failure_reasons"] == ["persistence directory validation failed: persistence metadata denied"]
    assert calls == []
    assert state_path.read_text() == original_state


def test_state_path_exists_error_blocks_without_callbacks_or_state_overwrite(tmp_path, monkeypatch):
    state_path = tmp_path / "state.yaml"
    original_state = '{"status": "running"}\n'
    state_path.write_text(original_state)
    original_exists = Path.exists
    calls = []

    def failing_exists(path, *args, **kwargs):
        if path == state_path:
            raise PermissionError("state metadata denied")
        return original_exists(path, *args, **kwargs)

    monkeypatch.setattr(Path, "exists", failing_exists)

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
    )

    assert result["status"] == "blocked"
    assert result["failure_reasons"] == ["persistence state validation failed: state metadata denied"]
    assert calls == []
    assert state_path.read_text() == original_state


@pytest.mark.parametrize("corrupt_file", ["state.yaml", "events.yaml", "cycle-01.yaml"])
def test_corrupt_resume_json_blocks_without_callbacks_or_overwriting(tmp_path, corrupt_file):
    corrupt_path = tmp_path / corrupt_file
    original = b"{not valid json\n"
    corrupt_path.write_bytes(original)
    calls = []

    result = run_gauntlet(
        lambda feedback: calls.append("executor") or "mapa.md",
        lambda artifact, feedback: calls.append("reviewer") or review(),
        artifact_path="mapa.md",
        persistence_dir=tmp_path,
    )

    assert result["status"] == "blocked"
    assert result["failure_reasons"] == [f"persistence error: {corrupt_file} is corrupt"]
    assert calls == []
    assert corrupt_path.read_bytes() == original
