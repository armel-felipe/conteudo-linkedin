from pathlib import Path


CONTRACT = Path("docs/browser-route-contract.md")


def contract_text():
    return CONTRACT.read_text(encoding="utf-8")


def test_contract_declares_exact_route_sequence():
    text = contract_text()
    assert "orca_browser → browser_native → agent_desktop → playwright_mcp → stop" in text


def test_contract_names_normative_routes_and_safe_stop():
    text = contract_text()
    for phrase in (
        "orca_browser",
        "agent_desktop",
        "playwright_mcp",
        "playwright",
        "accessibility_tree",
        "image-analyzer",
        "auth_required",
        "ambiguous_mutation",
        "fail-closed",
        "nunca abrir novo composer",
    ):
        assert phrase in text


def test_fallback_is_allowed_only_before_confirmed_mutation():
    text = contract_text()
    assert "antes do envio" in text
    assert "dispatched: false" in text
    assert "mayHaveChangedState: false" in text
    assert "não como autorização para repetir" in text


def test_ambiguous_mutation_requires_state_verification_and_fail_closed():
    text = contract_text()
    normalized = " ".join(text.split())
    assert "ambiguous_mutation" in text
    assert "após o envio, verificar o estado no navegador" in text
    assert "interromper novas ações e não presumir sucesso" in normalized
    assert "aplicar `fail_closed`" in text


def test_orca_auth_wall_stops_in_the_same_session_without_route_hopping():
    text = contract_text()
    normalized = " ".join(text.split())
    assert "Um `auth_required` no Orca pede login manual na própria sessão Orca" in normalized
    assert "não trocar de perfil como fallback" in normalized
    assert "mutação ambígua" in text


def test_orca_route_uses_expected_account_without_reconfirmation_on_match():
    text = " ".join(contract_text().split())
    account_gate = text[text.index("### Gate da conta LinkedIn") : text.index("- `orca_browser`")]
    orca_section = text[text.index("- `orca_browser`") : text.index("- `browser_native`")]
    assert "LINKEDIN_EXPECTED_ACCOUNT" in account_gate
    assert "prossiga sem pedir confirmação ao autor" in account_gate
    assert "aplica o gate da conta LinkedIn acima" in orca_section


def test_wrong_or_unreadable_account_stops_without_switching_profiles():
    text = " ".join(contract_text().split())
    assert "Se divergir, a variável estiver ausente/vazia" in text
    assert "a conta não puder ser identificada, pare antes da mutação" in text
    assert "não tentar outra conta ou perfil" in text


def test_contract_requires_effective_route_and_state_records():
    text = contract_text()
    assert "rota efetiva" in text
    assert "verificação do estado" in text


def test_contract_persists_timestamp_only_after_scheduled_list_confirmation():
    text = contract_text()
    persistence_index = text.index("persistência local")
    scheduled_list_index = text.index("scheduled_list_confirmed")
    timestamp_registered_index = text.index("timestamp_registered")
    assert scheduled_list_index < timestamp_registered_index < persistence_index


def test_contract_rejects_new_composer_and_duplicate_mutation():
    text = contract_text()
    mutation_section = text[text.index("## Publicar") : text.index("## Registro mínimo")]
    assert "nunca abrir novo composer" in mutation_section
    assert "não criar uma duplicata" in mutation_section


def test_contract_separates_read_and_mutation_rules():
    text = contract_text()
    read_section = text[text.index("## Leitura e inspeção") : text.index("## Publicar")]
    mutation_section = text[text.index("## Publicar") : text.index("## Registro mínimo")]
    assert "playwright" in read_section
    assert "browser_native" in read_section
    assert "orca_browser" in read_section
    assert "playwright_mcp" in read_section
    assert "image-analyzer" in read_section
    assert "confirmar o alvo" in mutation_section
    assert "após o envio, verificar o estado" in mutation_section
