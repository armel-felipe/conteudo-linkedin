from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def test_narrative_library_is_selected_after_research():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    writer = (ROOT / ".agents/skills/write-post/SKILL.md").read_text(encoding="utf-8").lower()
    for mode in (
        "narrativa de caso",
        "decisão sob pressão",
        "mecanismo operacional",
        "conflito de interesses",
        "número com contexto",
        "antes/depois",
        "tese analítica",
    ):
        assert mode in guide
    assert "depois da pesquisa" in writer
    assert "os quatro batimentos" in guide
    assert "não uma obrigação para todo post" in guide


def test_opening_follows_selected_narrative_architecture():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    section = guide[guide.index("## 5. fio narrativo"):guide.index("## 6. seleção da estrutura narrativa")]

    assert "a abertura segue a arquitetura escolhida" in section
    assert "tese" in section and "regra do autor" in section
    assert "caso" in section and "decisão" in section
    assert "fato ou decisão verificados" in section
    assert "tensão analítica" in section
    assert "a regra do autor abre o post; o caso de mercado entra como prova da regra" not in section


def test_question_is_one_valid_ending_not_a_required_format():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    assert "pergunta final é opcional" in guide
    assert "conclusão" in guide and "implicação" in guide


def test_humanization_preserves_reader_context_and_creativity():
    paths = (
        ROOT / "docs/guia-escrita.md",
        ROOT / ".agents/skills/li-human-pt/SKILL.md",
        ROOT / ".agents/agents/li-human-pt-executor/AGENT.md",
        ROOT / ".agents/agents/li-human-pt-revisor/AGENT.md",
    )
    text = "\n".join(path.read_text(encoding="utf-8").lower() for path in paths)
    required = (
        "qual pesquisa",
        "quando foi feita",
        "o que pretendia avaliar",
        "qual tarefa",
        "contexto",
        "parágrafo",
        "não cortar",
        "criatividade",
        "voz",
        "10/10",
    )
    assert all(phrase in text for phrase in required)


def test_humanization_contract_has_one_application_and_three_review_cycles():
    paths = (
        ROOT / ".agents/skills/li-human-pt/SKILL.md",
        ROOT / ".agents/agents/li-human-pt-executor/AGENT.md",
        ROOT / ".agents/agents/li-human-pt-revisor/AGENT.md",
        ROOT / ".agents/skills/write-post/SKILL.md",
        ROOT / ".agents/skills/develop-author-material/SKILL.md",
    )
    text = "\n".join(path.read_text(encoding="utf-8").lower() for path in paths)

    assert "humanize_gauntlet" in text
    assert "uma única aplicação" in text
    assert "três ciclos" in text
    assert "review_scope: humanization" in text
    assert "required_fix" in text


def test_li_human_pt_approval_threshold_is_total_90_with_existing_floor():
    text = (ROOT / ".agents/skills/li-human-pt/SKILL.md").read_text(
        encoding="utf-8"
    ).lower()
    normalized = " ".join(text.split())

    assert "aprovado: 90 ou mais" in normalized
    assert "nenhuma checagem abaixo de 55" in normalized
    assert "revisar: total >=50 e <90" in normalized
    assert "marcado: total <50" in normalized
    assert "classifique pelo total não arredondado" in normalized
    assert "89,99 continua revisar" in normalized
    assert "não altere o texto, as notas ou os critérios apenas para alcançar 90" in normalized
    assert "as cinco notas e o veredicto são estimativas diagnósticas, não gates" in normalized


def test_discovery_and_research_read_source_policy_and_report_gaps():
    sources = (ROOT / "config/sources.yaml").read_text(encoding="utf-8").lower()
    discover = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8").lower()
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8").lower()
    assert "last30days_sources" in sources
    assert "manual_web_fallback" in sources
    assert "config/sources.yaml" in discover
    assert "fonte indisponível" in discover or "fonte não disponível" in discover
    for field in ("source_class", "language", "region", "sponsored", "independence_group"):
        assert field in discover
    assert "evidência contrária" in research
    assert "idioma" in research and "região" in research
    assert "patrocinad" in research


