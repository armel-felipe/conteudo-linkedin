from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from linkedin_scheduling import (
    complete_receipt,
    move_after_confirmation,
    prepare_run,
    validate_scheduling_request,
)


def make_post(tmp_path: Path, approved: bool = True, scheduled: bool = False) -> Path:
    text = [
        "## Título",
        "**Negrito** #tag",
        "",
        "## Fontes",
        "- Fonte — https://example.com — 2026-09-15",
    ]
    if approved:
        text.insert(0, "<!-- approved -->")
    if scheduled:
        text.insert(0, "<!-- agendado: 2026-09-20T10:00 America/Sao_Paulo -->")
    drafts = tmp_path / "content" / "drafts"
    drafts.mkdir(parents=True, exist_ok=True)
    path = drafts / "topic_20260915_01.md"
    path.write_text("\n".join(text) + "\n", encoding="utf-8")
    topics_dir = tmp_path / "research" / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    (topics_dir / "topics_2026-09-15.yaml").write_text(
        yaml.safe_dump({
            "topics": [{"id": path.stem, "status": "approved" if approved else "drafted"}]
        }, sort_keys=False),
        encoding="utf-8",
    )
    return path


def make_author_origin_post(tmp_path: Path, *, status: str = "approved") -> tuple[Path, str]:
    draft = tmp_path / "content" / "drafts" / "rascunho-autoral.md"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text(
        "<!-- approved -->\nTexto autoral.\n\n## Fontes\n- Fonte\n",
        encoding="utf-8",
    )
    topic_id = "topic_author_20261030_decision_latency"
    topics_dir = tmp_path / "research" / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    (topics_dir / "topics_2026-10-30.yaml").write_text(
        yaml.safe_dump({
            "topics": [{
                "id": topic_id,
                "origin": "author_material",
                "draft_file": "content/drafts/rascunho-autoral.md",
                "status": status,
            }]
        }, sort_keys=False),
        encoding="utf-8",
    )
    return draft, topic_id


def test_validate_rejects_post_outside_drafts(tmp_path):
    post = make_post(tmp_path)
    post.unlink()
    post = tmp_path / "content" / "published" / "post.md"
    post.parent.mkdir()
    post.write_text("Texto\n\n## Fontes\n- Fonte\n")
    with pytest.raises(ValueError, match="content/drafts"):
        validate_scheduling_request(post, "2026-09-20T10:00 America/Sao_Paulo", approved=True)


def test_validate_rejects_post_without_approval(tmp_path):
    post = make_post(tmp_path, approved=False)
    with pytest.raises(ValueError, match="approved"):
        validate_scheduling_request(post, "2026-09-20T10:00 America/Sao_Paulo", approved=False)


def test_validate_rejects_post_without_sources(tmp_path):
    post = make_post(tmp_path)
    post.write_text("Texto\n")
    with pytest.raises(ValueError, match="Fontes"):
        validate_scheduling_request(post, "2026-09-20T10:00 America/Sao_Paulo", approved=True)


def test_validate_accepts_delimited_internal_source_block_without_heading(tmp_path):
    post = make_post(tmp_path)
    post.write_text(
        "<!-- approved -->\n"
        "Texto autoral.\n\n"
        "<!-- fontes: registro interno, nao publicar -->\n"
        "- Fonte: https://example.com\n"
        "<!-- fim do bloco de fontes -->\n",
        encoding="utf-8",
    )

    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )

    assert request["linkedin_text"] == "Texto autoral."


def test_validate_rejects_invalid_timestamp(tmp_path):
    post = make_post(tmp_path)
    with pytest.raises(ValueError, match="timestamp"):
        validate_scheduling_request(post, "not-a-date", approved=True)


def test_validate_rejects_already_scheduled_marker(tmp_path):
    post = make_post(tmp_path, scheduled=True)
    with pytest.raises(ValueError, match="agendado"):
        validate_scheduling_request(post, "2026-09-20T10:00 America/Sao_Paulo", approved=True)


