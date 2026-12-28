"""Small, deterministic execution contract for the editorial Gauntlet."""

import json
import math
from numbers import Real
import os
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile


REQUIRED_FIELDS = {"decision", "coverage", "criteria", "hard_failures", "feedback", "artifact"}
DECISIONS = {"approved", "feedback"}
NORMATIVE_CRITERIA = (
    "clareza",
    "força da abertura",
    "originalidade",
    "credibilidade",
    "uso de evidências",
    "risco de alucinação",
    "tom humano",
    "densidade",
    "relevância",
    "consistência com a voz do autor",
    "estrutura obrigatória",
    "pergunta final",
    "tamanho editorial",
    "rastreabilidade das fontes",
)
NORMATIVE_CRITERIA_SET = set(NORMATIVE_CRITERIA)
REVIEW_SCOPES = {"strict", "factual", "editorial", "humanization"}
FACTUAL_CRITERIA = {
    "credibilidade", "uso de evidências", "risco de alucinação", "rastreabilidade das fontes",
}


def _number(value):
    if not isinstance(value, Real) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_review(review):
    """Validate legacy strict and current scoped review contracts."""
    errors = []
    quality_feedback = []
    if not isinstance(review, dict):
        return {"valid": False, "terminal": True, "errors": ["root must be an object"],
                "quality_feedback": [], "review_scope": "strict", "gate_passed": False}

    review_scope = review.get("review_scope", "strict")
    if not isinstance(review_scope, str) or review_scope not in REVIEW_SCOPES:
        errors.append("review_scope must be strict, factual, editorial, or humanization")
    scoped_review = isinstance(review_scope, str) and review_scope in {
        "factual", "editorial", "humanization",
    }

    unknown_fields = set(review) - REQUIRED_FIELDS - {"evidence", "review_scope", "coverage_gaps"}
    if unknown_fields or not REQUIRED_FIELDS.issubset(review):
        errors.append("fields must match the review contract exactly")

    if not isinstance(review.get("decision"), str) or review.get("decision") not in DECISIONS:
        errors.append("decision must be approved or feedback")

    coverage = review.get("coverage")
    if not _number(coverage) or not 0 <= coverage <= 1:
        errors.append("coverage must be finite and between 0 and 1")

    criteria = review.get("criteria")
    if not isinstance(criteria, dict) or set(criteria) != NORMATIVE_CRITERIA_SET:
        errors.append("criteria must match the normative allowlist exactly")
    elif any(not _number(value) or not 0 <= value <= 10 for value in criteria.values()):
        errors.append("criteria values must be finite numbers from 0 to 10")

    hard_failures = review.get("hard_failures")
    if not isinstance(hard_failures, list) or any(not isinstance(item, str) for item in hard_failures):
        errors.append("hard_failures must be a list of strings")

    feedback = review.get("feedback")
    blocking_feedback = []
    if not isinstance(feedback, list):
        errors.append("feedback must be a list")
    else:
        for item in feedback:
            if not isinstance(item, dict) or not {"criterion", "message"}.issubset(item):
                errors.append("feedback entries must contain criterion and message")
                continue
            if set(item) - {"criterion", "message", "kind"}:
                errors.append("feedback entries contain an unknown field")
                continue
            kind = item.get("kind", "required_fix" if review_scope == "strict" else None)
            if not isinstance(item["criterion"], str) or not item["criterion"]:
                errors.append("feedback criterion must be a non-empty string")
            if not isinstance(item["message"], str) or not item["message"].strip():
                errors.append("feedback message must be a non-empty string")
            if (
                isinstance(item["criterion"], str)
                and isinstance(criteria, dict)
                and item["criterion"] not in criteria
            ):
                errors.append("feedback criterion must match a criterion")
            if not isinstance(kind, str) or kind not in {"required_fix", "optional_suggestion"}:
                errors.append("scoped feedback requires kind required_fix or optional_suggestion")
            elif review_scope == "strict" and kind != "required_fix":
                errors.append("strict reviews cannot contain optional_suggestion feedback")
            elif (
                review_scope == "factual"
                and isinstance(item["criterion"], str)
                and item["criterion"] in FACTUAL_CRITERIA
                and kind != "required_fix"
            ):
                errors.append("factual evidence feedback must be required_fix")
            elif review_scope == "humanization" and kind != "required_fix":
                errors.append("humanization feedback must be required_fix")
            elif kind == "required_fix":
                blocking_feedback.append(item["criterion"])

    coverage_gaps = review.get("coverage_gaps")
    if coverage_gaps is not None and (
        not isinstance(coverage_gaps, list)
        or any(not isinstance(item, str) or item not in NORMATIVE_CRITERIA_SET for item in coverage_gaps)
        or len(coverage_gaps) != len(set(coverage_gaps))
    ):
        errors.append("coverage_gaps must be a unique list of normative criteria")
    if (
        scoped_review
        and _number(coverage)
        and coverage < 0.99
        and not coverage_gaps
    ):
        errors.append("scoped reviews below 0.99 coverage must declare coverage_gaps")

    artifact = review.get("artifact")
    if not isinstance(artifact, str) or not artifact.strip():
        errors.append("artifact must be a non-empty string")

    if not errors and isinstance(criteria, dict):
        if review_scope == "strict":
            quality_feedback = [name for name, score in criteria.items() if score < 9]
        elif review_scope == "factual":
            quality_feedback = [name for name in FACTUAL_CRITERIA if criteria[name] < 9]
        elif review_scope == "humanization":
            quality_feedback = [name for name, score in criteria.items() if score < 10]
        else:
            quality_feedback = list(dict.fromkeys(blocking_feedback))
        quality_feedback.extend(name for name in blocking_feedback if name not in quality_feedback)

    if not errors and review_scope == "editorial" and isinstance(criteria, dict):
        feedback_criteria = {
            item["criterion"] for item in feedback
            if isinstance(item, dict) and isinstance(item.get("criterion"), str)
        }
        if any(score < 9 and name not in feedback_criteria for name, score in criteria.items()):
            errors.append("editorial scores below 9 require feedback for each criterion")

    if not errors and review_scope == "humanization" and isinstance(criteria, dict):
        feedback_criteria = {
            item["criterion"] for item in feedback
            if isinstance(item, dict) and isinstance(item.get("criterion"), str)
        }
        if any(score < 10 and name not in feedback_criteria for name, score in criteria.items()):
            errors.append("humanization scores below 10 require feedback for each criterion")

    if scoped_review and review.get("decision") == "feedback" and not blocking_feedback:
        errors.append(f"{review_scope} feedback decision requires a required_fix")

    if not errors and review_scope == "factual" and isinstance(criteria, dict):
        score_failures = [name for name in FACTUAL_CRITERIA if criteria[name] < 9]
        missing_score_fixes = sorted(set(score_failures) - set(blocking_feedback))
        if missing_score_fixes:
            errors.append(
                "failed gate scores require required_fix feedback for each criterion: "
                + ", ".join(missing_score_fixes)
            )

    if (
        not errors
        and scoped_review
        and _number(coverage)
        and coverage < 0.99
        and not (set(blocking_feedback) & set(coverage_gaps or []))
    ):
        errors.append(
            "coverage below 0.99 requires required_fix feedback for a declared coverage_gap"
        )

    gate_passed = (
        not errors and _number(coverage) and coverage >= 0.99
        and not quality_feedback and not review.get("hard_failures")
        and not blocking_feedback and review.get("decision") == "approved"
        and (review_scope != "strict" or not feedback)
    )

    return {
        "valid": not errors,
        "terminal": bool(errors),
        "errors": errors,
        "quality_feedback": quality_feedback,
        "review_scope": review_scope,
        "gate_passed": gate_passed,
    }


