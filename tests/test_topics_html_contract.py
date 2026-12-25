"""Contrato do painel operacional único e compatibilidade histórica."""

from pathlib import Path
import subprocess

import pytest

from scripts.generate_topics_html import _card

ROOT = Path(__file__).resolve().parents[1]

# Documentos que declaram o contrato do HTML de temas.
CONTRACT_DOCS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    ROOT / "mapa.md",
    ROOT / ".agents" / "skills" / "score-opportunities" / "SKILL.md",
]


@pytest.mark.parametrize("path", CONTRACT_DOCS)
def test_contract_docs_require_singleton_dashboard(path):
    text = path.read_text(encoding="utf-8")
    assert "research/topics/conteudo_os.html" in text, path
    assert "obrigat" in text.lower(), path


def test_score_opportunities_skill_defines_dashboard_output_and_flow():
    text = (ROOT / ".agents" / "skills" / "score-opportunities" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "research/topics/conteudo_os.html" in text
    assert "obrigat" in text.lower()
    assert "generate_conteudo_os.py" in text
    for fragment in ("score", "tese", "pergunta central", "sinais", "links", "origem"):
        assert fragment in text.lower(), fragment


def test_agents_md_places_html_in_block_1_outputs():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    block_1 = text.split("### Bloco 1")[1].split("### Bloco 2")[0]
    assert "research/topics/conteudo_os.html" in block_1
    assert "obrigat" in block_1.lower()


def test_topics_yaml_is_versioned_not_ignored():
    """YAMLs por leva seguem versionados, sem exigir HTML histórico novo."""
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "topics_" not in gitignore
    assert "research/topics" not in gitignore


def test_historical_generator_remains_available():
    text = (ROOT / "scripts" / "generate_topics_html.py").read_text(encoding="utf-8")
    assert "def build_html" in text
    assert "topics_path.with_suffix(\".html\")" in text


def test_historical_cards_keep_plain_id_and_links_by_default():
    card = _card(
        {"id": "historical_1", "title": "Historical card", "status": "candidate"},
        {},
        "topics.yaml",
        ["signals.yaml"],
    )

    assert '<code class="topic-id">historical_1</code>' in card
    assert 'class="copy-id"' not in card
    assert "data-open-path=" not in card
    assert "\n        \n" not in card


def test_historical_card_renders_explicit_null_topic_id_as_empty():
    card = _card(
        {"id": None, "title": "Malformed historical card", "status": "candidate"},
        {},
        "topics.yaml",
        [],
    )

    assert '<code class="topic-id"></code>' in card
    assert 'class="copy-id"' not in card


def test_dashboard_external_sources_and_historical_cards_remain_links():
    topic = {
        "id": "dashboard_1",
        "title": "Dashboard topic",
        "status": "ready_for_research",
        "signals": ["signal_1"],
    }
    signals = {
        "signal_1": {
            "title": "External source",
            "source": {"publisher": "Example", "url": "https://example.com"},
        }
    }
    historical = _card(
        topic,
        signals,
        "topics.yaml",
        ["signals.yaml"],
    )
    dashboard = _card(
        topic,
        signals,
        "topics.yaml",
        ["signals.yaml"],
        open_paths={
            "topics.yaml": "research/topics/topics.yaml",
            "signals.yaml": "research/signals/signals.yaml",
            "content/backlog.md": "content/backlog.md",
        },
    )

    assert '<a href="topics.yaml">topics yaml</a>' in historical
    assert '<a href="signals.yaml">signals yaml</a>' in historical
    assert (
        '<button type="button" class="artifact-open-button" '
        'data-open-path="research/topics/topics.yaml">topics yaml</button>'
    ) in dashboard
    assert '<a href="https://example.com" target="_blank" rel="noopener">Example</a>' in dashboard
    assert '<a href="topics.yaml">' not in dashboard


def test_dashboard_card_does_not_offer_copy_for_null_topic_id():
    card = _card(
        {"id": None, "title": "Malformed dashboard card", "status": "candidate"},
        {},
        "topics.yaml",
        [],
        copy_id_button=True,
        open_paths={},
    )

    assert '<code class="topic-id"></code>' in card
    assert 'class="copy-id"' not in card


def test_html_includes_diversity_summary(tmp_path):
    source = tmp_path / "topics.yaml"
    source.write_text(
        "topics:\n"
        "- id: t1\n"
        "  title: T\n"
        "  status: candidate\n"
        "  pillars: [ia_aplicada]\n"
        "  scores: {total: 80}\n"
        "  diversity:\n"
        "    context: [varejo]\n"
        "    mechanism: [custo]\n"
        "    actor: [gestor]\n"
        "    change_type: [falha]\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["python", "scripts/generate_topics_html.py", str(source)],
        cwd=ROOT,
        check=True,
    )
    html = source.with_suffix(".html").read_text(encoding="utf-8")
    assert "Diversidade da leva" in html
    assert "custo" in html
    assert "contexto" in html.lower()


def test_html_exposes_diversity_gate_decision_and_distance(tmp_path):
    source = tmp_path / "topics.yaml"
    source.write_text(
        "topics:\n"
        "- id: topic_pass\n"
        "  title: Distinct operations topic\n"
        "  status: ready_for_research\n"
        "  pillars: [logistica_last_mile_cx]\n"
        "  scores: {total: 85, distance_from_recent_topics: 8.5}\n"
        "  diversity_score:\n"
        "    distance_from_recent_topics: 8.5\n"
        "    closest_topics: [topic_old]\n"
        "    overlap: [actor]\n"
        "    explanation: Different mechanism and context from the nearest topic.\n"
        "  novelty: {verdict: new}\n"
        "  diversity_gate: {decision: pass, minimum_distance: 7, distance: 8.5}\n"
        "- id: topic_blocked\n"
        "  title: Similar operations topic\n"
        "  status: blocked\n"
        "  pillars: [logistica_last_mile_cx]\n"
        "  scores: {total: 88, distance_from_recent_topics: 5}\n"
        "  novelty: {verdict: new}\n"
        "  diversity_gate:\n"
        "    decision: reject\n"
        "    reason: below_minimum_distance\n"
        "    minimum_distance: 7\n"
        "    distance: 5\n"
        "    closest_topics: [topic_old]\n"
        "    overlap: [context, mechanism]\n"
        "    explanation: Same mechanism and context.\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["python", "scripts/generate_topics_html.py", str(source)],
        cwd=ROOT,
        check=True,
    )
    html = source.with_suffix(".html").read_text(encoding="utf-8")
    assert "Distância:" in html
    assert "8.5/10" in html
    assert "topic_old" in html
    assert "below_minimum_distance" in html
    assert "Same mechanism and context" in html


def test_html_uses_food_delivery_pillar_label(tmp_path):
    source = tmp_path / "food-delivery.yaml"
    source.write_text(
        "topics:\n"
        "- id: t-food\n"
        "  title: Delivery\n"
        "  status: candidate\n"
        "  pillars: [food_delivery]\n"
        "  scores: {total: 80}\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["python", "scripts/generate_topics_html.py", str(source)],
        cwd=ROOT,
        check=True,
    )
    assert "Food delivery e plataformas" in source.with_suffix(".html").read_text(
        encoding="utf-8"
    )