def test_validate_converts_markdown_without_cru_markup(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    assert request["linkedin_text"].startswith("Título\nNegrito #tag\n\n")
    assert request["checks"]["approved_file"] is True
    assert request["checks"]["markdown_converted"] is True


def test_validate_resolves_author_topic_id_without_renaming_the_draft(tmp_path):
    post, topic_id = make_author_origin_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    assert post.name == "rascunho-autoral.md"
    assert request["topic_id"] == topic_id


def test_validate_rejects_author_draft_whose_topic_is_not_approved(tmp_path):
    post, _ = make_author_origin_post(tmp_path, status="drafted")
    with pytest.raises(ValueError, match="topic is not approved"):
        validate_scheduling_request(
            post,
            "2026-09-20T10:00 America/Sao_Paulo",
            approved=True,
            now="2026-09-15T18:00:00-03:00",
        )


def test_validate_rejects_approved_marker_without_topic_record(tmp_path):
    post = tmp_path / "content" / "drafts" / "orphan.md"
    post.parent.mkdir(parents=True)
    post.write_text("<!-- approved -->\nTexto\n\n## Fontes\n- Fonte\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no topic matches draft"):
        validate_scheduling_request(
            post,
            "2026-09-20T10:00 America/Sao_Paulo",
            approved=True,
            now="2026-09-15T18:00:00-03:00",
        )


def test_prepare_run_persists_all_gates_as_not_run(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="run-1", runs_dir=tmp_path / "runs")
    receipt = yaml.safe_load(receipt_path.read_text())
    assert receipt["topic_id"] == "topic_20260915_01"
    assert receipt["requested_timestamp"] == "2026-09-20T10:00 America/Sao_Paulo"
    assert receipt["route"] == "orca_browser"
    assert receipt["browser_attempted"] is False
    for field in ("date_selected", "time_selected", "summary", "preview"):
        assert receipt[field] == "not_run"


def test_complete_receipt_fails_without_scheduled_list(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="run-1", runs_dir=tmp_path / "runs")
    with pytest.raises(ValueError, match="scheduled_list"):
        complete_receipt(
            receipt_path,
            displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
            browser_state={"scheduled_list": "not confirmed"},
            events=schedule_events(),
        )


def test_complete_receipt_accepts_agent_desktop_with_accessibility_evidence(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="agent-run", runs_dir=tmp_path / "runs")
    complete_receipt(
        str(receipt_path),
        displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
        browser_state={
            "scheduled_list": "confirmed",
            "accessibility_evidence": "árvore de acessibilidade mostra a publicação agendada",
            "post_identity_evidence": "conteúdo e horário conferidos na lista",
            "scheduled_list_evidence": "lista confirmada em seg., 9 de nov. às 10:00",
        },
        events=[
            "approved_file",
            "markdown_converted",
            "browser_attempt",
            "accessibility_evidence",
            "visual_route",
            "orca_browser_attempt",
            "agent_desktop_attempt",
            "date_selected",
            "time_selected",
            "summary_confirmed",
            "advance",
            "final_preview_confirmed",
            "schedule",
            "confirmation",
            "scheduled_list_confirmed",
            "timestamp_registered",
        ],
        route="agent_desktop",
        fallback="agent_desktop",
        vision="accessibility_tree",
        vision_fallback_reason="screen_recording_denied",
        route_reasons={
            "orca_browser": "unavailable outside Orca session",
            "browser_native": "unavailable",
            "agent_desktop": "account confirmed and page inspected",
        },
    )
    audit = yaml.safe_load(receipt_path.with_name("audit-receipt.yaml").read_text())
    assert audit["route"] == "agent_desktop"
    assert audit["fallback"] == "agent_desktop"
    assert audit["vision"] == "accessibility_tree"
    assert audit["agent_desktop_attempted"] is True


def test_complete_receipt_persists_orca_first_route_history(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="orca-run", runs_dir=tmp_path / "runs")
    complete_receipt(
        receipt_path,
        displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
        browser_state={
            "scheduled_list": "confirmed",
            "screenshot_evidence": "Orca browser screenshot",
            "post_identity_evidence": "content and timestamp match",
            "scheduled_list_evidence": "scheduled post confirmed",
        },
        events=[
            "approved_file",
            "markdown_converted",
            "browser_attempt",
            "screenshot",
            "visual_route",
            "orca_browser_attempt",
            "date_selected",
            "time_selected",
            "summary_confirmed",
            "advance",
            "final_preview_confirmed",
            "schedule",
            "confirmation",
            "scheduled_list_confirmed",
            "timestamp_registered",
        ],
        route="orca_browser",
        route_reasons={"orca_browser": "Orca embedded tab used"},
    )
    audit = yaml.safe_load(receipt_path.with_name("audit-receipt.yaml").read_text())
    assert audit["route"] == "orca_browser"
    assert audit["route_attempted"] == ["orca_browser"]
    assert audit["orca_browser_attempted"] is True


def test_complete_receipt_requires_reason_for_each_fallback_route(tmp_path):
    post = make_post(tmp_path)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="fallback-no-reasons", runs_dir=tmp_path / "runs")
    with pytest.raises(ValueError, match="route reasons"):
        complete_receipt(
            receipt_path,
            displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
            browser_state={
                "scheduled_list": "confirmed",
                "screenshot_evidence": "visual evidence",
                "post_identity_evidence": "content and timestamp match",
                "scheduled_list_evidence": "scheduled post confirmed",
            },
            events=[
                "approved_file",
                "markdown_converted",
                "browser_attempt",
                "screenshot",
                "visual_route",
                "orca_browser_attempt",
                "agent_desktop_attempt",
                "date_selected",
                "time_selected",
                "summary_confirmed",
                "advance",
                "final_preview_confirmed",
                "schedule",
                "confirmation",
                "scheduled_list_confirmed",
                "timestamp_registered",
            ],
            route="agent_desktop",
            fallback="agent_desktop",
        )