def validate_editorial_evidence(review, artifact_content, artifact_path):
    """Require traceable, content-specific reasoning for real editorial artifacts."""
    errors = []
    if not isinstance(artifact_content, str) or not artifact_content.strip():
        errors.append("artifact content must be non-empty")
    evidence = review.get("evidence") if isinstance(review, dict) else None
    required = ("context", "causal_chain", "decision", "consequence", "limits", "anchors")
    if not isinstance(evidence, dict):
        return {"valid": False, "errors": ["editorial evidence is required"]}
    missing = [key for key in required if key not in evidence]
    if missing:
        errors.append("editorial evidence is missing: " + ", ".join(missing))
    for key in required[:-1]:
        if not isinstance(evidence.get(key), str) or not evidence[key].strip():
            errors.append(f"editorial evidence {key} must be a non-empty string")
    anchors = evidence.get("anchors")
    if not isinstance(anchors, list) or not anchors or any(
        not isinstance(anchor, str) or not anchor.strip() or anchor not in artifact_content
        for anchor in anchors
    ):
        errors.append("editorial evidence anchors must quote the artifact")
    return {"valid": not errors, "errors": errors, "artifact": artifact_path}


def _blocked(
    cycle, reasons, artifact="", last_review=None, feedback=None, failed_criteria=None,
    *, workspace_root=None,
):
    cycle = cycle if isinstance(cycle, int) and not isinstance(cycle, bool) and 1 <= cycle <= 5 else 1
    artifact = artifact if _relative_artifact(artifact) else ""
    root = Path.cwd().resolve() if workspace_root is None else Path(workspace_root).resolve()
    if not isinstance(last_review, dict) or not validate_review(last_review)["valid"] or last_review.get("artifact") != artifact:
        last_review = {
            "decision": "feedback",
            "coverage": 1.0,
            "criteria": {name: 10 for name in NORMATIVE_CRITERIA},
            "hard_failures": [str(reason) for reason in reasons],
            "feedback": [],
            "artifact": artifact,
        }
        feedback = []
        failed_criteria = []
    else:
        feedback = [item for item in last_review["feedback"]
                    if item.get("kind", "required_fix") == "required_fix"]
        failed_criteria = validate_review(last_review)["quality_feedback"]
    if not isinstance(feedback, list):
        feedback = []
    if not isinstance(failed_criteria, list) or any(not isinstance(item, str) for item in failed_criteria):
        failed_criteria = []
    fingerprint = None
    if artifact:
        artifact_file = root / artifact
        try:
            if artifact_file.is_file():
                fingerprint = "sha256:" + sha256(artifact_file.read_bytes()).hexdigest()
        except (UnicodeDecodeError, OSError):
            fingerprint = None
    return {
        "status": "blocked",
        "cycle_count": cycle,
        "cycles": cycle,
        "failure_reasons": [str(reason) for reason in reasons],
        "failed_criteria": sorted(set(failed_criteria)),
        "last_artifact": artifact,
        "last_review": last_review,
        "feedback": feedback,
        "artifact_fingerprint": fingerprint,
    }


