from datetime import date, time
from pathlib import Path

import yaml

from author_topic import create_author_topic
from linkedin_scheduling import (
    complete_receipt,
    move_after_confirmation,
    prepare_run,
    validate_scheduling_request,
)
from scheduling_slots import validate_slot
from scripts.conteudo_os_data import collect_dashboard_data
from topic_artifacts import resolve_topic_for_draft


def test_author_topic_keeps_identity_through_local_post_approval_and_move(tmp_path):
    draft = tmp_path / "content" / "drafts" / "reaction-note.md"
    draft.parent.mkdir(parents=True)
    draft.write_text(
        "## Decisão e latência operacional\n\n"
        "O contexto completo do post permanece neste arquivo.\n\n"
        "## Fontes\n- Registro autoral — https://example.com — 2026-10-30\n",
        encoding="utf-8",
    )
    brief = tmp_path / "research" / "briefs" / "evidence.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("Brief com fontes e evidências.\n", encoding="utf-8")
    signal_file = tmp_path / "research" / "signals" / "signals_2026-10-30.yaml"
    signal_file.parent.mkdir(parents=True)
    signal_file.write_text(
        yaml.safe_dump(
            {"signals": [{"id": "signal_20261030_001", "status": "discovered"}]}
        ),
        encoding="utf-8",
    )
    topics_dir = tmp_path / "research" / "topics"
    topics_file = topics_dir / "topics_2026-10-30.yaml"
    topics_dir.mkdir(parents=True)
    topics_file.write_text(yaml.safe_dump({"topics": []}), encoding="utf-8")

    created = create_author_topic(
        {
            "explicit_conversion": True,
            "source_signal_id": "signal_20261030_001",
            "draft_file": "content/drafts/reaction-note.md",
            "evidence_brief_path": "research/briefs/evidence.md",
            "title": "Decisão e latência operacional",
            "pillars": ["lideranca_operacoes"],
            "central_question": "O que a latência decisória faz com a janela de execução?",
            "possible_thesis": "Uma decisão tardia pode perder a janela em que ainda podia ser executada.",
            "author_connection": "strong",
            "novelty": {
                "verdict": "new",
                "vs_published": [],
                "new_case": "O signal selecionado pelo autor documenta um caso novo.",
            },
            "diversity": {
                "context": ["emergency_election_operations"],
                "mechanism": ["decision_latency_execution_window"],
                "actor": ["operational_decision_owner"],
                "change_type": ["late_emergency_order"],
            },
        },
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[
            {
                "id": "topic_published_older",
                "status": "published",
                "diversity": {
                    "context": ["retail_delivery"],
                    "mechanism": ["inventory_proximity"],
                    "actor": ["merchant"],
                    "change_type": ["business_model_shift"],
                },
            }
        ],
        conversion_date=date(2026, 10, 30),
    )
    topic_id = created["topic_id"]

    dashboard_topic = next(
        topic
        for topic in collect_dashboard_data(tmp_path).topics
        if topic.raw["id"] == topic_id
    )
    assert dashboard_topic.raw["signals"] == ["signal_20261030_001"]
    assert [signal.raw["id"] for signal in dashboard_topic.signals] == [
        "signal_20261030_001"
    ]
    assert dashboard_topic.draft_file == draft.resolve()
    assert dashboard_topic.brief_file == brief.resolve()
    assert dashboard_topic.artifact_issues == []
    resolved_id, resolved_topic, _ = resolve_topic_for_draft(
        draft,
        topics_dir=topics_dir,
        root=tmp_path,
    )
    assert resolved_id == topic_id
    assert resolved_topic["status"] == "drafted"

    document = yaml.safe_load(topics_file.read_text(encoding="utf-8"))
    document["topics"][0]["status"] = "approved"
    topics_file.write_text(
        yaml.safe_dump(document, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    draft.write_text("<!-- approved -->\n" + draft.read_text(encoding="utf-8"), encoding="utf-8")

    scheduled_at = "2026-11-02T10:00 America/Sao_Paulo"
    assert validate_slot(date(2026, 11, 2), time(10, 0), topic_id=topic_id) == []
    request = validate_scheduling_request(
        draft,
        scheduled_at,
        approved=True,
        now="2026-10-30T09:00:00-03:00",
        topics_dir=topics_dir,
        root=tmp_path,
    )
    assert request["topic_id"] == topic_id

    receipt_path = prepare_run(
        request,
        run_id="author-topic-local-confirmation",
        runs_dir=tmp_path / "runs",
    )
    complete_receipt(
        receipt_path,
        displayed_timestamp=scheduled_at,
        browser_state={
            "scheduled_list": "confirmed",
            "screenshot_evidence": "fixture-only local simulation",
            "post_identity_evidence": topic_id,
            "scheduled_list_evidence": "fixture-only local simulation",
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
    )

    published_dir = tmp_path / "content" / "published"
    published_dir.mkdir(parents=True)
    moved = move_after_confirmation(
        draft,
        receipt_path,
        destination=published_dir,
        topics_dir=topics_dir,
        root=tmp_path,
    )
    resolved_after_move, published_topic, _ = resolve_topic_for_draft(
        moved,
        topics_dir=topics_dir,
        root=tmp_path,
    )

    updated_topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert moved == published_dir / draft.name
    assert not draft.exists()
    assert resolved_after_move == topic_id
    assert published_topic["id"] == topic_id
    assert published_topic["status"] == "published"
    assert updated_topic["draft_file"] == "content/published/reaction-note.md"
    assert "<!-- agendado: 2026-11-02T10:00 America/Sao_Paulo -->" in moved.read_text(
        encoding="utf-8"
    )