def test_move_after_confirmation_moves_to_published(tmp_path):
    post = make_post(tmp_path)
    (post.parent.parent / "published").mkdir(exist_ok=True)
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="run-1", runs_dir=tmp_path / "runs")
    complete_receipt(
        receipt_path,
        displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
        browser_state={
            "scheduled_list": "confirmed",
            "screenshot_evidence": "visual",
            "post_identity_evidence": "topic_20260915_01",
            "scheduled_list_evidence": "list confirmed",
        },
        events=schedule_events(),
    )
    moved = move_after_confirmation(
        post,
        receipt_path,
        destination=tmp_path / "content" / "published",
    )
    assert moved == tmp_path / "content" / "published" / "topic_20260915_01.md"
    assert moved.is_file()
    assert not post.exists()
    assert "<!-- agendado: 2026-09-20T10:00 America/Sao_Paulo -->" in moved.read_text(encoding="utf-8")


def test_move_after_confirmation_updates_author_topic_mapping(tmp_path):
    post, topic_id = make_author_origin_post(tmp_path)
    topics_dir = tmp_path / "research" / "topics"
    request = validate_scheduling_request(
        post,
        "2026-09-20T10:00 America/Sao_Paulo",
        approved=True,
        now="2026-09-15T18:00:00-03:00",
    )
    receipt_path = prepare_run(request, run_id="author-run", runs_dir=tmp_path / "runs")
    complete_receipt(
        receipt_path,
        displayed_timestamp="2026-09-20T10:00 America/Sao_Paulo",
        browser_state={
            "scheduled_list": "confirmed",
            "screenshot_evidence": "visual",
            "post_identity_evidence": "topic is visible",
            "scheduled_list_evidence": "list confirmed",
        },
        events=schedule_events(),
    )

    moved = move_after_confirmation(
        post,
        receipt_path,
        destination=tmp_path / "content" / "published",
        topics_dir=topics_dir,
        root=tmp_path,
    )

    document = yaml.safe_load((topics_dir / "topics_2026-10-30.yaml").read_text(encoding="utf-8"))
    topic = document["topics"][0]
    assert moved == tmp_path / "content" / "published" / "rascunho-autoral.md"
    assert topic["id"] == topic_id
    assert topic["status"] == "published"
    assert topic["draft_file"] == "content/published/rascunho-autoral.md"


def test_cli_exposes_validate_and_prepare_commands(tmp_path):
    post = make_post(tmp_path)
    env = {"PYTHONPATH": str(Path(__file__).parents[1])}
    validate = subprocess.run(
        [sys.executable, "linkedin_scheduling.py", "validate", str(post),
         "2026-09-20T10:00 America/Sao_Paulo", "--approved", "--now",
         "2026-09-15T18:00:00-03:00"],
        capture_output=True, text=True, env=env, check=False,
    )
    assert validate.returncode == 0
    assert "topic_20260915_01" in validate.stdout

    prepare = subprocess.run(
        [sys.executable, "linkedin_scheduling.py", "prepare", str(post),
         "2026-09-20T10:00 America/Sao_Paulo", "--approved", "--now",
         "2026-09-15T18:00:00-03:00", "--run-id", "run-cli",
         "--runs-dir", str(tmp_path / "runs")],
        capture_output=True, text=True, env=env, check=False,
    )
    assert prepare.returncode == 0
    assert (tmp_path / "runs" / "run-cli" / "receipt.yaml").is_file()


def schedule_events():
    return [
        "approved_file",
        "markdown_converted",
        "browser_attempt",
        "screenshot",
        "visual_route",
        "orca_browser_attempt",
        "date_selected",
        "time_selected",
        "summary_confirmed",
        "advance",
        "final_preview_confirmed",
        "schedule",
        "confirmation",
        "scheduled_list_confirmed",
        "timestamp_registered",
    ]
