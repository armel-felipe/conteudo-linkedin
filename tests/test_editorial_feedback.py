import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from scripts.record_editorial_feedback import append_record, validate_record


ROOT = Path(__file__).parents[1]


def valid_feedback():
    return {
        "recorded_on": "2026-10-29",
        "mode": "author_material",
        "categories": ["overcompression", "structure_drift"],
        "general_rule": "Develop the argument before applying the character limit.",
    }


def test_feedback_is_not_written_without_explicit_opt_in(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    with pytest.raises(PermissionError, match="explicit author opt-in"):
        append_record(valid_feedback(), destination, explicit_opt_in=False)
    assert not destination.exists()


@pytest.mark.parametrize("field", ["draft_text", "diff", "source_url", "person_name"])
def test_feedback_rejects_content_or_identifying_fields(field):
    record = {**valid_feedback(), field: "must never be persisted"}
    with pytest.raises(ValueError, match="content-free feedback schema"):
        validate_record(record)


def test_opted_in_record_contains_only_allowed_metadata(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    assert append_record(valid_feedback(), destination, explicit_opt_in=True) is True

    document = yaml.safe_load(destination.read_text(encoding="utf-8"))
    assert document["schema_version"] == 1
    assert len(document["records"]) == 1
    record = document["records"][0]
    assert set(record) == {
        "record_id", "recorded_on", "mode", "categories", "general_rule"
    }
    assert record["categories"] == ["overcompression", "structure_drift"]
    assert record["general_rule"] == valid_feedback()["general_rule"]
    assert "draft_text" not in destination.read_text(encoding="utf-8")


def test_duplicate_metadata_is_idempotent(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    assert append_record(valid_feedback(), destination, explicit_opt_in=True) is True
    original = destination.read_text(encoding="utf-8")
    assert append_record(valid_feedback(), destination, explicit_opt_in=True) is False
    assert destination.read_text(encoding="utf-8") == original
    assert len(yaml.safe_load(original)["records"]) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("recorded_on", "not-a-date"),
        ("mode", "unknown"),
        ("categories", []),
        ("categories", ["overcompression", "overcompression"]),
        ("general_rule", "x" * 181),
        ("general_rule", "line one\nline two"),
    ],
)
def test_feedback_rejects_invalid_metadata(field, value):
    with pytest.raises(ValueError):
        validate_record({**valid_feedback(), field: value})


@pytest.mark.parametrize(
    "general_rule",
    [
        "See https://example.com/source",
        "Use the source at www.example.org",
        "The author is quoted as \"keep this sentence\"",
        "Contact @editor for details",
        "Send it to editor@example.com",
    ],
)
def test_feedback_rejects_quoted_or_identifying_material(general_rule):
    with pytest.raises(ValueError, match="must not contain quotes, URLs, or contact identifiers"):
        validate_record({**valid_feedback(), "general_rule": general_rule})


def test_invalid_existing_audit_is_not_overwritten(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    original = "schema_version: 99\nrecords: []\n"
    destination.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="invalid schema"):
        append_record(valid_feedback(), destination, explicit_opt_in=True)
    assert destination.read_text(encoding="utf-8") == original


def test_existing_audit_with_unsafe_general_rule_is_not_propagated(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    original = yaml.safe_dump({
        "schema_version": 1,
        "records": [{
            "record_id": "ef_existing",
            "recorded_on": "2026-10-28",
            "mode": "author_material",
            "categories": ["weak_source"],
            "general_rule": "Source: https://example.com/private",
        }],
    })
    destination.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="must not contain quotes, URLs, or contact identifiers"):
        append_record(valid_feedback(), destination, explicit_opt_in=True)
    assert destination.read_text(encoding="utf-8") == original


def test_feedback_schema_forbids_unexpected_fields_and_content():
    schema = json.loads((ROOT / "docs/schemas/editorial-feedback.json").read_text(encoding="utf-8"))
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == {
        "recorded_on", "mode", "categories", "general_rule"
    }
    assert "https?://" in schema["properties"]["general_rule"]["pattern"]


def test_recorder_cli_requires_explicit_confirmation_before_writing(tmp_path):
    script = ROOT / "scripts/record_editorial_feedback.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(valid_feedback()),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        check=False,
    )
    assert result.returncode != 0
    assert "--confirm-opt-in is required" in result.stderr
    assert not (tmp_path / "research/audits/editorial-feedback.yaml").exists()


def test_recorder_cli_writes_only_the_confirmed_record(tmp_path):
    script = ROOT / "scripts/record_editorial_feedback.py"
    result = subprocess.run(
        [sys.executable, str(script), "--confirm-opt-in"],
        input=json.dumps(valid_feedback()),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "record added"
    destination = tmp_path / "research/audits/editorial-feedback.yaml"
    document = yaml.safe_load(destination.read_text(encoding="utf-8"))
    assert set(document["records"][0]) == {
        "record_id", "recorded_on", "mode", "categories", "general_rule"
    }


def test_editorial_skills_use_the_previewed_opt_in_recorder():
    skill_paths = [
        ROOT / ".agents/skills/develop-author-material/SKILL.md",
        ROOT / ".agents/skills/qa-draft/SKILL.md",
    ]
    for path in skill_paths:
        skill = path.read_text(encoding="utf-8").lower()
        assert "scripts/record_editorial_feedback.py" in skill
        assert "--confirm-opt-in" in skill
        assert "preview" in skill and "consent" in skill
        assert "proposta de aprendizado (não salva)" in skill
        assert "autoriza salvar exatamente este preview" in skill
        assert "a próxima resposta deve ser a proposta de aprendizado" in skill
        assert "a resposta só está completa quando inclui os quatro campos" in skill
        assert "não traduza os nomes dos campos" in skill
        assert "não acrescente prosa antes ou depois" in skill
        for category in (
            "missing_context", "weak_source", "overcompression", "structure_drift",
            "voice_generic", "causal_gap", "unsupported_inference", "repetition", "other",
        ):
            assert f"`{category}`" in skill