def _relative_artifact(value):
    if not isinstance(value, str) or not value.strip():
        return False
    if "\\" in value or (len(value) > 1 and value[1] == ":"):
        return False
    path = Path(value)
    return not path.is_absolute() and value not in {".", ".."} and ".." not in path.parts


def _artifact_path_error(value):
    if isinstance(value, str) and (
        value.startswith(("/", "~")) or (len(value) > 1 and value[1] == ":") or ".." in Path(value).parts
    ):
        return "artifact path is outside root"
    if isinstance(value, str) and "\\" in value:
        return "artifact path must use POSIX separators"
    return "artifact path must be relative"


def _atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
        temp_path = Path(stream.name)
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
    os.replace(temp_path, path)


def _load_json(path, default):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is corrupt") from exc


def _load_events(path):
    events = _load_json(path, [])
    if not isinstance(events, list) or any(not isinstance(event, dict) for event in events):
        raise ValueError("events are invalid")
    return events


def _persist_event(directory, run_id, artifact, cycle, event_type, payload):
    path = directory / "events.yaml"
    events = _load_events(path)
    key = [run_id, artifact, cycle, event_type]
    if not any(event.get("idempotency_key") == key for event in events):
        events.append({"type": event_type, "idempotency_key": key, **payload})
        _atomic_json(path, events)


def _persist_terminal(directory, result):
    _atomic_json(directory / "state.yaml", result)


