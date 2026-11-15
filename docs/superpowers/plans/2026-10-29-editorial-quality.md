# Editorial Quality Improvement Implementation Plan

> **Execution protocol:** Execute each task with an isolated Gauntlet executor/reviewer cycle and perform a final QA across all changed contracts. Do not stage or commit unless the author explicitly asks.

**Goal:** Make the editorial pipeline research-driven and structurally flexible, expand the argument before length editing, separate factual gates from optional style advice, and learn from author corrections only with explicit opt-in.

**Architecture:** Keep the single-source editorial guide as the authority for writing. Update the project skills and source policy so research coverage, counter-evidence, author structure, two-stage drafting, and review scope are explicit; update the deterministic Gauntlet to preserve strict legacy behavior while supporting factual and editorial scopes; add a content-free opt-in feedback recorder and pilot the integrated flow before changing active scoring weights.

**Tech Stack:** Markdown skill/document contracts, YAML policy and audit records, JSON Schema, Python 3 standard library plus existing PyYAML dependency, pytest.

## Global Constraints

- Preserve headings, section order, thesis, and author voice by default; structural or thesis changes require explicit authorization.
- Treat the four beats (`promessa → quebra → reação → custo`) as one narrative option, not a requirement for every post.
- The development draft has no 3,000-character cap; the LinkedIn-ready version is capped at 3,000 characters including text and embedded sources.
- Keep 900–1,500 characters/150–250 words as a preference only; the existing ~1,600-character exception is not an intermediate ceiling, and 1,501–3,000 characters are valid when context/evidence requires it.
- Never invent facts, sources, contrary evidence, or coverage. If evidence is unavailable, label the gap rather than infer a result.
- A factual error or unsupported material claim remains blocking; optional style suggestions are not blocking and are never applied automatically.
- Drafts and diffs are not saved by default. Editorial learning metadata is persisted only after explicit author opt-in and never contains draft text or diffs.
- No change may auto-approve, publish, or schedule content.
- Active scoring weights are not changed by this work; any later scoring experiment requires a frozen sample, observed outcomes, and human approval.
- No commit is part of this plan; committing requires a separate explicit author request.

---

## Files and responsibilities

- `docs/guia-escrita.md`: canonical architecture library, variation rules, two-stage drafting and final-length rules.
- `config/sources.yaml`: source policy and explicit mapping from project source categories to available `last30days` source IDs.
- `research_source_policy.py`: deterministic adapter from project source categories/weights to supported `last30days` provider IDs.
- `.agents/skills/discover-signals/SKILL.md`, `.agents/skills/research-topic/SKILL.md`, `.agents/skills/develop-author-material/SKILL.md`: execute research coverage, counter-search, evidence ledger, and source-limit reporting.
- `.agents/skills/write-post/SKILL.md`, `.agents/skills/critique-post/SKILL.md`, `.agents/skills/run-editorial-batch/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`: select structures, preserve author inputs, distinguish review scopes, and preserve human QA boundaries.
- `docs/schemas/gauntlet-review.json`, `gauntlet_loop.py`, `editorial_batch.py`: validate review scopes and determine which findings block or remain advisory.
- `docs/schemas/editorial-feedback.json`, `scripts/record_editorial_feedback.py`: opt-in, content-free editorial learning record.
- `tests/test_research_source_policy.py`, `tests/test_editorial_quality_contract.py`, `tests/test_editorial_feedback.py`, and existing gate/documentation tests: verify policy, backward compatibility, scope-specific review gates, and opt-in privacy rules.
- `research/audits/editorial-feedback.yaml`: created only after author opt-in; stores permitted metadata and no post text.

---

### Task 1: Add the evidence-selected narrative library and architecture-matched openings

**Files:**
- Modify: `docs/guia-escrita.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Create: `tests/test_editorial_quality_contract.py`

**Interfaces:**
- Consumes: the seven narrative architectures in the approved design.
- Produces: an explicit selection rule: choose the architecture after inspecting evidence; if none fits, permit an author-specific structure with a short rationale.
- Opening follows the selected architecture: thesis/analysis-led posts may begin with the author's rule; case/decision-led posts may begin with a verified fact/decision, establish the analytical tension in the opening, and derive the leadership reading afterward. Rule-first remains an option, not a universal requirement.
- The review criterion key `pergunta final` remains for stored-review compatibility, but its documented meaning becomes adequacy of the ending (question, conclusion, or implication), not presence of a question.

- [ ] **Step 1: Write contract tests that fail on the current one-template requirements.**

```python
from pathlib import Path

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
    assert "não como obrigação para todo post" in guide


def test_question_is_one_valid_ending_not_a_required_format():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    assert "pergunta final é opcional" in guide
    assert "conclusão" in guide and "implicação" in guide
```

- [ ] **Step 2: Run the focused tests and confirm they fail on the current contract.**

Run: `pytest tests/test_editorial_quality_contract.py -q`
Expected: FAIL because the guide does not yet declare the complete library and conditional four-beat rule.

- [ ] **Step 3: Update the guide and skill entry points.**

Add the seven structures and their selection cues to `docs/guia-escrita.md`; state that the four beats apply only when the case evidence supports them. Add the instruction to select the structure after research to `write-post` and `develop-author-material`. Replace “frequent question close” with “question when genuine; otherwise a conclusion or operational implication.” Add a lightweight look-back rule: detect repetition of recent opening/body/ending patterns, but never change structure merely to rotate a template.

- [ ] **Step 4: Run focused tests and check active documentation.**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_editorial_gates.py -q`
Expected: PASS, while the existing review key `pergunta final` remains unchanged.

### Task 2: Make research coverage and source policy operational

**Files:**
- Modify: `config/sources.yaml`
- Modify: `.agents/skills/discover-signals/SKILL.md`
- Modify: `.agents/skills/research-topic/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `linkedin_content_pipeline_SPEC.md` §17 (canonical Research Brief template)
- Create: `research_source_policy.py`
- Create: `tests/test_research_source_policy.py`
- Modify: `tests/test_editorial_quality_contract.py`
- Modify: `tests/test_cluster_signals.py`

**Interfaces:**
- Consumes: `config/sources.yaml`, the live `last30days` capability/source list, topic locale, and the provisional thesis.
- Produces: a query plan that includes a disconfirming search, a coverage record with source provenance/limitations, and an explicit list of unavailable source categories.
- Provider source IDs and publisher/evidence classes are distinct. A single web/grounding provider may return news, reports, or company pages; the retrieved publisher must still be classified after retrieval.
- Evidence `source_class` is a controlled value: `primary`, `independent_reporting`, `research`, `company_statement`, `marketing_sponsored`, `opinion`, `community`, `other`, or `unknown`. Assign a stable `source_id` such as `source_01` within each brief; republications of the same underlying report share one `independence_group`.
- `build_source_policy(sources_document: dict, available_sources: set[str], *, manual_web_available: bool = False) -> dict` returns normalized provider requests/weights, manual-search categories, unavailable categories, and `can_research`.
- Discovery writes `research_coverage.runs[]` beside `signals` in the persisted signal YAML. The default brief format in `.agents/skills/research-topic/SKILL.md` and canonical `linkedin_content_pipeline_SPEC.md` §17 includes `## Cobertura da pesquisa` and a structured `## Claim ledger` with matching fields/statuses; author-material Mode A presents equivalent records in conversation without persisting them.
- The Signal coverage block is sibling root metadata, so `cluster_signals` must still read only `signals`. The Research Brief format in `research-topic` and the canonical spec §17 use identical headings, field names, and claim-status vocabulary.

