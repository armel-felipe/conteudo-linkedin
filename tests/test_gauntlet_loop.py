import json

from gauntlet_loop import NORMATIVE_CRITERIA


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
