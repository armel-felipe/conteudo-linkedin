import html
import re
from pathlib import Path
from datetime import date

import pytest

from author_topic import create_author_topic
from scripts.conteudo_os_data import (
    DashboardInputError,
    collect_dashboard_data,
)
from scripts.generate_conteudo_os import build_conteudo_os_html, generate_dashboard


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def dashboard_root(tmp_path):
    root = tmp_path / "repo with spaces"
    _write(
        root / "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- {id: candidate_1, title: Candidate, status: candidate, pillars: [ia_aplicada], signals: [s1]}\n"
        "- {id: ready_1, title: Ready, status: ready_for_research, signals: [s1]}\n"
        "- {id: researched_1, title: Researched, status: researched, signals: [s2]}\n"
        "- {id: drafted_1, title: Drafted, status: drafted, signals: []}\n"
        "- {id: draft_missing_1, title: Draft missing, status: drafted, signals: []}\n"
        "- {id: blocked_1, title: Blocked, status: blocked, signals: []}\n"
        "- {id: duplicate_1, title: Duplicate, status: duplicate, signals: []}\n"
        "- {id: revisited_1, title: Revisited ready, status: ready_for_research, novelty: {verdict: revisited, vs_published: [topic_old], delta: substantive}, signals: []}\n"
        "- {id: approved_1, title: Approved, status: approved, signals: []}\n"
        "- {id: published_1, title: Published, status: published, signals: []}\n"
        "- {id: archived_1, title: Archived, status: archived, signals: []}\n",
    )
    _write(
        root / "research/topics/topics_2026-12-02.yaml",
        "topics:\n"
        "- id: author_1\n  title: Author\n  status: drafted\n  origin: author_material\n  signals: []\n",
    )
    _write(
        root / "research/signals/signals_2026-12-01.yaml",
        "signals:\n- {id: s1, title: Attached signal, topic_id: candidate_1, source: {publisher: Example, url: https://example.com}}\n"
        "- {id: s2, title: Researched signal}\n"
        "- {id: s3, title: Unattached signal, status: discovered}\n"
        "- {id: s5, title: Unassigned clustered signal, status: clustered}\n",
    )
    _write(
        root / "research/signals/signals_2026-12-02 with spaces.yaml",
        "signals:\n- {id: s4, title: Signal from spaced filename, status: discovered}\n",
    )
    _write(
        root / "research/signals/archive/signals_old.yaml",
        "signals:\n- {id: old_signal, title: Archived signal}\n",
    )
    _write(root / "research/briefs/drafted_1.md", "brief")
    _write(root / "research/briefs/author_1.md", "brief")
    _write(root / "content/drafts/drafted_1.md", "draft")
    _write(root / "content/drafts/author_1.md", "draft")
    _write(root / "content/backlog.md", "backlog")
    return root


def test_collects_active_topics_signals_and_artifact_associations(dashboard_root):
    data = collect_dashboard_data(dashboard_root)

    assert {t.raw["id"] for t in data.topics} == {
        "candidate_1", "ready_1", "researched_1", "drafted_1", "draft_missing_1", "blocked_1",
        "duplicate_1", "revisited_1", "approved_1", "published_1", "archived_1", "author_1",
    }
    assert set(data.all_signals) == {"s1", "s2", "s3", "s4", "s5"}
    assert {s.raw["id"] for s in data.unassigned_signals} == {"s3", "s4"}
    by_id = {topic.raw["id"]: topic for topic in data.topics}
    assert [signal.raw["id"] for signal in by_id["candidate_1"].signals] == ["s1"]
    assert by_id["candidate_1"].brief_file is None
    assert by_id["researched_1"].brief_file is None
    assert "brief" in " ".join(by_id["researched_1"].artifact_issues).lower()
    assert by_id["drafted_1"].draft_file.name == "drafted_1.md"
    assert "draft" in " ".join(by_id["draft_missing_1"].artifact_issues).lower()
    assert by_id["author_1"].raw["origin"] == "author_material"
    assert all("archive" not in str(path) for path in data.source_files.values())
    assert " " in str(dashboard_root)


def test_malformed_topic_yaml_reports_path_without_touching_dashboard(tmp_path):
    root = tmp_path / "repo"
    path = _write(root / "research/topics/topics_bad.yaml", "topics: [\n")

    with pytest.raises(DashboardInputError, match="topics_bad.yaml"):
        collect_dashboard_data(root)