- [ ] **Step 1: Add failing research-policy contract tests.**

Append the following test to `tests/test_editorial_quality_contract.py` created in Task 1 (it reuses that file's `ROOT`):

```python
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
    assert "research_coverage" in discover
    assert "research/signals/signals_yyyy-mm-dd.yaml" in discover
    assert "claim ledger" in research
    assert "registro factual de caso" in research
    assert "não bloquear um post analítico" in research
```

Append this additional test to `tests/test_editorial_quality_contract.py` so the persistent artifact format, not only the instructions, is required:

```python
def test_signal_and_brief_templates_persist_coverage_and_claim_ledger():
    discover = (ROOT / ".agents/skills/discover-signals/SKILL.md").read_text(encoding="utf-8").lower()
    research = (ROOT / ".agents/skills/research-topic/SKILL.md").read_text(encoding="utf-8").lower()
    spec = (ROOT / "linkedin_content_pipeline_SPEC.md").read_text(encoding="utf-8").lower()
    assert "research_coverage.runs[]" in discover
    for field in ("run_id", "planned_queries", "route_status", "coverage_gaps"):
        assert field in discover
    assert "## cobertura da pesquisa" in research
    assert "## claim ledger" in research
    assert "## evidências" in research and "source_id" in research
    for field in ("claim_id", "source_class", "independence_group", "status"):
        assert field in research
    for field in ("manual_categories_used", "unavailable_categories"):
        assert field in research
    for status in ("confirmada", "contradita", "não localizada", "incerta"):
        assert status in research
    for obsolete_status in ("verified", "partial", "unverified"):
        assert obsolete_status not in research
    research_template = research[research.index("# research brief"):research.index("## fluxo")]
    coverage = research_template[research_template.index("## cobertura da pesquisa"):research_template.index("## claim ledger")]
    ledger = research_template[research_template.index("## claim ledger"):]
    assert "|---" in coverage and "|---" in ledger
    assert "..." not in coverage and "..." not in ledger
    spec_template = spec[spec.index("# 17. research brief"):spec.index("# 18. memória profissional")]
    assert "## cobertura da pesquisa" in spec_template
    assert "## evidências" in spec_template and "source_id" in spec_template
    assert "## claim ledger" in spec_template
    for status in ("confirmada", "contradita", "não localizada", "incerta"):
        assert status in spec_template
    for field in ("manual_categories_used", "unavailable_categories"):
        assert field in spec_template
    for template in (research_template, spec_template):
        evidence = template[template.index("## evidências"):template.index("## argumentos favoráveis")]
        assert "| source_id | title | url | date | source_class | independence_group |" in evidence
        assert "source_01" in evidence
        for source_class in ("primary", "independent_reporting", "research", "company_statement", "marketing_sponsored", "opinion", "community", "other", "unknown"):
            assert source_class in evidence
    assert "providers: []" in discover or "provider: unknown" in discover
    assert "providers: [host_search]" not in discover
```

Add the compatibility test below to `tests/test_cluster_signals.py`; import `yaml`, `Path`, `load_signals`, and `cluster_signals`:

```python
def test_clustering_ignores_sibling_research_coverage_metadata(tmp_path):
    path = tmp_path / "signals.yaml"
    signal_item = signal("s1", "title", "pillar", "side A", "side B")
    path.write_text(yaml.safe_dump({
        "research_coverage": {"runs": [{"run_id": "run_1", "route_status": []}]},
        "signals": [signal_item],
    }), encoding="utf-8")
    loaded = load_signals(path)
    assert loaded == [signal_item]
    assert cluster_signals(loaded)[0]["signal_ids"] == ["s1"]
```

Create `tests/test_research_source_policy.py` with this complete unit-test body:

```python
import pytest

from research_source_policy import build_source_policy


def test_shared_provider_uses_max_weight_and_normalizes_once():
    document = {"sources": {
        "news": {"enabled": True, "weight": 9, "last30days_sources": ["grounding"], "manual_web_fallback": True},
        "reports": {"enabled": True, "weight": 10, "last30days_sources": ["grounding", "arxiv"], "manual_web_fallback": True},
        "hacker_news": {"enabled": True, "weight": 6, "last30days_sources": ["hackernews"], "manual_web_fallback": False},
    }}
    result = build_source_policy(document, {"grounding", "arxiv", "hackernews"})
    assert result["requested_sources"] == ["arxiv", "grounding", "hackernews"]
    assert result["source_weights"] == {"arxiv": 10 / 26, "grounding": 10 / 26, "hackernews": 6 / 26}
    assert sum(result["source_weights"].values()) == pytest.approx(1.0)
    assert result["unavailable_categories"] == []
    assert result["can_research"] is True


def test_unsupported_category_is_reported_without_implicit_fallback():
    document = {"sources": {
        "linkedin_public": {"enabled": True, "weight": 7, "last30days_sources": ["linkedin"], "manual_web_fallback": True}
    }}
    result = build_source_policy(document, {"reddit"}, manual_web_available=False)
    assert result == {
        "requested_sources": [],
        "source_weights": {},
        "manual_search_categories": [],
        "unavailable_categories": ["linkedin_public"],
        "can_research": False,
    }


def test_missing_grounding_can_route_to_manual_web_only_when_available():
    document = {"sources": {
        "news": {"enabled": True, "weight": 9, "last30days_sources": ["grounding"], "manual_web_fallback": True}
    }}
    result = build_source_policy(document, {"reddit"}, manual_web_available=True)
    assert result["requested_sources"] == []
    assert result["manual_search_categories"] == ["news"]
    assert result["unavailable_categories"] == []
    assert result["can_research"] is True


def test_invalid_boolean_weight_is_rejected():
    document = {"sources": {
        "news": {"enabled": True, "weight": True, "last30days_sources": ["grounding"], "manual_web_fallback": False}
    }}
    with pytest.raises(ValueError, match="weight"):
        build_source_policy(document, {"grounding"})
```

- [ ] **Step 2: Run the focused test to confirm it fails.**

Run: `pytest tests/test_editorial_quality_contract.py::test_discovery_and_research_read_source_policy_and_report_gaps tests/test_research_source_policy.py -q`
Expected: FAIL because the current source config has no provider mapping and the skill entry points do not require the coverage record.

- [ ] **Step 3: Define explicit mappings in `config/sources.yaml`.**

For every existing source category, preserve `enabled` and `weight`, and add:
- `last30days_sources`: exact provider IDs that currently support the category; use an empty list only for an unsupported category.
- `manual_web_fallback`: whether host web search may cover the category if its mapped `last30days` provider is unavailable.
- `mapping_note`: one sentence when a category shares a provider with another class or is unavailable.

Map only provider IDs documented by the local `last30days` skill/runtime. Current project categories `news`, `reports`, `company_blogs`, and `google_search` may share the `grounding` provider; do not count them as independent retrieval lanes. Mark `manual_web_fallback: true` only for categories that may be researched by an actual host search tool. If `linkedin_public` has no provider and no manual search is available, record it as unavailable. The planner reports the gap and uses only available mapped IDs; it must not fabricate a provider or claim coverage that did not run.

- [ ] **Step 4: Implement the deterministic source-policy adapter.**

Create `research_source_policy.py` with `build_source_policy` as declared above. For each enabled category, require `weight` to be a finite number in `(0, 10]`, `last30days_sources` to be a list of provider IDs, and `manual_web_fallback` to be boolean. Filter provider IDs against the supplied live available-source set. For provider IDs shared by categories, use the maximum enabled category weight (never sum duplicate categories), then normalize the resulting provider weights to sum to `1.0`. Return `manual_search_categories` when no mapped provider is available but manual fallback is allowed; return the rest in `unavailable_categories`. If no mapped provider or manual-search category remains, set `can_research=False`; the caller must report the coverage gap and must not let `last30days` silently select its default provider set.

The helper CLI accepts `--available-sources` as a comma-separated list from `last30days --diagnose`, an optional `--manual-web-available` switch set only when a genuine host search tool is available, and `--config` defaulting to `config/sources.yaml`; it prints JSON only. `discover-signals` obtains availability without a web call using:

```bash
"${LAST30DAYS_PYTHON:-python3}" ".agents/skills/last30days/scripts/last30days.py" --diagnose
```

The skill parses the JSON `available_sources`, calls `research_source_policy.py --available-sources <comma-separated-ids> [--manual-web-available]`, and uses the returned `requested_sources` and `source_weights` when constructing `last30days --plan`. If `requested_sources` is empty and no manual categories exist, it records the gap and does not invoke `last30days` with an implicit source set. It searches the returned `manual_search_categories` through the host tool and persists the actual route/unavailable-category list in the coverage note. No web call occurs inside the helper.

Implement the module with this code; tests call `build_source_policy` directly and the skill calls `main` through the CLI:

```python
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import yaml


def build_source_policy(
    document: dict,
    available_sources: set[str],
    *,
    manual_web_available: bool = False,
) -> dict:
    if not isinstance(document, dict) or not isinstance(document.get("sources"), dict):
        raise ValueError("source policy must contain a sources mapping")
    if not isinstance(available_sources, set) or any(
        not isinstance(source, str) or not source for source in available_sources
    ):
        raise ValueError("available_sources must be a set of non-empty provider IDs")
    if not isinstance(manual_web_available, bool):
        raise ValueError("manual_web_available must be boolean")

    provider_weights: dict[str, float] = {}
    unavailable: list[str] = []
    manual_search: list[str] = []
    for category, config in document["sources"].items():
        if not isinstance(category, str) or not category or not isinstance(config, dict):
            raise ValueError("source categories must be named mappings")
        enabled = config.get("enabled")
        weight = config.get("weight")
        provider_ids = config.get("last30days_sources")
        manual_web_fallback = config.get("manual_web_fallback")
        if not isinstance(enabled, bool):
            raise ValueError(f"{category}.enabled must be boolean")
        if not enabled:
            continue
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or not 0 < weight <= 10:
            raise ValueError(f"{category}.weight must be finite and in (0, 10]")
        if not isinstance(provider_ids, list) or any(not isinstance(item, str) or not item for item in provider_ids):
            raise ValueError(f"{category}.last30days_sources must be a list of provider IDs")
        if len(provider_ids) != len(set(provider_ids)):
            raise ValueError(f"{category}.last30days_sources must not contain duplicates")
        if not isinstance(manual_web_fallback, bool):
            raise ValueError(f"{category}.manual_web_fallback must be boolean")
        supported = [provider for provider in provider_ids if provider in available_sources]
        if not supported:
            if manual_web_available and manual_web_fallback:
                manual_search.append(category)
            else:
                unavailable.append(category)
            continue
        for provider in supported:
            provider_weights[provider] = max(provider_weights.get(provider, 0.0), float(weight))

    total = sum(provider_weights.values())
    normalized = (
        {provider: weight / total for provider, weight in sorted(provider_weights.items())}
        if total > 0 else {}
    )
    return {
        "requested_sources": sorted(normalized),
        "source_weights": normalized,
        "manual_search_categories": sorted(manual_search),
        "unavailable_categories": sorted(unavailable),
        "can_research": bool(normalized or manual_search),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/sources.yaml"))
    parser.add_argument("--available-sources", required=True)
    parser.add_argument("--manual-web-available", action="store_true")
    args = parser.parse_args(argv)
    available = {item.strip() for item in args.available_sources.split(",") if item.strip()}
    document = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
    result = build_source_policy(
        document, available, manual_web_available=args.manual_web_available
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Add a malformed-weight test that passes `weight: True` and asserts `ValueError`; Python booleans must not pass numeric validation.

- [ ] **Step 5: Update research skills to build and audit the plan.**

`discover-signals` reads both `config/frentes.yaml` and `config/sources.yaml`, makes a source plan for the topic locale, and records actual sources run versus unavailable. If `requested_sources` is non-empty, it uses `last30days --plan` with those supported IDs and the normalized weights. If it is empty but `manual_search_categories` is non-empty, skip `last30days` and use only the host search route. If both lists are empty, block the search and report the gap; never fall back to an implicit source set. English/global results do not substitute for required local evidence. Add optional source metadata to each new Signal: `source_class`, `language`, `region`, `sponsored`, and `independence_group`; when unknown, record `unknown`, not an inferred value. Existing historical signals are not retroactively filled. `research-topic` and author-material Mode A first form a neutral question, then search both supporting and disconfirming evidence, and record for each material claim: status, source title/URL/date, source class, independence cluster, language/region, sponsorship/ownership where known, limitations, and contradictions. Preserve the existing requirement for two independent topic-level sources when available; the no-universal-quota rule applies per individual claim. When the pair is unavailable, record that limit rather than treating republications as corroboration.

Persist query coverage in the root `research_coverage.runs[]` block of `signals_YYYY-MM-DD.yaml`, with `run_id`, `as_of`, window, locale, planned/executed queries (purpose `supporting` or `disconfirming`), route/provider status, manual routes used, unavailable categories, and gaps. Add `## Cobertura da pesquisa` and `## Claim ledger` to the standard research brief template. Each ledger row must contain `claim_id`, claim, status, source IDs, source class, independence group, language/region, sponsorship when known, and limitations. Add tests asserting the template fields exist and add a `cluster-signals` regression fixture proving extra root-level `research_coverage` metadata is ignored by its `load_signals` function.

Use the same claim-status vocabulary in topic briefs and author-material evidence ledgers: `confirmada`, `contradita`, `não localizada`, and `incerta`. Keep route/provider run statuses separate from claim status; an empty retrieval result does not mean a claim was disproved.

Replace the current `Completude de caso (obrigatório)` block with a neutral `Registro factual de caso`: record expectation/promise only when documented, event/decision/timeline, named actors and responses only when sourced, observed consequences, and unknowns. Capture four beats only when all relevant beats have source support and the selected narrative architecture needs them; no post is blocked because a beat is absent.

- Update `linkedin_content_pipeline_SPEC.md` §17 in the same task: it is the documented canonical brief template that `research-topic` references. Its Cobertura and Claim ledger headings, tables, fields, manual categories used/unavailable, and claim-status vocabulary must match the skill template exactly; do not leave the old ellipsis-filled brief skeleton active. Manual host search is a tool/route, not a provider: use `providers: []` when the host tool cannot identify a backing provider and keep the manual category in its own field, or use a real provider ID if exposed.

O brief deve ter um `## Evidências` como source register: atribuir IDs estáveis (`source_01`, `source_02`, etc.) às origens efetivas, registrar título/URL/data/classe/grupo de independência/locale/sponsored/limites, e usar esses IDs em cada linha do Claim ledger. Atualize §17 do `linkedin_content_pipeline_SPEC.md` com a mesma estrutura para que a skill e a spec canônica não divirjam.

- [ ] **Step 6: Run research-contract regression tests.**

Run: `pytest tests/test_research_source_policy.py tests/test_editorial_quality_contract.py tests/test_canonical_research_flow.py tests/test_cluster_signals.py -q`
Expected: PASS; the old five-topic and novelty/diversity guarantees remain unchanged.

### Task 3: Separate full development from publish-length editing

**Files:**
- Modify: `docs/guia-escrita.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `.agents/agents/escrita-executor/AGENT.md`
- Modify: `.agents/agents/escrita-revisor/AGENT.md`
- Modify: `.agents/agents/escrita-humana-executor/AGENT.md`
- Modify: `.agents/agents/escrita-humana-revisor/AGENT.md`
- Modify: `AGENTS.md`
- Modify: `README.md`
- Modify: `mapa.md`
- Modify: `docs/fluxo-operacao.md`
- Modify: `tests/test_editorial_quality_contract.py`

**Interfaces:**
- Consumes: evidence register and selected narrative structure from Tasks 1–2.
- Produces: a complete developed argument, followed by a distinct LinkedIn-ready version capped at 3,000 characters.
- Full author drafts remain conversational unless the author asks to save. The publish-length output lists essential sources; the full evidence register remains separate.
- Without a save request, author-material research artifacts and review files use a host-approved temporary directory, `run_gauntlet(..., persistence_dir=None)`, and are removed after review. Never use `content/drafts/`, `runs/`, or the personal Last30Days library as an implicit cache for this mode.

- [ ] **Step 1: Add failing tests for the two-stage contract.**

```python
def test_full_development_precedes_the_3000_character_publication_cut():
    guide = (ROOT / "docs/guia-escrita.md").read_text(encoding="utf-8").lower()
    author = (ROOT / ".agents/skills/develop-author-material/SKILL.md").read_text(encoding="utf-8").lower()
    writer = (ROOT / ".agents/skills/write-post/SKILL.md").read_text(encoding="utf-8").lower()
    writing_agents = [
        (ROOT / ".agents/agents/escrita-executor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/escrita-revisor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/escrita-humana-executor/AGENT.md").read_text(encoding="utf-8").lower(),
        (ROOT / ".agents/agents/escrita-humana-revisor/AGENT.md").read_text(encoding="utf-8").lower(),
    ]
    assert guide.index("etapa de desenvolvimento") < guide.index("etapa de publicação")
    assert "sem aplicar o limite de 3.000 caracteres" in guide
    assert "corte silenciosamente" in guide
    assert "900–1500 caracteres" in guide and "faixa preferencial" in guide
    assert "1.600 caracteres" in guide and "deixa de funcionar como teto intermediário" in guide
    assert "persistência exige pedido explícito" in author or "salve em `content/drafts/` somente se o autor pedir" in author
    assert "persistence_dir=None" in author
    assert "biblioteca pessoal" in author or "Last30Days" in author
    assert writer.index("versão contextual completa") < writer.index("condense para a versão publicável")
    assert "critique-post" in writer and "avaliam a versão publicável" in writer
    for agent in writing_agents:
        assert "3000" in agent
        assert "1500–2500 caracteres" not in agent and "1500 a 2500 caracteres" not in agent
        assert "não há mínimo rígido" in agent or "faixa preferencial" in agent
```

- [ ] **Step 2: Run the test and confirm current order/contract is incomplete.**

Run: `pytest tests/test_editorial_quality_contract.py::test_full_development_precedes_the_3000_character_publication_cut -q`
Expected: FAIL until the guide and author-material instructions explicitly distinguish the two stages.

- [ ] **Step 3: Update the writing contracts.**

State the order as: research/evidence → factual gate on evidence → internal full contextual draft with author structure preserved → publication cut ≤3,000 characters including sources → factual/editorial review and correction of the final-length version → humanization of that version → final source/meaning/length check. Keep the current 900–1,500/150–250 range as preference only; 1,501–3,000 characters remain valid when context/evidence requires it, so remove the ~1,600 intermediate ceiling. If cutting a central claim is required, present two concrete cut options to the author. Do not expose a second long version by default; show it only on request or when the author must choose a material cut. For topics from backlog, preserve their brief→post boundary and apply the same full-before-cut policy inside `write-post`; the full version is internal to that stage, and critique/humanization review the publication version. Update B8 writing agents and humanization reviewers so only the final publication text has an absolute 3,000-character cap; the preferred band is not a minimum or a blocking gate; humanization must not shrink or flatten the argument just to hit it. For author material that is not explicitly being saved, use an approved temporary directory for any artifact needed by Gauntlet, pass `persistence_dir=None`, redirect auto-saved research to that temporary directory, and remove all such files after review. Never create a default run ledger or write to the personal research library for this mode.

- [ ] **Step 4: Run contract and existing character-budget tests.**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_editorial_context_budget.py -q`
Expected: PASS; the full development stage is not checked against the LinkedIn cap, but the publication-ready output is.

### Task 4: Add review scopes so style preferences do not act as factual blockers

**Files:**
- Modify: `docs/schemas/gauntlet-review.json`
- Modify: `gauntlet_loop.py`
- Modify: `editorial_batch.py`
- Modify: `.agents/skills/research-topic/SKILL.md`
- Modify: `.agents/skills/critique-post/SKILL.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `AGENTS.md`
- Modify: `README.md`
- Modify: `docs/fluxo-operacao.md`
- Modify: `mapa.md`
- Modify: `tests/test_editorial_gates.py`
- Modify: `tests/test_gauntlet_skill.py`
- Modify: `tests/test_documentation_consistency.py`

**Interfaces:**
- A review may include `review_scope: "strict" | "factual" | "editorial"`; missing scope means `strict` for old persisted reviews.
- Review feedback items may include `kind: "required_fix" | "optional_suggestion"`. Old feedback without `kind` remains blocking under legacy strict mode.
- `brief_review_gauntlet` uses factual scope. `critique-post` and humanize reviews use editorial scope; `correction_gauntlet` receives only required fixes and hard failures. Optional style suggestions remain in the review artifact but do not create a correction cycle.
- In editorial scope, every score <9 requires visible feedback for that criterion; `optional_suggestion` satisfies this but remains nonblocking and is never sent to the executor.
- For scoped reviews, coverage below 0.99 requires `coverage_gaps` plus a matching actionable `required_fix`. Optional suggestions or unrelated fixes cannot trigger a retry; if no matching fix exists, fail closed without another executor call. Legacy strict reviews preserve their existing contract.
- The existing 14 criterion names and stored-review field `pergunta final` remain stable. In documentation it measures an appropriate ending, not whether every post has a question.

- [x] **Step 1: Write tests for scope behavior before changing the gate.**

```python
def test_legacy_review_without_scope_keeps_the_current_strict_gate():
    payload = review()
    payload["criteria"]["tom humano"] = 8
    result = validate_review(payload)
    assert result["valid"] is True
    assert result["quality_feedback"] == ["tom humano"]
    assert result["review_scope"] == "strict"


def test_factual_scope_gates_evidence_but_not_style_preferences():
    payload = review()
    payload["review_scope"] = "factual"
    payload["criteria"]["força da abertura"] = 6
    result = validate_review(payload)
    assert result["gate_passed"] is True
    assert result["quality_feedback"] == []

    payload["criteria"]["rastreabilidade das fontes"] = 8
    result = validate_review(payload)
    assert result["gate_passed"] is False
    assert "rastreabilidade das fontes" in result["quality_feedback"]


def test_editorial_optional_suggestions_do_not_trigger_retry():
    payload = review()
    payload["review_scope"] = "editorial"
    payload["criteria"]["força da abertura"] = 7
    payload["feedback"] = [{
        "criterion": "força da abertura",
        "message": "Pode abrir com o dado local.",
        "kind": "optional_suggestion",
    }]
    result = validate_review(payload)
    assert result["gate_passed"] is True
    assert result["quality_feedback"] == []


def test_editorial_low_score_requires_visible_nonblocking_feedback():
    payload = review()
    payload["review_scope"] = "editorial"
    payload["criteria"]["tom humano"] = 8
    assert validate_review(payload)["valid"] is False

    payload["feedback"] = [{
        "criterion": "tom humano",
        "message": "Um ritmo um pouco menos uniforme pode preservar mais a voz do autor.",
        "kind": "optional_suggestion",
    }]
    result = validate_review(payload)
    assert result["valid"] is True
    assert result["gate_passed"] is True
    assert result["quality_feedback"] == []


def test_fact_criterion_cannot_be_downgraded_to_optional_suggestion():
    payload = review()
    payload["review_scope"] = "factual"
    payload["criteria"]["rastreabilidade das fontes"] = 8
    payload["feedback"] = [{
        "criterion": "rastreabilidade das fontes",
        "message": "A afirmação principal não tem fonte rastreável.",
        "kind": "optional_suggestion",
    }]
    result = validate_review(payload)
    assert result["valid"] is False
    assert "factual evidence feedback must be required_fix" in result["errors"]


def test_low_coverage_cannot_retry_on_optional_suggestion_only(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    def reviewer(path, feedback):
        result = review(artifact=path)
        result["review_scope"] = "editorial"
        result["coverage"] = 0.90
        result["coverage_gaps"] = ["força da abertura"]
        result["feedback"] = [{
            "criterion": "força da abertura",
            "message": "Uma abertura mais concreta poderia funcionar.",
            "kind": "optional_suggestion",
        }]
        return result

    result = run_gauntlet(
        executor,
        reviewer,
        artifact_path="draft.md",
        workspace_root=tmp_path,
    )
    assert result["status"] == "blocked"
    assert result["cycle_count"] == 1
    assert len(calls) == 1
    assert "coverage" in " ".join(result["failure_reasons"])


def test_run_gauntlet_approves_optional_editorial_suggestion_in_one_cycle(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft com uma conclusão clara.", encoding="utf-8")
        return "draft.md"

    def reviewer(path, feedback):
        result = review(artifact=path)
        result["review_scope"] = "editorial"
        result["criteria"]["força da abertura"] = 7
        result["feedback"] = [{
            "criterion": "força da abertura",
            "message": "Uma abertura com dado local também poderia funcionar.",
            "kind": "optional_suggestion",
        }]
        return result

    result = run_gauntlet(
        executor,
        reviewer,
        artifact_path="draft.md",
        workspace_root=tmp_path,
    )
    assert result["status"] == "approved"
    assert result["cycle_count"] == 1
    assert len(calls) == 1


def test_run_gauntlet_retries_a_required_editorial_fix(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    reviews = iter([
        review(
            artifact="draft.md",
            review_scope="editorial",
            decision="feedback",
            feedback=[{
                "criterion": "estrutura obrigatória",
                "message": "O autor pediu preservar os cinco títulos e um foi removido.",
                "kind": "required_fix",
            }],
        ),
        review(artifact="draft.md", review_scope="editorial"),
    ])
    result = run_gauntlet(
        executor,
        lambda path, feedback: next(reviews),
        artifact_path="draft.md",
        workspace_root=tmp_path,
    )
    assert result["status"] == "approved"
    assert result["cycle_count"] == 2
    assert calls[1][0]["kind"] == "required_fix"


def test_author_material_review_leaves_no_run_state_without_save_request(tmp_path):
    artifact = tmp_path / "draft.md"

    def executor(feedback):
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    result = run_gauntlet(
        executor,
        lambda path, feedback: review(artifact=path, review_scope="editorial"),
        artifact_path="draft.md",
        workspace_root=tmp_path,
        persistence_dir=None,
    )
    assert result["status"] == "approved"
    assert not (tmp_path / "runs").exists()
    assert not (tmp_path / "content/drafts").exists()
```

- [x] **Step 2: Run the new focused tests and confirm failure.**

Run: `pytest tests/test_editorial_gates.py -q`
Expected: FAIL because `validate_review` currently applies the same 9/10 gate to every criterion and does not recognize review scope or feedback kind.

- [x] **Step 3: Extend the review JSON Schema compatibly.**

Add optional `review_scope` with the three values and optional `kind` to each feedback item. Keep the old required field set and 14 criteria unchanged. Default a missing `review_scope` to `strict`; only a newly scoped review can have nonblocking feedback.

Add these exact schema properties without changing `additionalProperties: false`:

```json
"review_scope": {
  "type": "string",
  "enum": ["strict", "factual", "editorial"]
}
```

Within `feedback.items.properties`, add:

```json
"kind": {
  "type": "string",
  "enum": ["required_fix", "optional_suggestion"]
}
```

Keep `kind` optional for historical strict reviews. In `factual` and `editorial` scopes, require it for every new feedback item in the Python validator.

Add optional `coverage_gaps`, a unique list of names from the 14-criterion allowlist. A conditional schema rule requires a non-empty list when a scoped review has coverage <0.99. In Python, a scoped retry is allowed only when at least one `required_fix.criterion` matches a declared gap; strict legacy retries retain their prior behavior.

- [x] **Step 4: Implement scoped validation in `gauntlet_loop.py`.**

Add these module constants and keep the exact current `NORMATIVE_CRITERIA` tuple unchanged:

```python
REVIEW_SCOPES = {"strict", "factual", "editorial"}
FACTUAL_CRITERIA = {
    "credibilidade",
    "uso de evidências",
    "risco de alucinação",
    "rastreabilidade das fontes",
}
```

Replace the current `validate_review` body with the following complete function. It preserves strict historical behavior, scopes factual scores to source/evidence criteria, and lets editorial style suggestions remain nonblocking.

```python
def validate_review(review):
    """Validate the shared review contract with legacy and scoped gates."""
    errors = []
    quality_feedback = []
    if not isinstance(review, dict):
        return {
            "valid": False,
            "terminal": True,
            "errors": ["root must be an object"],
            "quality_feedback": [],
            "review_scope": "strict",
            "gate_passed": False,
        }

    review_scope = review.get("review_scope", "strict")
    if not isinstance(review_scope, str) or review_scope not in REVIEW_SCOPES:
        errors.append("review_scope must be strict, factual, or editorial")

    unknown_fields = set(review) - REQUIRED_FIELDS - {"evidence", "review_scope", "coverage_gaps"}
    if unknown_fields or not REQUIRED_FIELDS.issubset(review):
        errors.append("fields must match the review contract exactly")

    if not isinstance(review.get("decision"), str) or review.get("decision") not in DECISIONS:
        errors.append("decision must be approved or feedback")

    coverage = review.get("coverage")
    if not _number(coverage) or not 0 <= coverage <= 1:
        errors.append("coverage must be finite and between 0 and 1")

    criteria = review.get("criteria")
    if not isinstance(criteria, dict) or set(criteria) != NORMATIVE_CRITERIA_SET:
        errors.append("criteria must match the normative allowlist exactly")
    elif any(not _number(value) or not 0 <= value <= 10 for value in criteria.values()):
        errors.append("criteria values must be finite numbers from 0 to 10")

    hard_failures = review.get("hard_failures")
    if not isinstance(hard_failures, list) or any(not isinstance(item, str) for item in hard_failures):
        errors.append("hard_failures must be a list of strings")

    artifact = review.get("artifact")
    if not isinstance(artifact, str) or not artifact.strip():
        errors.append("artifact must be a non-empty string")

    feedback = review.get("feedback")
    if not isinstance(feedback, list):
        errors.append("feedback must be a list")
        feedback = []
    blocking_feedback = []
    for item in feedback:
        if not isinstance(item, dict) or not {"criterion", "message"}.issubset(item):
            errors.append("feedback entries must contain criterion and message")
            continue
        if set(item) - {"criterion", "message", "kind"}:
            errors.append("feedback entries contain an unknown field")
            continue
        criterion = item["criterion"]
        message = item["message"]
        kind = item.get("kind", "required_fix" if review_scope == "strict" else None)
        if not isinstance(criterion, str) or not criterion:
            errors.append("feedback criterion must be a non-empty string")
        elif isinstance(criteria, dict) and criterion not in criteria:
            errors.append("feedback criterion must match a criterion")
        if not isinstance(message, str) or not message.strip():
            errors.append("feedback message must be a non-empty string")
        if not isinstance(kind, str) or kind not in {"required_fix", "optional_suggestion"}:
            errors.append("scoped feedback requires kind required_fix or optional_suggestion")
        elif review_scope == "strict" and kind != "required_fix":
            errors.append("strict reviews cannot contain optional_suggestion feedback")
        elif review_scope == "factual" and isinstance(criterion, str) and criterion in FACTUAL_CRITERIA and kind != "required_fix":
            errors.append("factual evidence feedback must be required_fix")
        elif kind == "required_fix":
            blocking_feedback.append(criterion)

    coverage_gaps = review.get("coverage_gaps")
    if coverage_gaps is not None and (
        not isinstance(coverage_gaps, list)
        or any(not isinstance(name, str) or name not in NORMATIVE_CRITERIA_SET for name in coverage_gaps)
        or len(coverage_gaps) != len(set(coverage_gaps))
    ):
        errors.append("coverage_gaps must be a unique list of normative criteria")
    if (
        review_scope in {"factual", "editorial"}
        and _number(coverage)
        and coverage < 0.99
        and not coverage_gaps
    ):
        errors.append("scoped reviews below 0.99 coverage must declare coverage_gaps")

    if not errors and isinstance(criteria, dict):
        if review_scope == "strict":
            quality_feedback = [name for name, score in criteria.items() if score < 9]
        elif review_scope == "factual":
            quality_feedback = [name for name in FACTUAL_CRITERIA if criteria[name] < 9]
        else:
            quality_feedback = list(dict.fromkeys(blocking_feedback))
        quality_feedback.extend(
            name for name in blocking_feedback if name not in quality_feedback
        )

    if not errors and review_scope == "editorial" and isinstance(criteria, dict):
        feedback_criteria = {item["criterion"] for item in feedback if isinstance(item, dict)}
        missing_editorial_feedback = {
            name for name, score in criteria.items()
            if score < 9 and name not in feedback_criteria
        }
        if missing_editorial_feedback:
            errors.append("editorial scores below 9 require optional or required feedback")

    if review_scope in {"factual", "editorial"} and review.get("decision") == "feedback" and not blocking_feedback:
        errors.append(f"{review_scope} feedback decision requires a required_fix")

    coverage_ok = _number(coverage) and coverage >= 0.99
    gate_passed = (
        not errors
        and coverage_ok
        and not quality_feedback
        and not hard_failures
        and not blocking_feedback
        and review.get("decision") == "approved"
    )
    return {
        "valid": not errors,
        "terminal": bool(errors),
        "errors": errors,
        "quality_feedback": quality_feedback,
        "review_scope": review_scope,
        "gate_passed": gate_passed,
    }
```

Update `editorial_batch._review_passes` to require `validate_review(review)["gate_passed"]` plus the matching artifact path. Keep the `run_gauntlet` cycle structure, but ensure its `quality_feedback` list includes required fixes and excludes optional suggestions. For scoped reviews with coverage below 0.99, retry only when `coverage_gaps` is declared and at least one actionable `required_fix` matches a listed criterion; otherwise persist a blocked review and stop without calling the executor again. Add tests proving optional feedback never enters the retry payload, unrelated required fixes cannot satisfy coverage, and a matching fix can retry.

- [x] **Step 5: Map stage scopes in contracts.**

Mark `brief_review_gauntlet` factual; mark `critique-post` and `humanize_review_1/2` editorial. `correction_gauntlet` receives required fixes only and uses factual scope if a claim/source changed, otherwise editorial scope. Humanize hard failures include factual drift, thesis/headings drift, or violation of an explicit author instruction. Optional rhythm/phrase/opening suggestions do not invoke another edit pass.

- [x] **Step 6: Run scoped-gate regression tests.**

Run: `pytest tests/test_editorial_gates.py tests/test_gauntlet_skill.py tests/test_documentation_consistency.py tests/test_batch_skill.py -q`
Expected: PASS; legacy no-scope reviews remain strict, while new editorial-scope optional suggestions do not block or create retry cycles.

### Task 5: Implement content-free feedback recording with explicit opt-in

**Files:**
- Create: `docs/schemas/editorial-feedback.json`
- Create: `scripts/record_editorial_feedback.py`
- Create: `tests/test_editorial_feedback.py`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `.agents/skills/qa-draft/SKILL.md`

**Interfaces:**
- `validate_record(record: dict) -> dict` rejects absent consent, unexpected fields, invalid category codes, or any text/diff/source fields.
- `append_record(record: dict, destination: Path, *, explicit_opt_in: bool) -> bool` appends atomically only after explicit opt-in and returns `False` for an idempotent duplicate.
- Allowed persisted fields: generated `record_id`, `recorded_on`, `mode`, `categories`, and `general_rule` (max 180 characters); drafts, diffs, quotations, source URLs, names of people, and post performance are forbidden.

- [x] **Step 1: Write tests for no-consent/no-content behavior.**

```python
import pytest

from scripts.record_editorial_feedback import append_record, validate_record


def valid_feedback():
    return {
        "recorded_on": "2026-10-29",
        "mode": "author_material",
        "categories": ["overcompression", "structure_drift"],
        "general_rule": "Develop the argument before applying the character limit.",
    }


def test_feedback_is_not_written_without_explicit_opt_in(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    with pytest.raises(PermissionError):
        append_record(valid_feedback(), destination, explicit_opt_in=False)
    assert not destination.exists()


def test_feedback_rejects_draft_or_diff_fields():
    record = {**valid_feedback(), "draft_text": "private post text"}
    with pytest.raises(ValueError, match="unexpected fields"):
        validate_record(record)


def test_opted_in_record_contains_only_allowed_metadata(tmp_path):
    destination = tmp_path / "editorial-feedback.yaml"
    append_record(valid_feedback(), destination, explicit_opt_in=True)
    saved = destination.read_text(encoding="utf-8")
    assert "draft_text" not in saved
    assert "diff" not in saved
    assert "overcompression" in saved
```

- [x] **Step 2: Run the test file and confirm it fails because the recorder is absent.**

Run: `pytest tests/test_editorial_feedback.py -q`
Expected: collection failure for missing `scripts.record_editorial_feedback`.

- [x] **Step 3: Add the strict feedback schema.**

Create `docs/schemas/editorial-feedback.json` with this complete schema. `additionalProperties: false` prevents draft text or diff fields from being accepted.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Editorial Feedback Opt-in Record",
  "type": "object",
  "additionalProperties": false,
  "required": ["recorded_on", "mode", "categories", "general_rule"],
  "properties": {
    "recorded_on": {"type": "string", "format": "date"},
    "mode": {"type": "string", "enum": ["author_material", "topic_batch"]},
    "categories": {
      "type": "array",
      "minItems": 1,
      "uniqueItems": true,
      "items": {
        "type": "string",
        "enum": [
          "missing_context", "weak_source", "overcompression", "structure_drift",
          "voice_generic", "causal_gap", "unsupported_inference", "repetition", "other"
        ]
      }
    },
    "general_rule": {"type": "string", "minLength": 1, "maxLength": 180}
  }
}
```

- [x] **Step 4: Implement the recorder with atomic writes.**

Create `scripts/record_editorial_feedback.py` with the following complete implementation. The skill first shows the exact categories and generalized rule it proposes to store and asks the author to confirm that record. The caller supplies that metadata as JSON on standard input; the command must receive `--confirm-opt-in` only after the author explicitly agrees. Records use a stable digest for idempotence, reject any fields outside the schema, and are written atomically.

```python
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import yaml


INPUT_FIELDS = {"recorded_on", "mode", "categories", "general_rule"}
RECORD_FIELDS = INPUT_FIELDS | {"record_id"}
MODES = {"author_material", "topic_batch"}
CATEGORIES = {
    "missing_context",
    "weak_source",
    "overcompression",
    "structure_drift",
    "voice_generic",
    "causal_gap",
    "unsupported_inference",
    "repetition",
    "other",
}


def validate_record(record: object) -> dict:
    if not isinstance(record, dict) or set(record) != INPUT_FIELDS:
        raise ValueError("record fields must match the content-free feedback schema")
    try:
        date.fromisoformat(record["recorded_on"])
    except (TypeError, ValueError) as error:
        raise ValueError("recorded_on must be an ISO date") from error
    if not isinstance(record["mode"], str) or record["mode"] not in MODES:
        raise ValueError("mode must be author_material or topic_batch")
    categories = record["categories"]
    if (
        not isinstance(categories, list)
        or not categories
        or any(not isinstance(item, str) or item not in CATEGORIES for item in categories)
    ):
        raise ValueError("categories must be a non-empty unique list of allowed codes")
    if len(categories) != len(set(categories)):
        raise ValueError("categories must be a non-empty unique list of allowed codes")
    rule = record["general_rule"]
    if (
        not isinstance(rule, str)
        or not rule.strip()
        or len(rule) > 180
        or "\n" in rule
        or "\r" in rule
    ):
        raise ValueError("general_rule must be one concise line of at most 180 characters")
    return {
        "recorded_on": record["recorded_on"],
        "mode": record["mode"],
        "categories": list(categories),
        "general_rule": rule.strip(),
    }


def append_record(record: object, destination: Path, *, explicit_opt_in: bool) -> bool:
    if explicit_opt_in is not True:
        raise PermissionError("explicit author opt-in is required")
    normalized = validate_record(record)
    digest_payload = json.dumps(normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")
    record_id = "ef_" + hashlib.sha256(digest_payload).hexdigest()[:16]
    item = {"record_id": record_id, **normalized}

    destination = Path(destination)
    if destination.exists():
        existing = yaml.safe_load(destination.read_text(encoding="utf-8"))
        if (
            not isinstance(existing, dict)
            or set(existing) != {"schema_version", "records"}
            or existing.get("schema_version") != 1
            or not isinstance(existing.get("records"), list)
        ):
            raise ValueError("feedback audit has an invalid schema")
        records = existing["records"]
        if any(not isinstance(old, dict) or set(old) != RECORD_FIELDS for old in records):
            raise ValueError("feedback audit contains a non-permitted record")
        if any(old.get("record_id") == record_id for old in records):
            return False
    else:
        records = []

    records.append(item)
    document = {"schema_version": 1, "records": records}
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            yaml.safe_dump(document, temporary, allow_unicode=True, sort_keys=False)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Append an explicitly authorized, content-free editorial feedback record.")
    parser.add_argument("--confirm-opt-in", action="store_true")
    args = parser.parse_args()
    if not args.confirm_opt_in:
        parser.error("--confirm-opt-in is required after explicit author consent")
    try:
        record = json.load(sys.stdin)
        destination = Path("research/audits/editorial-feedback.yaml")
        added = append_record(record, destination, explicit_opt_in=True)
    except (OSError, ValueError, PermissionError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print("record added" if added else "duplicate record ignored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Privacy hardening: reject obvious URLs, email/contact identifiers, and quoted text in `general_rule`; validate all existing audit records before appending so an unsafe/corrupt record is not propagated. The CLI must be tested both without and with `--confirm-opt-in`, always in a temporary working directory.

- [x] **Step 5: Run privacy and opt-in tests.**

Run: `pytest tests/test_editorial_feedback.py -q`
Expected: PASS; absent consent creates no file, extra text/identifier fields are rejected, and only permitted metadata is appended atomically after confirmation.

### Task 6: Run the four-case pilot and produce an evidence-based decision

**Status:** waiting for author input: select/provide the four comparable cases. No per-case labels, pilot report, or audit file may be written until the required previews are shown and explicitly approved.

**Files:**
- Create only after explicit opt-in: `research/audits/editorial-feedback.yaml`
- Create only after explicit opt-in: `research/audits/editorial-quality-pilot.yaml`

**Interfaces:**
- Consumes the new research, structure, compression, review, and optional feedback behavior.
- Produces a comparison report; it never modifies source weights automatically.
- `editorial-quality-pilot.yaml` has `schema_version`, `pilot_id` (`pilot_` plus the first 12 hex characters of the frozen metadata-manifest SHA-256), four `cases`, and `conclusions`. Each case contains only: `case_id` (`case_story`, `decision`, `metric`, `author_draft`), `mode`, `structure`, `target_region`, `query_languages`, `source_classes`, `counter_search_run`, `unavailable_categories`, `claims_total`, `claims_traced`, `author_correction_categories`, `substantive_correction_count`, `review_cycles`, and `final_characters`. No draft, evidence text, source URL, or diff is included.
- `conclusions` reports `structure_library`, `source_coverage`, `enrich_then_cut`, and `review_scopes`, each as `keep`, `adjust`, `worse`, or `inconclusive`, plus permitted category counts only.

- [ ] Choose four tasks with the author: case narrative, decision under uncertainty, metric analysis, and an integral author draft. Use identical inputs and evidence when replaying current and proposed workflows; do not use a newly searched evidence set for only one side. Build the frozen manifest only from case IDs, mode, selected structure, target region, source classes, and evidence counts; exclude draft text and URLs. Derive `pilot_id` as `pilot_` plus the first 12 hex characters of SHA-256 over that manifest, so a repeat of the same metadata sample is idempotent.
- [ ] Select positive reference posts from `content/published/` and at least one known high-rework case if an original/approved pair exists. If no pair is verifiable, state that the baseline is qualitative.
- [ ] Score evidence traceability, preserved structure, coverage, fit of narrative mode, substantive author corrections, and final length. Do not treat engagement as the primary quality metric.
- [ ] Ask for explicit opt-in before writing any per-case learning labels. If declined, keep case data in-session and do not create an audit file.
- [ ] Write aggregate pilot outcomes only after explicit author approval; include the frozen `pilot_id`, category-level corrections, structure/source coverage metrics, and verdicts, never draft text or diffs.
- [ ] Recommend `keep`, `adjust`, or `inconclusive` for each design hypothesis. Changing `config/scoring.yaml` remains a separate human-approved experiment.

### Task 7: Documentation reconciliation and full verification

**Files:**
- Validate: `AGENTS.md`, `README.md`, `mapa.md`, `docs/fluxo-operacao.md`, `.agents/skills/run-editorial-batch/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`, `.agents/skills/publicar-linkedin/SKILL.md`, and every file changed in Tasks 1–6.

- [ ] Search active contracts for obsolete claims that every post requires four beats, a question ending, a 3,000-character development draft, all 14 criteria as blockers in editorial scope, or source weights that are not applied.
- [ ] Preserve: `run-editorial-batch` selects only eligible backlog topics; `develop-author-material` stays outside backlog; approval remains human; publication remains Block 3; no topic or backlog mutation for author material.
- [ ] Run: `pytest tests/test_research_source_policy.py tests/test_editorial_quality_contract.py tests/test_editorial_feedback.py tests/test_editorial_gates.py tests/test_gauntlet_skill.py tests/test_documentation_consistency.py tests/test_batch_skill.py tests/test_canonical_research_flow.py tests/test_editorial_context_budget.py -q`
  Expected: PASS.
- [ ] Run: `pytest -q`
  Expected: PASS; no scheduling, browser, backlog, or publication behavior changes.
- [ ] Run: `git diff --check`; inspect `git status --short` and `git diff --stat`. Stage/commit nothing unless the author explicitly asks.
- [ ] Run one final independent QA review of the full diff against the approved spec, with original contracts and regression outputs available. Classify findings as objective blocker or optional suggestion; resolve blockers, then repeat targeted and full tests before reporting completion.

## Rollout and rollback

Roll out the source policy, narrative library, and two-stage writing contracts first; then scoped reviews with legacy `review_scope` defaulting to `strict`; then the opt-in recorder. If the pilot shows optional suggestions are being lost or factual blockers are misclassified, revert only the relevant scope mapping while preserving legacy strict behavior. Do not roll back to universal four-beat/question rules as a shortcut.