def test_discovery_plan_has_locale_counter_search_and_unambiguous_numbering():
    discover = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8").lower()
    steps = [line.split(".", 1)[0].strip() for line in discover.splitlines() if line[:1].isdigit() and ". " in line]
    assert len(steps) == len(set(steps))
    assert "idioma" in discover and "locale" in discover
    assert "contraponto" in discover or "evidência contrária" in discover
    assert "queries realmente executadas" in discover
    assert "status de fontes" in discover or "estados" in discover
    assert "categoria manual" in discover and "lacuna" in discover
    assert "--manual-web-available" in discover
    assert "webfetch` isolado" in discover and "não satisfaz" in discover
    assert "requested_sources" in discover and "default" in discover
    assert "lacuna e shortfall" in discover
    assert "research_coverage:" in discover
    assert "runs:" in discover
    for field in (
        "run_id", "as_of", "window_start", "window_end", "primary_language",
        "target_region", "additional_languages", "planned_queries", "executed_queries",
        "language", "region", "purpose", "tool", "providers", "route_status", "provider", "status",
        "no_results", "manual_categories_used", "unavailable_categories", "coverage_gaps",
    ):
        assert field in discover
    assert "routes: [last30days]" not in discover
    assert "provider: last30days" not in discover
    assert "tool: last30days" in discover
    assert "provider: grounding" in discover


def test_research_neutral_plan_precedes_search_and_case_beats_are_conditional():
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8").lower()
    neutral = research.index("pergunta neutra")
    search = research.index("executar `last30days` apenas")
    assert neutral < search
    assert "evidência favorável" in research and "busca desconfirmadora" in research
    assert "## cobertura da pesquisa" in research
    assert "## claim ledger" in research
    for field in (
        "claim_id", "source ids", "source class", "independence group", "idioma/região",
        "sponsored/ownership", "limitations/contradictions",
    ):
        assert field in research
    assert "coverage_gaps" in research
    assert "route_status" in research
    assert "queries planejadas (`planned_queries`)" in research
    assert "queries executadas (`executed_queries`)" in research
    assert "rotas/status (`route_status`)" in research
    assert "| claim_id | claim | status | source ids | source class | independence group | language/region | sponsored/ownership | limitations/contradictions |" in research
    coverage = research[research.index("## cobertura da pesquisa"):research.index("## claim ledger")]
    ledger = research[research.index("## claim ledger"):research.index("## limitações da pesquisa")]
    assert "research/signals/signals_yyyy-mm-dd.yaml" in coverage
    for field in ("manual_categories_used", "unavailable_categories"):
        assert field in coverage
    for section in (coverage, ledger):
        assert "..." not in section
        lines = section.splitlines()
        for index, line in enumerate(lines[:-1]):
            if line.startswith("| ") and any(header in line for header in ("| query |", "| tool |", "| claim_id |")):
                assert re.fullmatch(r"\|\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|", lines[index + 1])
    assert "[preencher" in coverage and "[preencher" in ledger
    assert "jamais ficam" in research
    assert "timeline/registro factual neutro" in research
    assert "não bloquear um post analítico" in research
    assert "quando a arquitetura selecionada exigir" in research
    assert "para cada caso citado" not in research
    assert "completude de caso" not in research


def test_signal_and_brief_templates_are_persistent_and_keep_tool_separate_from_provider():
    discover = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8").lower()
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8").lower()
    assert "research_coverage.runs[]" in discover
    assert "signals:" in discover
    assert "research_coverage:" in discover
    assert "tool: last30days" in discover and "providers: [grounding]" in discover
    assert "| query | tool | providers | language | region | purpose" in research
    assert "| tool | provider | status | category" in research
    assert "`last30days`" in research and "`host_search`" in research
    assert "nunca o nome da ferramenta `last30days`" in research
    assert "claim_id | claim | status | source ids | source class | independence group | language/region | sponsored/ownership | limitations/contradictions" in research


def test_claim_ledger_uses_canonical_claim_statuses_separate_from_route_status():
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8").lower()
    route_status = research[research.index("rotas/status (`route_status`)"):research.index("gaps de cobertura")]
    ledger = research[research.index("## claim ledger"):research.index("## limitações da pesquisa")]
    ledger_example = next(line for line in ledger.splitlines() if line.startswith("| [preencher id da claim]"))

    for status in ("confirmada", "contradita", "não localizada", "incerta"):
        assert status in ledger_example
    for obsolete_status in ("verified", "partial", "contradicted", "unverified"):
        assert obsolete_status not in ledger_example
    assert "partial" in route_status
    assert "não localizada" in ledger and "ausência de resultado" in ledger
    assert "não prova de falsidade" in ledger
    assert "incerta" in ledger and "conflito/ambiguidade" in ledger
    assert "nunca se convertem automaticamente" in research