def _validate_terminal_state(state, artifact_path, root):
    required = {
        "status", "cycles", "cycle_count", "last_artifact", "last_review",
        "feedback", "failed_criteria", "failure_reasons", "artifact_fingerprint",
    }
    if not isinstance(state, dict) or not required <= set(state):
        raise ValueError("state payload is invalid")
    if state["status"] not in {"approved", "blocked"}:
        raise ValueError("state status is invalid")
    failure_reasons = state["failure_reasons"]
    if (
        not isinstance(failure_reasons, list)
        or not failure_reasons
        or any(not isinstance(reason, str) or not reason.strip() for reason in failure_reasons)
    ):
        raise ValueError("state failure reasons are invalid")
    cycles = state["cycles"]
    cycle_count = state["cycle_count"]
    if (
        isinstance(cycles, bool)
        or not isinstance(cycles, int)
        or not 1 <= cycles <= 5
        or isinstance(cycle_count, bool)
        or not isinstance(cycle_count, int)
        or not 1 <= cycle_count <= 5
        or cycles != cycle_count
    ):
        raise ValueError("state cycle count is invalid")
    if not _relative_artifact(state["last_artifact"]) or state["last_artifact"] != artifact_path:
        raise ValueError("state artifact is divergent")
    last_review = state["last_review"]
    if (
        not isinstance(last_review, dict)
        or last_review.get("artifact") != artifact_path
        or not validate_review(last_review)["valid"]
    ):
        raise ValueError("state review is divergent")
    feedback = state["feedback"]
    if (
        not isinstance(feedback, list)
        or any(
            not isinstance(item, dict)
            or set(item) - {"criterion", "message", "kind"}
            or not {"criterion", "message"} <= set(item)
            or not isinstance(item["criterion"], str)
            or not item["criterion"]
            or item["criterion"] not in last_review["criteria"]
            or not isinstance(item["message"], str)
            or not item["message"].strip()
            for item in feedback
        )
        or feedback != [
            item for item in last_review["feedback"]
            if item.get("kind", "required_fix") == "required_fix"
        ]
    ):
        raise ValueError("state feedback is invalid")
    failed_criteria = state["failed_criteria"]
    expected_failed = sorted(validate_review(last_review)["quality_feedback"])
    if (
        not isinstance(failed_criteria, list)
        or any(not isinstance(item, str) for item in failed_criteria)
        or sorted(failed_criteria) != expected_failed
    ):
        raise ValueError("state failed criteria are invalid")
    if state["status"] == "approved" and (
        not validate_review(last_review)["gate_passed"]
    ):
        raise ValueError("approved state does not pass acceptance gates")
    checks = _artifact_checks(root, artifact_path, artifact_path)
    artifact_file = root / artifact_path
    expected = None
    try:
        if artifact_file.exists() and artifact_file.is_file():
            expected = "sha256:" + sha256(artifact_file.read_bytes()).hexdigest()
    except (UnicodeDecodeError, OSError) as error:
        raise ValueError(f"artifact fingerprint failed: {error}") from error
    if checks and (state["status"] == "approved" or checks[0].startswith("artifact validation failed:")):
        raise ValueError(checks[0])
    fingerprint = state["artifact_fingerprint"]
    if (
        not isinstance(fingerprint, (str, type(None)))
        or fingerprint is not None and (
            len(fingerprint) != 71
            or not fingerprint.startswith("sha256:")
            or any(character not in "0123456789abcdef" for character in fingerprint[7:])
        )
        or (expected is not None and fingerprint != expected)
        or (expected is None and fingerprint is not None)
        or state["status"] == "approved" and checks
    ):
        raise ValueError("state fingerprint is divergent")


def _terminal(directory, result, workspace_root=None):
    if directory is not None:
        try:
            _persist_terminal(directory, result)
        except (UnicodeDecodeError, OSError) as error:
            return _blocked(
                result.get("cycles", 1),
                [f"persistence error: {error}"],
                result.get("last_artifact", ""),
                result.get("last_review"),
                result.get("feedback", []),
                result.get("failed_criteria", []),
                workspace_root=workspace_root,
            )
    return result


def _artifact_checks(root, expected, actual):
    if not _relative_artifact(expected):
        return [_artifact_path_error(expected)]
    if not _relative_artifact(actual):
        return [_artifact_path_error(actual)]
    if actual != expected:
        return ["artifact differs from expected path"]
    expected_file = (root / expected).resolve()
    if root not in expected_file.parents:
        return ["artifact path is outside root"]
    try:
        if not expected_file.exists():
            return ["artifact missing"]
        if not expected_file.is_file():
            return ["artifact not regular"]
        if expected_file.stat().st_size == 0:
            return ["artifact empty"]
    except (UnicodeDecodeError, OSError) as error:
        return [f"artifact validation failed: {error}"]
    return []


