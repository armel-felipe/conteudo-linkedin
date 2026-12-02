from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_canonical_flow_requires_five_topics_that_pass_both_gates():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    cluster = (ROOT / ".agents/skills/cluster-signals/SKILL.md").read_text(encoding="utf-8").lower()
    scoring = (ROOT / ".agents/skills/score-opportunities/SKILL.md").read_text(encoding="utf-8").lower()
    batch = (ROOT / ".agents/skills/run-editorial-batch/SKILL.md").read_text(encoding="utf-8").lower()

    for document in (agents, cluster, scoring):
        assert "cinco" in document or "5 topics" in document
        assert "diversidade" in document
        assert "novidade" in document
        assert "rejeitad" in document or "reprovad" in document
        assert "não" in document and ("relax" in document or "afroux" in document)

    assert "aprovados pelos dois filtros" in agents
    assert "não substituir" in batch or "não substitua" in batch
    assert "um draft por topic" in batch or "um post por topic" in batch
