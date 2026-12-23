from pathlib import Path


def test_expected_account_example_value_is_readable():
    lines = [
        line.strip()
        for line in Path(".env.example").read_text(encoding="utf-8").splitlines()
        if line.startswith("LINKEDIN_EXPECTED_ACCOUNT=")
    ]

    assert lines == ['LINKEDIN_EXPECTED_ACCOUNT="Felipe Armel Dias da Silva"']


def test_account_gate_uses_exact_match_and_disallows_account_switching():
    project_contract = " ".join(Path("AGENTS.md").read_text(encoding="utf-8").split())
    browser_contract = " ".join(
        Path("docs/browser-route-contract.md").read_text(encoding="utf-8").split()
    )
    publishing_skill = " ".join(
        Path(".agents/skills/publicar-linkedin/SKILL.md")
        .read_text(encoding="utf-8")
        .split()
    )

    for contract in (project_contract, browser_contract, publishing_skill):
        assert "igualdade exata" in contract
        assert "removendo apenas rótulos de interface como “Eu”" in contract

    assert "Nunca troque de conta ou perfil para contornar uma divergência" in project_contract


def test_manual_login_reapplies_account_gate_without_author_confirmation_on_match():
    text = " ".join(
        Path(".agents/skills/publicar-linkedin/SKILL.md")
        .read_text(encoding="utf-8")
        .split()
    )

    assert "Após qualquer login manual" in text
    assert "reaplique o gate da conta" in text
    assert "sem pedir confirmação ao autor" in text
    assert "peça intervenção humana" in text
