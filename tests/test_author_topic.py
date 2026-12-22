from datetime import date
from pathlib import Path

import pytest
import yaml

from author_topic import create_author_topic, main, make_author_topic_id, _load_recent_topics


def request_for(draft_file: str, brief_file: str, **overrides):
    request = {
        "explicit_conversion": True,
        "draft_file": draft_file,
        "evidence_brief_path": brief_file,
        "title": "Decisão e latência operacional",
        "pillars": ["lideranca_operacoes"],
        "central_question": "O que a latência decisória faz com a janela de execução?",
        "possible_thesis": "Uma decisão tardia pode perder a janela em que ainda podia ser executada.",
        "author_connection": "strong",
        "novelty": {"verdict": "new", "vs_published": [], "new_case": "Caso fornecido pelo autor."},
        "diversity": {
            "context": ["emergency_election_operations"],
            "mechanism": ["decision_latency_execution_window"],
            "actor": ["operational_decision_owner"],
            "change_type": ["late_emergency_order"],
        },
    }
    request.update(overrides)
    return request


def make_inputs(tmp_path: Path):
    draft = tmp_path / "content" / "drafts" / "author-source.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("Texto autoral original.\n", encoding="utf-8")
    brief = tmp_path / "research" / "briefs" / "evidence.md"
    brief.parent.mkdir(parents=True)
    brief.write_text("Registro de evidências, sem repetir o texto integral.\n", encoding="utf-8")
    topics_file = tmp_path / "research" / "topics" / "topics_2026-10-30.yaml"
    topics_file.parent.mkdir(parents=True)
    existing = {
        "discovery_shortfall": {"reason": "Não altere esta seção ao anexar um topic autoral."},
        "topics": [],
    }
    topics_file.write_text(yaml.safe_dump(existing, allow_unicode=True, sort_keys=False), encoding="utf-8")
    backlog = tmp_path / "content" / "backlog.md"
    backlog.write_text("# Backlog existente\n\nNenhuma mudança nesta conversão.\n", encoding="utf-8")
    return draft, brief, topics_file, backlog


def recent_topic(**overrides):
    topic = {
        "id": "topic_old_01",
        "status": "published",
        "diversity": {
            "context": ["retail_delivery"],
            "mechanism": ["inventory_proximity"],
            "actor": ["merchant"],
            "change_type": ["business_model_shift"],
        },
        "possible_thesis": "Local inventory changes the economics of fast delivery.",
    }
    topic.update(overrides)
    return topic


def make_source_signal(root: Path, signal_id: str):
    signal_file = root / "research" / "signals" / "signals_2026-10-30.yaml"
    signal_file.parent.mkdir(parents=True, exist_ok=True)
    signal_file.write_text(
        yaml.safe_dump({"signals": [{"id": signal_id, "status": "discovered"}]}),
        encoding="utf-8",
    )
    return signal_file


def test_make_author_topic_id_uses_local_date_and_ascii_slug():
    assert make_author_topic_id(
        "Decisão e Latência Operacional", date(2026, 10, 30)
    ) == "topic_author_20261030_decisao_e_latencia_operacional"