def _partial_review(directory, run_id, artifact, cycle):
    if directory is None:
        return None, []
    path = directory / f"cycle-{cycle:02d}.yaml"
    if not path.exists():
        return None, []
    payload = _load_json(path, None)
    key = [run_id, artifact, cycle]
    if not isinstance(payload, dict) or payload.get("idempotency_key") != key:
        return None, ["partial cycle idempotency key divergent"]
    review = payload.get("review")
    validation = validate_review(review)
    if not validation["valid"] or review.get("artifact") != artifact:
        return None, ["partial cycle payload divergent"]
    return review, []


def _classify_cycle(result, validation, cycle, max_cycles, artifact_path, directory, root):
    last_artifact = artifact_path
    last_review = result
    blocked = lambda *args: _blocked(*args, workspace_root=root)
    if result["hard_failures"]:
        return _terminal(directory, blocked(cycle, result["hard_failures"], last_artifact, last_review, result["feedback"]), root)

    failed_criteria = set(validation["quality_feedback"])
    provided_criteria = {item["criterion"] for item in result["feedback"]}
    if result.get("review_scope", "strict") == "strict" and result["feedback"]:
        failed_criteria.update(item["criterion"] for item in result["feedback"])
    quality_failed = bool(failed_criteria) or result["coverage"] < 0.99
    if quality_failed:
        scoped_review = result.get("review_scope", "strict") in {"factual", "editorial", "humanization"}
        coverage_gaps = set(result.get("coverage_gaps", []))
        coverage_fixes = [
            item for item in result["feedback"]
            if item.get("kind", "required_fix") == "required_fix"
            and (not scoped_review or item.get("criterion") in coverage_gaps)
        ]
        if result["coverage"] < 0.99 and not coverage_fixes:
            return _terminal(
                directory,
                blocked(
                    cycle,
                    ["coverage below 0.99 requires required_fix feedback associated with a declared coverage_gap"],
                    last_artifact,
                    last_review,
                    result["feedback"],
                    sorted(failed_criteria),
                ),
                root,
            )
        if not failed_criteria <= provided_criteria:
            return _terminal(directory, blocked(cycle, ["feedback missing for failed criterion"], last_artifact, last_review, result["feedback"], sorted(failed_criteria)), root)
        if cycle == max_cycles:
            return _terminal(directory, blocked(cycle, ["quality gates not met"], last_artifact, last_review, result["feedback"], sorted(failed_criteria)), root)
        return {"status": "retry", "cycles": cycle, "cycle_count": cycle,
                "feedback": deepcopy(result["feedback"]), "last_review": deepcopy(result),
                "failed_criteria": sorted(failed_criteria), "failure_reasons": []}

    if result["decision"] == "feedback":
        if not result["feedback"]:
            return _terminal(directory, blocked(cycle, ["feedback decision has no actionable feedback"], last_artifact, last_review, result["feedback"]), root)
        if cycle == max_cycles:
            return _terminal(directory, blocked(cycle, ["feedback remained unresolved"], last_artifact, last_review, result["feedback"]), root)
        return {"status": "retry", "cycles": cycle, "cycle_count": cycle,
                "feedback": deepcopy(result["feedback"]), "last_review": deepcopy(result),
                "failed_criteria": [], "failure_reasons": []}

    try:
        artifact_fingerprint = "sha256:" + sha256((root / last_artifact).read_bytes()).hexdigest()
    except (UnicodeDecodeError, OSError) as error:
        return _terminal(
            directory,
            blocked(
                cycle,
                [f"artifact fingerprint failed: {error}"],
                last_artifact,
                last_review,
                [],
            ),
            root,
        )
    return _terminal(directory, {
        "status": "approved", "cycle_count": cycle, "cycles": cycle,
        "last_artifact": last_artifact, "last_review": last_review,
        "feedback": [], "failed_criteria": [], "failure_reasons": ["approved"],
        "artifact_fingerprint": artifact_fingerprint,
    }, root)