def test_research_brief_templates_match_between_skill_and_spec():
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8")
    spec = (ROOT / "linkedin_content_pipeline_SPEC.md").read_text(encoding="utf-8")

    def brief_template(document, start, end):
        return document[document.index(start):document.index(end)]

    skill_template = brief_template(research, "# Research Brief", "## Fluxo")
    spec_template = brief_template(spec, "# 17. Research Brief", "# 18. Memória profissional")
    required_headings = (
        "## Tema", "## Pergunta", "## Tese potencial", "## O que está acontecendo",
        "## Evidências", "## Argumentos favoráveis", "## Argumentos contrários",
        "## Pontos ainda incertos", "## Conexão com experiência profissional",
        "## Research questions da frente", "## Cobertura da pesquisa", "## Claim ledger",
        "## Limitações da pesquisa", "## Possíveis ângulos", "## Riscos de afirmações não verificadas",
    )
    for heading in required_headings:
        assert heading in skill_template
        assert heading in spec_template

    def normalized_tables(template):
        return [line.strip() for line in template.splitlines() if line.startswith("|")]

    assert normalized_tables(skill_template) == normalized_tables(spec_template)


def test_brief_templates_have_explicit_valid_tables_statuses_and_no_ellipsis():
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8")
    spec = (ROOT / "linkedin_content_pipeline_SPEC.md").read_text(encoding="utf-8")
    for document, start, end in (
        (research, "# Research Brief", "## Fluxo"),
        (spec, "# 17. Research Brief", "# 18. Memória profissional"),
    ):
        template = document[document.index(start):document.index(end)]
        coverage = template[template.index("## Cobertura da pesquisa"):template.index("## Claim ledger")]
        ledger = template[template.index("## Claim ledger"):template.index("## Limitações da pesquisa")]
        for section in (coverage, ledger):
            assert "..." not in section
            lines = section.splitlines()
            headers = [i for i, line in enumerate(lines) if line.startswith("|") and i + 1 < len(lines) and "|---" in lines[i + 1]]
            assert headers
            for index in headers:
                assert re.fullmatch(r"\|\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|", lines[index + 1])
            assert any("[preencher" in line for line in lines if line.startswith("|"))
        assert "| query | tool | providers |" in coverage
        assert "| tool | provider | status | category |" in coverage
        assert "| claim_id | claim | status | source ids | source class | independence group | language/region | sponsored/ownership | limitations/contradictions |" in ledger.lower()
        for status in ("available", "used", "no_results", "partial", "unavailable", "failed"):
            assert status in coverage
        for status in ("confirmada", "contradita", "não localizada", "incerta"):
            assert status in ledger
        assert "coverage_gaps" in coverage and "[]" in coverage
        for field in ("manual_categories_used", "unavailable_categories"):
            assert field in coverage
        assert "remover" in template.lower() and "marcador" in template.lower()
        assert "últimos slots" not in template.lower()
        assert "remover slots não utilizados" in template.lower()
        assert "[preencher ângulo 1 baseado em evidência]" in template.lower()
        assert "[preencher ângulo 2 baseado em evidência]" in template.lower()
        assert "[preencher ângulo 3 baseado em evidência]" in template.lower()


def test_discovery_persists_coverage_with_tool_provider_distinction():
    discover = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8").lower()
    assert "research_coverage.runs[]" in discover
    assert "research/signals/signals_yyyy-mm-dd.yaml" in discover
    assert "route_status" in discover and "provider real" in discover
    assert "nunca o tool `last30days`" in discover
    assert "query.routes" in discover
    assert "tool: host_search" in discover
    assert "providers: []" in discover
    assert "provider: unknown" in discover
    assert "providers: [host_search]" not in discover
    assert "provider: host_search" not in discover
    assert "category: news" in discover


def test_author_material_mode_a_uses_source_policy_without_changing_mode_b_boundary():
    author = (ROOT / ".agents/skills/develop-author-material/SKILL.md").read_text(encoding="utf-8").lower()
    mode_b = author[author.index("## modo b"):author.index("## limites")]
    assert "config/sources.yaml" in author
    assert "contraponto" in author or "evidência desconfirmadora" in author
    assert "cobertura" in author and ("indisponíveis" in author or "indisponível" in author)
    assert "não edite o draft" in mode_b
    assert "não salve" in mode_b or "sem alteração persistente" in mode_b