def test_duplicate_topic_ids_report_both_source_paths(tmp_path):
    root = tmp_path / "repo"
    first = _write(root / "research/topics/topics_2026-12-01.yaml", "topics: [{id: same, status: candidate}]\n")
    second = _write(root / "research/topics/topics_2026-12-02.yaml", "topics: [{id: same, status: drafted}]\n")

    with pytest.raises(DashboardInputError) as error:
        collect_dashboard_data(root)
    assert "same" in str(error.value)
    assert str(first) in str(error.value)
    assert str(second) in str(error.value)


def test_invalid_topic_document_shape_is_rejected(tmp_path):
    root = tmp_path / "repo"
    _write(root / "research/topics/topics_bad.yaml", "topics: nope\n")

    with pytest.raises(DashboardInputError, match="topics_bad.yaml"):
        collect_dashboard_data(root)


def test_dashboard_groups_active_topics_and_renders_local_controls(dashboard_root):
    page = build_conteudo_os_html(collect_dashboard_data(dashboard_root), dashboard_root)

    for status in ("candidate", "ready_for_research", "researched", "drafted"):
        assert f'data-status="{status}"' in page
    for excluded in ("Blocked", "Duplicate", "Approved", "Published", "Archived"):
        assert excluded not in page
    assert 'id="revisited_1"' in page
    assert "Unattached signal" in page
    assert "Signal from spaced filename" in page
    assert "signals_2026-12-02 with spaces.yaml" in page
    assert "Diversity" not in page
    assert "Gate de diversidade" in page or "diversidade" in page.lower()
    assert "Brief esperado ausente" in page
    assert "Draft esperado ausente" in page
    assert "searchInput" in page
    assert "statusFilter" in page
    assert "pillarFilter" in page
    assert "s2" in page and "Researched signal" in page
    assert "topic_drafted_1" not in page
    assert 'data-open-path="research/signals/signals_2026-12-01.yaml"' in page
    assert 'data-open-path="research/briefs/drafted_1.md"' in page
    assert 'data-open-path="content/drafts/drafted_1.md"' in page
    assert 'data-open-path="content/backlog.md"' in page
    assert 'aria-label="Copiar ID drafted_1"' in page
    assert 'data-copy-id="drafted_1"' in page
    assert '<a href="https://example.com" target="_blank" rel="noopener">Example</a>' in page
    assert "navigator.clipboard.writeText" in page
    assert "execCommand('copy')" in page
    assert "finally{field.remove();button.focus();}" in page
    assert "file://" not in page


def test_dashboard_local_artifact_actions_post_to_same_origin(dashboard_root):
    page = build_conteudo_os_html(
        collect_dashboard_data(dashboard_root), dashboard_root
    )

    anchor_tags = re.findall(r"<a\b[^>]*>", page)
    local_anchor_tags = [
        tag
        for tag in anchor_tags
        if not re.search(r'href=["\']https?://', tag)
    ]
    open_buttons = re.findall(
        r'<button\b[^>]*class="artifact-open-button"[^>]*>', page
    )

    assert open_buttons
    assert local_anchor_tags == []
    assert all("data-open-path=" in tag for tag in open_buttons)
    assert 'data-open-path="content/backlog.md"' in page
    assert 'data-open-path="research/signals/signals_2026-12-02 with spaces.yaml"' in page
    assert "fetch('/api/open'" in page


def test_dashboard_unassigned_signals_use_open_buttons(dashboard_root):
    page = build_conteudo_os_html(
        collect_dashboard_data(dashboard_root), dashboard_root
    )

    assert (
        '<button type="button" class="artifact-open-button" '
        'data-open-path="research/signals/signals_2026-12-01.yaml">'
        "signals yaml</button>"
    ) in page
    assert "Unattached signal" in page
    assert 'href="../signals/signals_2026-12-01.yaml"' not in page