def _journal_review(directory, run_id, artifact_path, cycle, result):
    _atomic_json(directory / f"cycle-{cycle:02d}.yaml", {
        "idempotency_key": [run_id, artifact_path, cycle], "review": result})
    _persist_event(directory, run_id, artifact_path, cycle, "review", {"review": result})


def evaluate_cycle(review, *, cycle, artifact_path, workspace_root, max_cycles=5):
    """Classify an existing review without writing any journal files."""
    validation = validate_review(review)
    if not validation["valid"] or review.get("artifact") != artifact_path:
        raise ValueError("invalid review or artifact")
    return _classify_cycle(review, validation, cycle, max_cycles, artifact_path,
                           None, Path(workspace_root).resolve())


def record_cycle(review, *, cycle, artifact_path, persistence_dir, run_id="run",
                 workspace_root=None, max_cycles=5):
    """Record one completed cycle using the native journal and Gauntlet gates.

    The caller must ensure the artifact exists before calling. Incomplete or
    inconsistent journals are rejected without attempting recovery writes.
    """
    if (isinstance(cycle, bool) or not isinstance(cycle, int) or
            isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or
            not 1 <= cycle <= max_cycles <= 5):
        raise ValueError("cycle or max_cycles is invalid")
    root = Path.cwd().resolve() if workspace_root is None else Path(workspace_root).resolve()
    directory = Path(persistence_dir)
    validation = validate_review(review)
    if not validation["valid"] or review.get("artifact") != artifact_path:
        raise ValueError("invalid review or artifact")
    checks = _artifact_checks(root, artifact_path, artifact_path)
    if checks:
        raise ValueError("; ".join(checks))
    if directory.exists():
        if not directory.is_dir() or any(p.is_symlink() for p in directory.iterdir()):
            raise ValueError("invalid journal directory")
        if (directory / "state.yaml").exists():
            raise ValueError("journal already terminal")
    events = _load_events(directory / "events.yaml")
    paths = sorted(directory.glob("cycle-*.yaml")) if directory.exists() else []
    if len(paths) != cycle - 1 or len(events) != 3 * (cycle - 1):
        raise ValueError("journal cycle history is incomplete")
    for index in range(1, cycle):
        stored, errors = _partial_review(directory, run_id, artifact_path, index)
        expected = [
            {"type": "cycle-start", "idempotency_key": [run_id, artifact_path, index, "cycle-start"], "cycle": index},
            {"type": "deterministic-checks", "idempotency_key": [run_id, artifact_path, index, "deterministic-checks"], "checks": []},
            {"type": "review", "idempotency_key": [run_id, artifact_path, index, "review"], "review": stored},
        ]
        if (paths[index - 1].name != f"cycle-{index:02d}.yaml" or errors or stored is None
                or events[(index - 1) * 3:index * 3] != expected
                or evaluate_cycle(stored, cycle=index, max_cycles=max_cycles,
                                  artifact_path=artifact_path, workspace_root=root)["status"] != "retry"):
            raise ValueError("journal history is divergent")
    _persist_event(directory, run_id, artifact_path, cycle, "cycle-start", {"cycle": cycle})
    _persist_event(directory, run_id, artifact_path, cycle, "deterministic-checks", {"checks": []})
    _journal_review(directory, run_id, artifact_path, cycle, review)
    outcome = _classify_cycle(review, validation, cycle, max_cycles, artifact_path, directory, root)
    if any(reason.startswith(("persistence ", "artifact fingerprint failed"))
           for reason in outcome["failure_reasons"]):
        raise OSError("Gauntlet persistence failed: " + "; ".join(outcome["failure_reasons"]))
    return outcome


