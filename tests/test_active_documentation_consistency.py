from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]

ACTIVE_DOCS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    ROOT / "mapa.md",
    ROOT / "docs" / "roadmap.md",
    ROOT / "docs" / "browser-route-contract.md",
    ROOT / "docs" / "fluxo-operacao.md",
    ROOT / ".agents" / "skills" / "qa-draft" / "SKILL.md",
    ROOT / ".agents" / "skills" / "publicar-linkedin" / "SKILL.md",
    ROOT / ".agents" / "skills" / "orquestrador-runtime" / "SKILL.md",
]

CURRENT_HUMANIZATION_DOCS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    ROOT / "mapa.md",
    ROOT / "docs" / "fluxo-operacao.md",
    ROOT / "docs" / "guia-escrita.md",
    ROOT / "docs" / "schemas" / "editorial-run.yaml",
    ROOT / ".agents" / "skills" / "run-editorial-batch" / "SKILL.md",
    ROOT / ".agents" / "skills" / "write-post" / "SKILL.md",
    ROOT / ".agents" / "skills" / "develop-author-material" / "SKILL.md",
    ROOT / ".agents" / "skills" / "li-human-pt" / "SKILL.md",
    ROOT / ".agents" / "agents" / "li-human-pt-executor" / "AGENT.md",
    ROOT / ".agents" / "agents" / "li-human-pt-revisor" / "AGENT.md",
]

HUMANIZATION_INSTRUCTION_DOCS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    ROOT / "mapa.md",
    ROOT / "docs" / "fluxo-operacao.md",
    ROOT / "docs" / "guia-escrita.md",
    ROOT / ".agents" / "skills" / "run-editorial-batch" / "SKILL.md",
    ROOT / ".agents" / "skills" / "write-post" / "SKILL.md",
    ROOT / ".agents" / "skills" / "develop-author-material" / "SKILL.md",
    ROOT / ".agents" / "skills" / "li-human-pt" / "SKILL.md",
    ROOT / ".agents" / "agents" / "li-human-pt-revisor" / "AGENT.md",
]


@pytest.mark.parametrize("path", CURRENT_HUMANIZATION_DOCS)
def test_active_humanization_docs_use_single_current_gate(path):
    text = path.read_text(encoding="utf-8").lower()

    assert "escrita-humana" not in text, path
    assert "humanize_pass_2" not in text, path
    assert "humanize_review_" not in text, path
    assert "humanize_review_2" not in text, path
    assert "duas passagens" not in text, path


@pytest.mark.parametrize(
    "path",
    HUMANIZATION_INSTRUCTION_DOCS,
)
def test_active_humanization_contract_documents_three_cycle_ten_gate(path):
    text = path.read_text(encoding="utf-8").lower()

    assert "li-human-pt" in text, path
    assert "humanize_gauntlet" in text, path
    assert "10/10" in text or "10 em 10" in text, path
    assert "três" in text or "3 " in text or "3-" in text, path


@pytest.mark.parametrize(
    "path",
    [ROOT / "AGENTS.md", ROOT / "README.md", ROOT / ".agents" / "skills" / "run-editorial-batch" / "SKILL.md"],
)
def test_humanization_docs_preserve_human_qa_boundary(path):
    text = path.read_text(encoding="utf-8").lower()

    assert "drafted" in text, path
    assert "qa" in text and ("humano" in text or "humana" in text), path


@pytest.mark.parametrize("path", ACTIVE_DOCS)
def test_active_docs_do_not_route_publication_through_approved_folder(path):
    text = path.read_text(encoding="utf-8")
    forbidden = (
        "publica content/approved/",
        "publicar fora de approved/",
        "somente de content/approved/",
        "publicar conteúdo fora de content/approved/",
    )
    assert not any(fragment in text for fragment in forbidden), path


@pytest.mark.parametrize("path", ACTIVE_DOCS)
def test_active_docs_keep_approval_separate_from_browser_mutation(path):
    text = path.read_text(encoding="utf-8").lower()
    forbidden = (
        "aprovar é a decisão de agendar",
        "aprovar (= decidir agendar)",
        "aprovar é decisão exclusiva do humano e dispara",
        "aprovação ... dispara o agendamento",
    )
    assert not any(fragment in text for fragment in forbidden), path


def test_active_browser_contract_names_visual_first_route_and_read_only_fallback():
    text = (ROOT / "docs" / "browser-route-contract.md").read_text(encoding="utf-8").lower()
    assert "cua embedded browser" in text
    assert "browser_native" in text
    assert "read-only" in text


def test_topic_yaml_files_are_parseable():
    topic_files = sorted((ROOT / "research" / "topics").glob("topics_*.yaml"))
    assert topic_files
    for path in topic_files:
        with path.open(encoding="utf-8") as handle:
            assert yaml.safe_load(handle) is not None, path