def test_author_topic_conversion_requires_explicit_intent(tmp_path):
    draft, brief, topics_file, backlog = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        explicit_conversion=False,
    )

    with pytest.raises(PermissionError, match="explicit author conversion"):
        create_author_topic(
            request,
            root=tmp_path,
            topics_file=topics_file,
            recent_topics=[recent_topic()],
            conversion_date=date(2026, 10, 30),
        )

    assert len(yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"]) == 0
    assert backlog.read_text(encoding="utf-8").startswith("# Backlog existente")
    assert draft.read_text(encoding="utf-8") == "Texto autoral original.\n"


def test_author_topic_cli_requires_conversion_flag_before_reading_request():
    with pytest.raises(SystemExit) as error:
        main([])
    assert error.value.code == 2


def test_author_topic_request_rejects_raw_draft_text(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        draft_text="Texto integral que não deve ir para o topic YAML.",
    )

    with pytest.raises(ValueError, match="unexpected metadata fields"):
        create_author_topic(
            request,
            root=tmp_path,
            topics_file=topics_file,
            recent_topics=[recent_topic()],
            conversion_date=date(2026, 10, 30),
        )


def test_author_topic_conversion_creates_drafted_topic_without_fake_signals_or_scores(tmp_path):
    draft, brief, topics_file, backlog = make_inputs(tmp_path)
    original_draft = draft.read_bytes()
    original_backlog = backlog.read_bytes()
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    document = yaml.safe_load(topics_file.read_text(encoding="utf-8"))
    topic = document["topics"][0]
    assert result["result"] == "created"
    assert topic["id"] == "topic_author_20261030_decisao_e_latencia_operacional"
    assert topic["origin"] == "author_material"
    assert topic["status"] == "drafted"
    assert topic["draft_file"] == "content/drafts/author-source.md"
    assert topic["evidence_brief"] == "research/briefs/evidence.md"
    assert topic["signals"] == []
    assert "scores" not in topic
    assert document["discovery_shortfall"]["reason"].startswith("Não altere")
    assert draft.read_bytes() == original_draft
    assert backlog.read_bytes() == original_backlog
    assert brief.is_file()


def test_author_topic_conversion_links_an_existing_source_signal(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    make_source_signal(tmp_path, "signal_20261030_001")
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        source_signal_id="signal_20261030_001",
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "created"
    assert topic["source_signal_id"] == "signal_20261030_001"
    assert topic["signals"] == ["signal_20261030_001"]


def test_author_topic_conversion_rejects_a_missing_source_signal_before_writing(tmp_path):
    _, _, topics_file, backlog = make_inputs(tmp_path)
    original_topics = topics_file.read_bytes()
    original_backlog = backlog.read_bytes()
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        source_signal_id="signal_missing_001",
    )

    with pytest.raises(ValueError, match="source_signal_id does not match an existing signal"):
        create_author_topic(
            request,
            root=tmp_path,
            topics_file=topics_file,
            recent_topics=[recent_topic()],
            conversion_date=date(2026, 10, 30),
        )

    assert topics_file.read_bytes() == original_topics
    assert backlog.read_bytes() == original_backlog


def test_author_topic_idempotency_does_not_ignore_an_omitted_existing_source_signal(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    make_source_signal(tmp_path, "signal_20261030_001")
    linked_request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        source_signal_id="signal_20261030_001",
    )
    create_author_topic(
        linked_request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    request_without_signal = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
    )
    with pytest.raises(ValueError, match="draft is already linked to a different topic"):
        create_author_topic(
            request_without_signal,
            root=tmp_path,
            topics_file=topics_file,
            recent_topics=[recent_topic()],
            conversion_date=date(2026, 10, 30),
        )


def test_author_topic_is_idempotent_for_the_same_draft(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")
    kwargs = {
        "root": tmp_path,
        "topics_file": topics_file,
        "recent_topics": [recent_topic()],
        "conversion_date": date(2026, 10, 30),
    }

    first = create_author_topic(request, **kwargs)
    original = topics_file.read_bytes()
    second = create_author_topic(request, **kwargs)

    assert first["result"] == "created"
    assert second["result"] == "existing_identical"
    assert topics_file.read_bytes() == original
    assert len(yaml.safe_load(original)["topics"]) == 1


def test_author_topic_revalidates_only_after_incomplete_history_is_repaired(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    history_file = tmp_path / "research" / "topics" / "topics_2026-10-01.yaml"
    history_file.write_text(
        yaml.safe_dump(
            {
                "topics": [
                    {
                        "id": "topic_old_candidate",
                        "title": "Old candidate",
                        "status": "candidate",
                        "central_question": "What changed?",
                        "possible_thesis": "A distinct mechanism changed.",
                    }
                ]
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")
    kwargs = {
        "root": tmp_path,
        "topics_file": topics_file,
        "conversion_date": date(2026, 10, 30),
    }

    first = create_author_topic(
        request,
        recent_topics=_load_recent_topics(history_file.parent),
        **kwargs,
    )
    assert first["result"] == "blocked"
    assert first["block_reasons"] == [
        "incomplete diversity comparison history: topic_old_candidate"
    ]
    blocked_bytes = topics_file.read_bytes()
    repeated = create_author_topic(
        request,
        recent_topics=_load_recent_topics(history_file.parent),
        **kwargs,
    )
    assert repeated["result"] == "existing_blocked"
    assert topics_file.read_bytes() == blocked_bytes

    historical = yaml.safe_load(history_file.read_text(encoding="utf-8"))
    historical["topics"][0]["diversity"] = {
        "context": ["global_retail_inventory"],
        "mechanism": ["inventory_proximity"],
        "actor": ["retailers"],
        "change_type": ["business_model_shift"],
    }
    history_file.write_text(
        yaml.safe_dump(historical, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    retried = create_author_topic(
        request,
        recent_topics=_load_recent_topics(history_file.parent),
        revalidate_blocked=True,
        **kwargs,
    )

    stored = yaml.safe_load(topics_file.read_text(encoding="utf-8"))
    topic = stored["topics"][0]
    assert retried["result"] == "revalidated"
    assert topic["status"] == "drafted"
    assert topic["gate_revalidation"]["previous_block_reasons"] == first["block_reasons"]
    assert topic["diversity_gate"]["decision"] == "pass"
    assert len(stored["topics"]) == 1


def test_author_topic_cannot_revalidate_a_diversity_rejection(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        diversity={
            "context": ["retail_delivery"],
            "mechanism": ["inventory_proximity"],
            "actor": ["merchant"],
            "change_type": ["business_model_shift"],
        },
    )
    kwargs = {
        "root": tmp_path,
        "topics_file": topics_file,
        "recent_topics": [recent_topic()],
        "conversion_date": date(2026, 10, 30),
    }
    first = create_author_topic(request, **kwargs)
    blocked_bytes = topics_file.read_bytes()

    assert first["result"] == "blocked"
    with pytest.raises(ValueError, match="only once when its sole blocker was incomplete diversity history"):
        create_author_topic(request, revalidate_blocked=True, **kwargs)
    assert topics_file.read_bytes() == blocked_bytes


def test_author_topic_does_not_overwrite_a_conflicting_id(tmp_path):
    draft, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")
    kwargs = {
        "root": tmp_path,
        "topics_file": topics_file,
        "recent_topics": [recent_topic()],
        "conversion_date": date(2026, 10, 30),
    }
    create_author_topic(request, **kwargs)
    conflicting_draft = tmp_path / "content" / "drafts" / "other-source.md"
    conflicting_draft.write_text("Other text.\n", encoding="utf-8")
    conflicting = request_for("content/drafts/other-source.md", "research/briefs/evidence.md")
    original = topics_file.read_bytes()

    with pytest.raises(ValueError, match="topic id already exists"):
        create_author_topic(conflicting, **kwargs)

    assert topics_file.read_bytes() == original
    assert draft.read_text(encoding="utf-8") == "Texto autoral original.\n"


def test_author_topic_blocks_duplicate_novelty(tmp_path):
    _, _, topics_file, backlog = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        novelty={"verdict": "duplicate", "vs_published": ["topic_old_01"]},
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["status"] == "blocked"
    assert "novelty" in topic["block_reasons"][0]
    assert backlog.read_text(encoding="utf-8").startswith("# Backlog existente")


def test_author_topic_blocks_incomplete_diversity_classification(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        diversity={
            "context": ["unknown"],
            "mechanism": ["decision_latency_execution_window"],
            "actor": ["operational_decision_owner"],
            "change_type": ["late_emergency_order"],
        },
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["status"] == "blocked"
    assert any("diversity" in reason for reason in topic["block_reasons"])


def test_author_topic_blocks_below_minimum_distance(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        diversity={
            "context": ["retail_delivery"],
            "mechanism": ["inventory_proximity"],
            "actor": ["merchant"],
            "change_type": ["business_model_shift"],
        },
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
        minimum_distance=7,
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["status"] == "blocked"
    assert topic["diversity_gate"]["distance"] == 0
    assert topic["diversity_gate"]["decision"] == "reject"


def test_author_topic_requires_published_or_archived_comparison_history(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["status"] == "blocked"
    assert any("comparison history" in reason for reason in topic["block_reasons"])


def test_author_topic_blocks_when_recent_topic_lacks_diversity_metadata(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")
    incomplete_topic = recent_topic(diversity={"context": ["retail_delivery"]})

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[incomplete_topic],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["status"] == "blocked"
    assert topic["diversity_gate"]["decision"] == "reject"
    assert any("incomplete diversity" in reason for reason in topic["block_reasons"])


def test_author_topic_ignores_blocked_topics_in_diversity_comparison(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")
    blocked_history = recent_topic(
        id="topic_old_blocked",
        status="blocked",
        diversity={"context": ["unknown"]},
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[blocked_history, recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "created"
    assert topic["status"] == "drafted"
    assert "topic_old_blocked" not in topic["diversity_gate"]["closest_topics"]


def test_author_topic_history_accepts_archived_draft_file(tmp_path):
    draft, _, topics_file, _ = make_inputs(tmp_path)
    archived = tmp_path / "content" / "arquived" / "old-post.md"
    archived.parent.mkdir(parents=True)
    archived.write_text("Old archived post.\n", encoding="utf-8")
    history = {
        "topics": [
            {
                "id": "topic_archived_01",
                "origin": "author_material",
                "status": "archived",
                "draft_file": "content/arquived/old-post.md",
                "diversity": {
                    "context": ["old_context"],
                    "mechanism": ["old_mechanism"],
                    "actor": ["old_actor"],
                    "change_type": ["old_change"],
                },
            }
        ]
    }
    topics_file.write_text(yaml.safe_dump(history, allow_unicode=True), encoding="utf-8")

    result = create_author_topic(
        request_for("content/drafts/author-source.md", "research/briefs/evidence.md"),
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=[recent_topic()],
        conversion_date=date(2026, 10, 30),
    )

    assert result["result"] == "created"
    assert draft.is_file()


def test_author_topic_diversity_uses_topics_in_nested_archive_history(tmp_path):
    draft, brief, topics_file, _ = make_inputs(tmp_path)
    archive = tmp_path / "research" / "topics" / "archive" / "topics_2026-10-20.yaml"
    archive.parent.mkdir(parents=True, exist_ok=True)
    archived_topic = recent_topic(
        id="topic_archived_close",
        status="archived",
        diversity={
            "context": ["emergency_election_operations"],
            "mechanism": ["decision_latency_execution_window"],
            "actor": ["operational_decision_owner"],
            "change_type": ["late_emergency_order"],
        },
    )
    archive.write_text(yaml.safe_dump({"topics": [archived_topic]}), encoding="utf-8")
    request = request_for("content/drafts/author-source.md", "research/briefs/evidence.md")

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=_load_recent_topics(tmp_path / "research" / "topics"),
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert topic["diversity_gate"]["distance"] == 0
    assert topic["diversity_gate"]["closest_topics"] == ["topic_archived_close"]
    assert draft.read_text(encoding="utf-8") == "Texto autoral original.\n"
    assert brief.read_text(encoding="utf-8").startswith("Registro de evidências")


def test_author_topic_novelty_can_compare_against_archived_topic(tmp_path):
    _, _, topics_file, _ = make_inputs(tmp_path)
    archive = tmp_path / "research" / "topics" / "archive" / "topics_2026-10-20.yaml"
    archive.parent.mkdir(parents=True, exist_ok=True)
    archived_topic = recent_topic(
        id="topic_archived_01",
        status="archived",
        title="Operação de entrega no mesmo dia",
        possible_thesis="Entrega no mesmo dia depende de estoque perto do cliente.",
    )
    archive.write_text(yaml.safe_dump({"topics": [archived_topic]}), encoding="utf-8")
    request = request_for(
        "content/drafts/author-source.md",
        "research/briefs/evidence.md",
        novelty={
            "verdict": "revisited",
            "vs_published": ["topic_archived_01"],
            "delta": (
                "Um novo caso documenta interrupção de automação em armazém após "
                "migração de fornecedor, com uma via de falha distinta para a operação."
            ),
        },
    )

    result = create_author_topic(
        request,
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=_load_recent_topics(tmp_path / "research" / "topics"),
        conversion_date=date(2026, 10, 30),
    )

    assert result["result"] == "created"
    assert yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]["status"] == "drafted"


def test_author_topic_blocks_unresolved_history_without_modifying_artifacts(tmp_path):
    draft, brief, topics_file, _ = make_inputs(tmp_path)
    original_draft = draft.read_bytes()
    original_brief = brief.read_bytes()
    archive = tmp_path / "research" / "topics" / "archive"
    archive.mkdir(parents=True)
    (archive / "topics_first.yaml").write_text(
        yaml.safe_dump({"topics": [{"id": "topic_conflict", "status": "archived", "title": "First"}]}),
        encoding="utf-8",
    )
    (archive / "topics_second.yaml").write_text(
        yaml.safe_dump({"topics": [{"id": "topic_conflict", "status": "published", "title": "Second"}]}),
        encoding="utf-8",
    )

    result = create_author_topic(
        request_for("content/drafts/author-source.md", "research/briefs/evidence.md"),
        root=tmp_path,
        topics_file=topics_file,
        recent_topics=_load_recent_topics(tmp_path / "research" / "topics"),
        conversion_date=date(2026, 10, 30),
    )

    topic = yaml.safe_load(topics_file.read_text(encoding="utf-8"))["topics"][0]
    assert result["result"] == "blocked"
    assert any("conflicting_archived_records" in reason for reason in topic["block_reasons"])
    assert draft.read_bytes() == original_draft
    assert brief.read_bytes() == original_brief