def run_gauntlet(executor, reviewer, max_cycles=5, *, artifact_path, persistence_dir=None, run_id="run", workspace_root=None):
    """Run isolated executor/reviewer cycles and return approved or blocked."""
    if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or not 1 <= max_cycles <= 5:
        raise ValueError("max_cycles must be an integer between 1 and 5")
    if not _relative_artifact(artifact_path):
        return _blocked(0, [_artifact_path_error(artifact_path)])
    if not callable(executor) or not callable(reviewer):
        return _blocked(0, ["executor/reviewer unavailable"])
    if executor is reviewer:
        return _blocked(0, ["executor and reviewer must be distinct callbacks"])
    root = Path.cwd().resolve() if workspace_root is None else Path(workspace_root).resolve()
    blocked = lambda *args: _blocked(*args, workspace_root=root)
    directory = Path(persistence_dir) if persistence_dir is not None else None
    if directory is not None:
        try:
            if directory.exists() and not directory.is_dir():
                return blocked(0, ["persistence directory is not a directory"])
        except (UnicodeDecodeError, OSError) as error:
            return blocked(0, [f"persistence directory validation failed: {error}"])
        state_path = directory / "state.yaml"
        try:
            existing = _load_json(state_path, None)
        except (UnicodeDecodeError, OSError, ValueError) as error:
            return blocked(0, [f"persistence error: {error}"])
        try:
            state_exists = state_path.exists()
        except (UnicodeDecodeError, OSError) as error:
            return blocked(0, [f"persistence state validation failed: {error}"])
        if state_exists:
            if not isinstance(existing, dict):
                return blocked(0, ["state payload is invalid"])
            if existing.get("status") in {"approved", "blocked"}:
                try:
                    _validate_terminal_state(existing, artifact_path, root)
                except ValueError as error:
                    return blocked(0, [str(error)])
                return existing
            return blocked(0, ["state payload is invalid"])
    feedback = []
    last_artifact = ""
    last_review = None
    for cycle in range(1, max_cycles + 1):
        if directory is not None:
            try:
                _persist_event(directory, run_id, artifact_path, cycle, "cycle-start", {"cycle": cycle})
            except (UnicodeDecodeError, OSError, ValueError) as error:
                return blocked(cycle, [f"persistence error: {error}"], artifact_path)
        try:
            stored_review, partial_errors = _partial_review(directory, run_id, artifact_path, cycle)
        except (UnicodeDecodeError, OSError, ValueError) as error:
            return blocked(cycle, [f"persistence error: {error}"], artifact_path)
        if partial_errors:
            return _terminal(directory, blocked(cycle, partial_errors, artifact_path), root)
        if stored_review is not None:
            last_artifact = artifact_path
            result = stored_review
            checks = _artifact_checks(root, artifact_path, artifact_path)
        else:
            try:
                last_artifact = executor(deepcopy(feedback))
            except Exception as error:
                return _terminal(directory, blocked(cycle, [f"executor unavailable: {error}"], last_artifact), root)
            checks = _artifact_checks(root, artifact_path, last_artifact)
        if directory is not None:
            try:
                _persist_event(directory, run_id, artifact_path, cycle, "deterministic-checks", {"checks": checks})
            except (UnicodeDecodeError, OSError) as error:
                return blocked(cycle, [f"persistence error: {error}"], last_artifact)
        if checks:
            return _terminal(directory, blocked(cycle, checks, last_artifact), root)

        if stored_review is None:
            try:
                result = reviewer(last_artifact, deepcopy(feedback))
            except Exception as error:
                return _terminal(directory, blocked(cycle, [f"reviewer unavailable: {error}"], last_artifact), root)

            validation = validate_review(result)
            if not validation["valid"]:
                return _terminal(directory, blocked(cycle, validation["errors"], last_artifact, result), root)
        else:
            validation = validate_review(result)
        if result["artifact"] != artifact_path:
            return _terminal(directory, blocked(cycle, ["review artifact differs from expected path"], last_artifact, result), root)
        last_review = result
        if directory is not None:
            try:
                _journal_review(directory, run_id, artifact_path, cycle, result)
            except (UnicodeDecodeError, OSError) as error:
                return blocked(cycle, [f"persistence error: {error}"], last_artifact, last_review, result["feedback"])
        outcome = _classify_cycle(result, validation, cycle, max_cycles, last_artifact, directory, root)
        if outcome["status"] != "retry":
            return outcome
        feedback = deepcopy([item for item in outcome["feedback"]
                             if item.get("kind", "required_fix") == "required_fix"])

    return _terminal(directory, blocked(max_cycles, ["maximum cycles exhausted"], last_artifact, last_review, feedback), root)