def test_evidence_register_and_claim_ledger_are_canonical_in_skill_and_spec():
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8")
    spec = (ROOT / "linkedin_content_pipeline_SPEC.md").read_text(encoding="utf-8")

    def template(document, start, end):
        return document[document.index(start):document.index(end)]

    skill_template = template(research, "# Research Brief", "## Fluxo")
    spec_template = template(spec, "# 17. Research Brief", "# 18. Memória profissional")
    for brief in (skill_template, spec_template):
        evidence = brief[brief.index("## Evidências"):brief.index("## Argumentos favoráveis")]
        coverage = brief[brief.index("## Cobertura da pesquisa"):brief.index("## Claim ledger")]
        ledger = brief[brief.index("## Claim ledger"):brief.index("## Limitações da pesquisa")]
        assert "| source_id | title | url | date | source_class | independence_group | language/region | sponsored/ownership | summary/limitations |" in evidence.lower()
        assert "source_01" in evidence
        assert "manual_categories_used" in coverage
        assert "unavailable_categories" in coverage
        assert "| query | tool | providers | language | region | purpose | category |" in coverage
        assert "| tool | provider | status | category |" in coverage
        assert "| claim_id | claim | status | source ids | source class | independence group | language/region | sponsored/ownership | limitations/contradictions |" in ledger.lower()
        assert "source_id" in ledger
        for status in ("confirmada", "contradita", "não localizada", "incerta"):
            assert status in ledger
        for line in evidence.splitlines():
            assert "Evidência 1" not in line
        assert "..." not in evidence + coverage + ledger

    def tables(brief):
        return [line.strip().lower() for line in brief.splitlines() if line.startswith("|")]

    assert tables(skill_template) == tables(spec_template)
    assert "evidência 1" not in skill_template.lower()
    assert "possíveis ângulos 1. 2. 3." not in skill_template.lower()
    assert "providers: []" in skill_template
    assert "provider: unknown" in skill_template
    assert "tool: host_search" in skill_template


def test_full_development_precedes_the_3000_character_publication_cut():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    author = (ROOT / ".agents/skills/develop-author-material/SKILL.md").read_text(encoding="utf-8").lower()
    writer = (ROOT / ".agents/skills/write-post/SKILL.md").read_text(encoding="utf-8").lower()
    batch = (ROOT / ".agents/skills/run-editorial-batch/SKILL.md").read_text(encoding="utf-8").lower()
    writing_agents = [
        (ROOT / ".agents/agents/escrita-executor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/escrita-revisor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/li-human-pt-executor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/li-human-pt-revisor/AGENT.md").read_text(encoding="utf-8").lower(),
    ]
    assert guide.index("etapa de desenvolvimento") < guide.index("etapa de publicação")
    assert "sem aplicar o limite de 3.000 caracteres" in guide
    assert "corte silenciosamente" in guide
    assert "2.750–3.000 caracteres" in guide and "faixa-alvo" in guide
    assert "não é mínimo obrigatório" in guide and "não alongar artificialmente" in guide
    assert "1.600 caracteres" in guide and "deixa de funcionar como teto intermediário" in guide
    assert "duas opções" in guide
    assert "persistence_dir=none" in author
    assert "--save-dir" in author and "biblioteca pessoal" in author
    assert "versão contextual" in writer and "sem criar stage" in batch
    for agent in writing_agents:
        assert "3.000 caracteres" in agent
        assert "bloco interno de fontes" in agent
        assert "2.750–3.000 caracteres" in agent
        assert "não é mínimo obrigatório" in agent
    assert "buscando 2.750–3.000 caracteres" in writing_agents[0]
    assert "sem contar o bloco interno de fontes" in writing_agents[0]


def test_editorial_docs_distinguish_topic_batch_from_author_material():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    map_doc = (ROOT / "mapa.md").read_text(encoding="utf-8").lower()
    flow = (ROOT / "docs/fluxo-operacao.md").read_text(encoding="utf-8").lower()
    for doc in (agents, readme, map_doc, flow):
        assert "3.000" in doc
        assert "2.750–3.000 caracteres" in doc
        assert "material autoral" in doc or "develop-author-material" in doc
        assert "lote" in doc or "run-editorial-batch" in doc
    assert "modo b e modo a sem pedido de conversão não criam topic" in agents
    assert "conversão explícita" in agents
    assert "checkpoints" in agents
    assert "sem persistência padrão" in map_doc


