from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_food_delivery_front_has_expected_identity_and_priority():
    config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    fronts = config["frentes"]

    assert fronts["food_delivery"]["name"] == "Food delivery e plataformas"
    assert fronts["food_delivery"]["priority"] == 9
    assert "logistica_last_mile_cx" in fronts


def test_food_delivery_front_covers_brazilian_operators_and_global_benchmarks():
    config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    front = config["frentes"]["food_delivery"]
    keywords = " ".join(front["keywords"]).casefold()

    for company in ("ifood", "99food", "keeta", "rappi"):
        assert company in keywords
    for benchmark in ("doordash", "meituan", "grab", "deliveroo"):
        assert benchmark in keywords


def test_food_delivery_questions_follow_news_to_contextualized_commentary():
    config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    front = config["frentes"]["food_delivery"]
    questions = front["research_questions"]
    combined = " ".join(questions).casefold()

    assert len(questions) >= 5
    assert "evidência" in combined
    assert "alavanca" in combined and "mecanismo" in combined
    assert "benchmark global" in combined
    assert "brasil" in combined and "comentário" in combined
    assert len(front["exploratory_questions"]) >= 4
    assert all(question.endswith("?") for question in front["exploratory_questions"])


def test_discovery_and_research_contracts_apply_food_delivery_lens():
    discovery = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8")
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "Para cada frente que definir `research_questions`" in discovery
    assert "registrar benchmarks globais como comparação separada" in discovery
    assert "exigir evidência para o acontecimento brasileiro" in discovery
    assert "fato reportado, interpretação da fonte e hipótese de análise" in discovery
    assert "food_delivery_analysis:" in discovery
    assert "reported_fact:" in discovery
    assert "source_interpretation:" in discovery
    assert "analysis_hypothesis:" in discovery
    assert "comparar citando contexto, resultados e limitações" in research
    assert "não podem preencher lacunas de evidência do caso brasileiro" in research
    assert "explicitar o que é e não é comparável ao Brasil" in research
    assert "seis frentes" in readme
