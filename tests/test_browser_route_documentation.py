from pathlib import Path

FILES = (
    Path(".agents/skills/publicar-linkedin/SKILL.md"),
    Path("README.md"),
    Path("mapa.md"),
    Path("docs/browser-route-contract.md"),
    Path("docs/fluxo-operacao.md"),
    Path("docs/roadmap.md"),
)

ROUTE_FILES = (
    Path(".agents/skills/publicar-linkedin/SKILL.md"),
    Path("docs/browser-route-contract.md"),
)


def test_current_browser_docs_use_visual_route_before_playwright():
    for path in FILES:
        text = path.read_text()
        lowered = text.lower()
        assert "browser_native" in text, path
        normalized = " ".join(text.replace("`", "").split())
        assert "orca_browser → browser_native → agent_desktop → playwright_mcp → stop" in normalized, path
        assert "image-analyzer" in text, path
        assert "registr" in lowered, path
        assert "motivo" in lowered or "raz" in lowered, path
        assert "fail-closed" in lowered, path


def test_route_files_name_real_embedded_browser():
    for path in ROUTE_FILES:
        text = path.read_text()
        assert "navegador embutido" in text, path
        assert "orca_browser" in text, path
        assert "read-only" in text, path


def test_orca_browser_precedes_agent_embedded_browser_and_keeps_existing_fallbacks():
    text = Path("docs/browser-route-contract.md").read_text(encoding="utf-8")
    order = "orca_browser → browser_native → agent_desktop → playwright_mcp → stop"
    assert order in text
    assert "Orca CLI" in text
    assert "browser_native" in text
    assert "antes do envio" in text
    assert "ambiguous_mutation" in text


def test_visual_fallback_is_not_a_control_route():
    for path in FILES:
        text = path.read_text().lower()
        assert "primeira" in text or "obrigat" in text, path
        assert "evidência" in text or "evidencia" in text, path


def test_editorial_batch_cannot_publish_or_schedule():
    text = "\n".join(path.read_text() for path in FILES)
    assert "run-editorial-batch" in text
    assert "não publica" in text
    assert "não" in text
    assert "agenda" in text


def test_active_roadmap_records_completed_scheduling_plan_without_checklist_noise():
    text = Path("docs/roadmap.md").read_text()
    assert "scheduling-restart" in text
    assert "Nenhuma" in text
    assert "executado e encerrado" in text
    assert "- [x]" not in text
    assert "- [~]" not in text
    assert "- [!]" not in text
    assert "Receipt estruturada" not in text


def test_docs_retain_critical_linkedin_safety_rules():
    text = Path(".agents/skills/publicar-linkedin/SKILL.md").read_text()
    assert "Alterar agenda" in text
    assert "Publicações agendadas" in text
    assert "novo composer" in text


def test_linkedin_skill_uses_visual_first_browser_events():
    text = Path(".agents/skills/publicar-linkedin/SKILL.md").read_text()
    assert "browser_attempt" in text
    assert "screenshot" in text
    assert "visual_route" in text
    assert "playwright_attempt" in text
    assert "playwright_mcp_attempt" in text
    assert "mcp_chrome_devtools_attempt" not in text


def test_mutation_docs_define_fail_closed_boundary_as_behavior():
    text = Path("docs/browser-route-contract.md").read_text(encoding="utf-8")
    mutation_section = text[text.index("## Publicar") : text.index("## Registro mínimo")]
    assert "ambiguous_mutation" in mutation_section
    assert "não repetir" in mutation_section
    assert "não avançar" in mutation_section
    assert "não criar uma duplicata" in mutation_section
    assert mutation_section.index("após o envio") < mutation_section.index("ambiguous_mutation")


def test_docs_make_timestamp_gate_exclude_non_mutating_evidence():
    text = Path("docs/browser-route-contract.md").read_text(encoding="utf-8")
    assert "Somente evidência `real_existing_post`" in text
    assert "`real_non_destructive`, `simulated` e `not_run`" in text
    assert "devem ser rejeitados pelo gate" in text