def test_author_material_skill_converts_only_on_explicit_post_intent():
    author = (ROOT / ".agents/skills/develop-author-material/SKILL.md").read_text(encoding="utf-8").lower()
    assert "conversão explícita" in author
    assert "origin: author_material" in author and "draft_file" in author
    assert "novelty" in author and "diversity" in author
    assert "não entra no backlog" in author


def test_signal_reaction_mode_requires_explicit_intent_and_separates_author_comments():
    author = (ROOT / ".agents/skills/develop-author-material/SKILL.md").read_text(encoding="utf-8").lower()
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    map_doc = (ROOT / "mapa.md").read_text(encoding="utf-8").lower()

    assert "modo c — reação a um signal" in author
    assert "source_signal_id" in author
    assert "discussion" in author and "comentários do autor" in author
    assert "perspectiva autoral" in author and "não são evidência" in author
    assert "sem persistência por padrão" in author
    assert "não exige clusterização" in author and "não entra no backlog" in author
    assert "modo c" in agents and "modo c" in map_doc
    assert "qa humano" in author and "não aprova, publica ou agenda" in author


def test_signal_scope_and_batch_resume_require_current_explicit_intent():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    batch = (ROOT / ".agents/skills/run-editorial-batch/SKILL.md").read_text(encoding="utf-8").lower()
    readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    map_doc = (ROOT / "mapa.md").read_text(encoding="utf-8").lower()

    assert "pedido humano mais recente" in agents
    assert "checkpoint não é autorização" in agents
    assert "signal específico" in agents and "não chamar `run-editorial-batch next`" in agents
    assert "pedido explícito atual" in batch and "checkpoint" in batch
    assert "pedido sobre um signal" in readme
    assert "analisar um signal específico" in map_doc


def test_execution_status_distinguishes_next_action_temporary_and_persisted_state():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    batch = (ROOT / ".agents/skills/run-editorial-batch/SKILL.md").read_text(encoding="utf-8").lower()
    flow = (ROOT / "docs/fluxo-operacao.md").read_text(encoding="utf-8").lower()

    assert "próxima ação" in agents and "trabalho em curso" in agents
    assert "artefato temporário" in agents and "checkpoint persistido" in agents
    assert "`next` indica a próxima ação" in batch
    assert "analisar o debate de um signal" in flow and "analyze-discussions" in flow
    assert "modo a / modo b / modo c" in flow


def test_operation_diagram_separates_signal_discussion_from_author_reaction():
    flow = (ROOT / "docs/fluxo-operacao.md").read_text(encoding="utf-8").lower()

    assert "start -->|pedido explícito para analisar o debate| signal_discussion" in flow
    assert "start -->|pedido explícito para reagir ao signal| signal_reaction" in flow
    assert "signal_discussion --> discuss --> discussion" in flow
    assert "signal_reaction --> author" in flow
    assert "para transformar a reação em post e salvar" in flow


def test_qa_skill_approves_author_origin_topic_humanly():
    qa = (ROOT / ".agents/skills/qa-draft/SKILL.md").read_text(encoding="utf-8").lower()
    assert "origin: author_material" in qa and "approved" in qa
    assert "draft_file" in qa
    assert "<!-- approved -->" in qa
    assert "não adicione `<!-- agendado: ... -->`" in qa


def test_publisher_resolves_author_topic_by_draft_file():
    publisher = (ROOT / ".agents/skills/publicar-linkedin/SKILL.md").read_text(encoding="utf-8").lower()
    assert "draft_file" in publisher and "approved" in publisher
    assert "sempre resolver o topic pelo `draft_file`" in publisher
    assert "atualizar o `draft_file` para o caminho em `content/published/`" in publisher
    assert "o nome do arquivo permanece igual" in publisher
    assert "`draft_file` muda de `content/drafts/` para `content/published/`" in publisher


def test_agents_document_author_topic_without_keyword_discovery():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").lower()
    assert "não roda busca de keywords" in agents


def test_author_topic_flow_is_visible_in_map_guide_and_operation_diagram():
    map_doc = (ROOT / "mapa.md").read_text(encoding="utf-8").lower()
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    flow = (ROOT / "docs/fluxo-operacao.md").read_text(encoding="utf-8").lower()

    assert "topic de origem autoral" in map_doc
    assert "topic de origem autoral" in guide
    assert "não conta para a meta de cinco" in guide
    assert "nem entra em `content/backlog.md`" in guide
    assert "topic origin author_material" in flow
    assert "at --> q2" in flow and "q2 --> qa" in flow