def test_dashboard_open_action_has_accessible_pending_success_and_error_states(
    dashboard_root,
):
    page = build_conteudo_os_html(
        collect_dashboard_data(dashboard_root), dashboard_root
    )

    assert 'role="status" aria-live="polite"' in page
    assert "Abrindo no Orca…" in page
    assert "Solicitação de abertura enviada ao Orca." in page
    assert "Abrindo no aplicativo padrão…" in page
    assert "Solicitação de abertura enviada ao aplicativo padrão." in page
    assert "navigator.userAgent.includes('Electron/')" in page
    assert "if(location.protocol==='file:')" in page
    assert "location.replace('http://127.0.0.1:8766/')" in page
    assert "Abra o painel em http://127.0.0.1:8766/" in page
    assert 'aria-label="Fechar notificação"' in page


def test_action_notice_is_mounted_and_keyboard_dismissible(dashboard_root):
    page = build_conteudo_os_html(
        collect_dashboard_data(dashboard_root), dashboard_root
    )
    notice = re.search(r"<span\b[^>]*id=\"actionNoticeText\"[^>]*>", page)
    dismiss = re.search(r"<button\b[^>]*id=\"actionNoticeDismiss\"[^>]*>", page)

    assert notice is not None
    assert 'role="status"' in notice.group(0)
    assert 'aria-live="polite"' in notice.group(0)
    assert dismiss is not None
    assert 'aria-label="Fechar notificação"' in dismiss.group(0)


def test_out_of_repo_default_draft_symlink_is_not_rendered_as_a_link(
    dashboard_root, tmp_path
):
    outside = tmp_path / "outside-draft.md"
    outside.write_text("draft", encoding="utf-8")
    draft = dashboard_root / "content/drafts/drafted_1.md"
    draft.unlink()
    draft.symlink_to(outside)

    page = build_conteudo_os_html(collect_dashboard_data(dashboard_root), dashboard_root)

    assert "draft indisponível" in page
    assert outside.name not in page


def test_out_of_repo_topic_yaml_symlink_is_rendered_without_a_link(
    dashboard_root, tmp_path
):
    outside = tmp_path / "outside-topics.yaml"
    outside.write_text(
        "topics:\n- {id: outside_topic, title: Outside, status: candidate, signals: []}\n",
        encoding="utf-8",
    )
    topic_file = dashboard_root / "research/topics/topics_2026-12-03.yaml"
    topic_file.symlink_to(outside)

    page = build_conteudo_os_html(collect_dashboard_data(dashboard_root), dashboard_root)

    assert "topics yaml indisponível" in page
    assert 'href="topics_2026-12-03.yaml"' not in page
    assert outside.name not in page


def test_out_of_repo_unassigned_signal_symlink_is_rendered_without_a_link(
    dashboard_root, tmp_path
):
    outside = tmp_path / "outside-signals.yaml"
    outside.write_text(
        "signals:\n- {id: s4, title: Signal from outside, status: discovered}\n",
        encoding="utf-8",
    )
    signal_file = dashboard_root / "research/signals/signals_2026-12-02 with spaces.yaml"
    signal_file.unlink()
    signal_file.symlink_to(outside)

    page = build_conteudo_os_html(collect_dashboard_data(dashboard_root), dashboard_root)

    assert "signals yaml indisponível" in page
    assert outside.name not in page


def test_out_of_repo_backlog_symlink_is_not_rendered_as_a_link(dashboard_root, tmp_path):
    outside = tmp_path / "outside-backlog.md"
    outside.write_text("backlog", encoding="utf-8")
    backlog = dashboard_root / "content/backlog.md"
    backlog.parent.mkdir(parents=True, exist_ok=True)
    backlog.unlink()
    backlog.symlink_to(outside)
    data = collect_dashboard_data(dashboard_root)

    page = build_conteudo_os_html(data, dashboard_root)

    assert "content/backlog.md indisponível" in page
    assert 'href="../../content/backlog.md"' not in page
    assert outside.name not in page


def test_missing_backlog_is_rendered_without_a_link(dashboard_root):
    (dashboard_root / "content/backlog.md").unlink()

    page = build_conteudo_os_html(collect_dashboard_data(dashboard_root), dashboard_root)

    assert "content/backlog.md indisponível" in page
    assert 'href="../../content/backlog.md"' not in page


def test_generation_preserves_previous_panel_when_inputs_are_invalid(tmp_path):
    root = tmp_path / "repo with spaces"
    destination = root / "research/topics/conteudo_os.html"
    destination.parent.mkdir(parents=True)
    destination.write_text("last known good", encoding="utf-8")
    _write(root / "research/topics/topics_bad.yaml", "topics: [\n")

    with pytest.raises(DashboardInputError, match="topics_bad.yaml"):
        generate_dashboard(root)
    assert destination.read_text(encoding="utf-8") == "last known good"


