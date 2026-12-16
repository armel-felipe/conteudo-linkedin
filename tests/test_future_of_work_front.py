from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_future_of_work_front_has_identity_and_matching_author_mapping():
    fronts_config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    authors_config = yaml.safe_load((ROOT / "config/authors.yaml").read_text(encoding="utf-8"))

    front = fronts_config["frentes"]["futuro_do_trabalho"]
    assert front["name"] == "Futuro do trabalho"
    assert front["priority"] == 8
    assert "futuro_do_trabalho" in authors_config["authors"]
    assert authors_config["authors"]["futuro_do_trabalho"] == [
        {"name": "", "linkedin": "", "notes": ""}
    ]


def test_future_of_work_front_covers_employment_skills_hiring_and_work_design():
    config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    front = config["frentes"]["futuro_do_trabalho"]
    keywords = " ".join(front["keywords"]).casefold()

    for term in ("employment", "skills", "hiring", "work design"):
        assert term in keywords


def test_future_of_work_front_questions_cover_forecasts_and_are_exploratory():
    config = yaml.safe_load((ROOT / "config/frentes.yaml").read_text(encoding="utf-8"))
    front = config["frentes"]["futuro_do_trabalho"]
    research_questions = " ".join(front["research_questions"]).casefold()
    exploratory_questions = front["exploratory_questions"]

    assert len(front["research_questions"]) >= 5
    assert "projetadas" in research_questions
    assert "observadas" in research_questions
    assert len(exploratory_questions) >= 4
    assert all(question.endswith("?") for question in exploratory_questions)
