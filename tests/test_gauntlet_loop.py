import json

from gauntlet_loop import NORMATIVE_CRITERIA


def _humanization_review(score=10, review_scope="humanization"):
    return {
        "decision": "approved",
        "coverage": 1.0,
        "criteria": {criterion: score for criterion in NORMATIVE_CRITERIA},
        "hard_failures": [],
        "feedback": [],
        "review_scope": review_scope,
        "artifact": "artifact.md",
    }


def test_humanization_scope_requires_all_criteria_to_be_exactly_ten():
    from gauntlet_loop import validate_review

    review = _humanization_review()
    review["criteria"]["tom humano"] = 9
    review["decision"] = "feedback"
    review["feedback"] = [{
        "criterion": "tom humano",
        "message": "Há uma fórmula genérica identificável; remova apenas essa fórmula sem alterar contexto ou voz.",
        "kind": "required_fix",
    }]

    result = validate_review(review)

    assert result["valid"] is True
    assert result["quality_feedback"] == ["tom humano"]
    assert result["gate_passed"] is False


def test_humanization_optional_suggestion_does_not_satisfy_score_ten_gate():
    from gauntlet_loop import validate_review

    review = _humanization_review()
    review["criteria"]["originalidade"] = 9
    review["decision"] = "feedback"
    review["feedback"] = [{
        "criterion": "originalidade",
        "message": "Prefiro outra metáfora.",
        "kind": "optional_suggestion",
    }]

    result = validate_review(review)

    assert result["valid"] is False


def test_editorial_scope_keeps_existing_nine_point_threshold():
    from gauntlet_loop import validate_review

    review = _humanization_review(review_scope="editorial")
    review["criteria"]["tom humano"] = 9

    result = validate_review(review)

    assert result["valid"] is True
    assert result["quality_feedback"] == []


def test_humanization_low_coverage_requires_a_declared_coverage_fix(tmp_path):
    import pytest
    from gauntlet_loop import evaluate_cycle, validate_review

    review = _humanization_review()
    review["coverage"] = 0.98
    review["coverage_gaps"] = ["densidade"]
    review["decision"] = "feedback"
    review["feedback"] = [{
        "criterion": "clareza",
        "message": "Ajuste uma frase genérica.",
        "kind": "required_fix",
    }]

    validation = validate_review(review)

    assert validation["valid"] is False
    assert any("coverage_gap" in error for error in validation["errors"])
    with pytest.raises(ValueError, match="invalid review or artifact"):
        evaluate_cycle(
            review,
            cycle=1,
            max_cycles=3,
            artifact_path="artifact.md",
            workspace_root=tmp_path,
        )


def test_one_cycle_persists_retry_without_terminal_state(tmp_path):
    from gauntlet_loop import record_cycle

    (tmp_path / "artifact.md").write_text("Example content")
    review = {
        "decision": "feedback", "coverage": 1.0,
        "criteria": {criterion: 10 for criterion in NORMATIVE_CRITERIA},
        "hard_failures": [],
        "feedback": [{"criterion": "clareza", "message": "Clarify", "kind": "required_fix"}],
        "review_scope": "editorial", "artifact": "artifact.md",
    }
    journal = tmp_path / "journal"
    result = record_cycle(review, cycle=1, artifact_path="artifact.md", persistence_dir=journal,
                          workspace_root=tmp_path, run_id="run_001")
    assert result["status"] == "retry"
    assert result["feedback"] == review["feedback"]
    assert json.loads((journal / "cycle-01.yaml").read_text())["review"] == review
    assert not (journal / "state.yaml").exists()


def test_blocked_terminal_with_optional_feedback_can_be_validated(tmp_path):
    from gauntlet_loop import record_cycle, _validate_terminal_state
    (tmp_path / "artifact.md").write_text("Example content")
    review = {
        "decision": "feedback", "coverage": 1.0,
        "criteria": {criterion: 10 for criterion in NORMATIVE_CRITERIA},
        "hard_failures": ["untraceable"],
        "feedback": [{"criterion": "clareza", "message": "Clarify", "kind": "required_fix"},
                     {"criterion": "densidade", "message": "Optional", "kind": "optional_suggestion"}],
        "review_scope": "editorial", "artifact": "artifact.md",
    }
    result = record_cycle(review, cycle=1, artifact_path="artifact.md",
                          persistence_dir=tmp_path / "journal", workspace_root=tmp_path)
    assert result["status"] == "blocked"
    _validate_terminal_state(result, "artifact.md", tmp_path)