def test_generation_replaces_panel_atomically_after_success(dashboard_root):
    output = generate_dashboard(dashboard_root)
    destination = dashboard_root / "research/topics/conteudo_os.html"

    assert output == destination
    assert destination.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert not list(destination.parent.glob(".conteudo_os.*.tmp"))


def test_author_topic_uses_registered_artifact_paths_independent_of_topic_id(tmp_path):
    root = tmp_path / "repo with spaces"
    _write(
        root / "research/topics/topics_2026-12-04.yaml",
        "topics:\n"
        "- id: topic_author_20261204_independent_id\n"
        "  title: Author draft\n"
        "  status: drafted\n"
        "  origin: author_material\n"
        "  signals: []\n"
        "  draft_file: content/drafts/rascunho-final-do-autor.md\n"
        "  evidence_brief: research/briefs/evidencias-do-autor.md\n"
        "- id: topic_author_20261204_alias\n"
        "  title: Author alias\n"
        "  status: drafted\n"
        "  origin: author_material\n"
        "  signals: []\n"
        "  draft_file: content/drafts/outro-rascunho.md\n"
        "  evidence_brief_path: research/briefs/outras-evidencias.md\n",
    )
    draft = _write(root / "content/drafts/rascunho-final-do-autor.md", "draft")
    brief = _write(root / "research/briefs/evidencias-do-autor.md", "brief")
    alias_draft = _write(root / "content/drafts/outro-rascunho.md", "draft")
    alias_brief = _write(root / "research/briefs/outras-evidencias.md", "brief")

    data = collect_dashboard_data(root)
    by_id = {topic.raw["id"]: topic for topic in data.topics}

    assert by_id["topic_author_20261204_independent_id"].draft_file == draft.resolve()
    assert by_id["topic_author_20261204_independent_id"].brief_file == brief.resolve()
    assert by_id["topic_author_20261204_alias"].draft_file == alias_draft.resolve()
    assert by_id["topic_author_20261204_alias"].brief_file == alias_brief.resolve()


def test_signal_reaction_author_topic_links_its_signal_in_dashboard(dashboard_root):
    _write(dashboard_root / "content/drafts/signal-reaction.md", "draft")
    _write(dashboard_root / "research/briefs/signal-reaction.md", "brief")
    topics_file = dashboard_root / "research/topics/topics_2026-12-17.yaml"
    result = create_author_topic(
        {
            "explicit_conversion": True,
            "source_signal_id": "s3",
            "draft_file": "content/drafts/signal-reaction.md",
            "evidence_brief_path": "research/briefs/signal-reaction.md",
            "title": "Reaction to one signal",
            "pillars": ["lideranca_operacoes"],
            "central_question": "What does this signal change?",
            "possible_thesis": "One signal can motivate an author-led reaction.",
            "author_connection": "medium",
            "novelty": {
                "verdict": "new",
                "vs_published": [],
                "new_case": "A new signal selected by the author.",
            },
            "diversity": {
                "context": ["operations_leadership"],
                "mechanism": ["signal_led_author_reaction"],
                "actor": ["author_and_operations_leaders"],
                "change_type": ["author_led_response"],
            },
        },
        root=dashboard_root,
        topics_file=topics_file,
        recent_topics=[
            {
                "id": "published_older_topic",
                "status": "published",
                "diversity": {
                    "context": ["food_delivery"],
                    "mechanism": ["marketplace_density"],
                    "actor": ["restaurants"],
                    "change_type": ["platform_expansion"],
                },
            }
        ],
        conversion_date=date(2026, 12, 17),
        minimum_distance=0,
    )

    data = collect_dashboard_data(dashboard_root)
    topic = next(item for item in data.topics if item.raw["id"] == result["topic_id"])
    html = build_conteudo_os_html(data, dashboard_root)

    assert result["result"] == "created"
    assert topic.raw["signals"] == ["s3"]
    assert [signal.raw["id"] for signal in topic.signals] == ["s3"]
    assert "s3" not in {signal.raw["id"] for signal in data.unassigned_signals}
    assert "Reaction to one signal" in html
