from pathlib import Path
import json
import re

from gauntlet_loop import run_gauntlet, validate_review, validate_editorial_evidence


ROOT = Path(__file__).parents[1]
NORMATIVE_CRITERIA = (
    "clareza",
    "força da abertura",
    "originalidade",
    "credibilidade",
    "uso de evidências",
    "risco de alucinação",
    "tom humano",
    "densidade",
    "relevância",
    "consistência com a voz do autor",
    "estrutura obrigatória",
    "pergunta final",
    "tamanho editorial",
    "rastreabilidade das fontes",
)


def read_contract(path):
    return (ROOT / path).read_text()


def test_research_and_write_contracts_require_quality_gates():
    research = read_contract(".agents/skills/research-topic/SKILL.md")
    write = read_contract(".agents/skills/write-post/SKILL.md")
    guide = read_contract("docs/guia-escrita.md")

    assert "duas fontes independentes" in research
    assert "conexão" in research
    # O write-post delega as regras editoriais à fonte única; o gate 9/10 vive no guia.
    assert "docs/guia-escrita.md" in write
    assert "9/10" in guide
    assert "li-human-pt" in write


def test_post_uses_exact_normative_criteria_in_order():
    # A ordem canônica dos 14 critérios é imposta pelo schema e pelo gauntlet,
    # não duplicada em markdown. O write-post referencia a fonte única.
    schema = json.loads(read_contract("docs/schemas/gauntlet-review.json"))
    enum = schema["properties"]["criteria"]["propertyNames"]["enum"]
    assert tuple(enum) == NORMATIVE_CRITERIA

    write = read_contract(".agents/skills/write-post/SKILL.md")
    assert "docs/guia-escrita.md" in write
    assert "docs/schemas/gauntlet-review.json" in write


def review(criteria=None, **overrides):
    payload = {
        "decision": "approved",
        "coverage": 1.0,
        "criteria": {name: 10 for name in NORMATIVE_CRITERIA} if criteria is None else criteria,
        "hard_failures": [],
        "feedback": [],
        "artifact": "content/drafts/topic.md",
    }
    payload.update(overrides)
    return payload


def test_validate_review_accepts_the_complete_normative_criteria_set():
    result = validate_review(review())
    assert result["valid"] is True
    assert result["quality_feedback"] == []


def test_legacy_review_without_scope_keeps_the_strict_gate():
    payload = review()
    payload["criteria"]["tom humano"] = 8
    result = validate_review(payload)
    assert result["valid"] is True
    assert result["quality_feedback"] == ["tom humano"]
    assert result["review_scope"] == "strict"
    assert result["gate_passed"] is False


def test_factual_scope_ignores_style_score_but_gates_source_traceability():
    payload = review(review_scope="factual")
    payload["criteria"]["força da abertura"] = 6
    result = validate_review(payload)
    assert result["gate_passed"] is True
    assert result["quality_feedback"] == []

    payload["criteria"]["rastreabilidade das fontes"] = 8
    result = validate_review(payload)
    assert result["gate_passed"] is False
    assert "rastreabilidade das fontes" in result["quality_feedback"]


def test_factual_evidence_feedback_cannot_be_optional():
    payload = review(
        review_scope="factual",
        feedback=[{
            "criterion": "rastreabilidade das fontes",
            "message": "A afirmação principal não tem fonte rastreável.",
            "kind": "optional_suggestion",
        }],
    )
    payload["criteria"]["rastreabilidade das fontes"] = 8
    result = validate_review(payload)
    assert result["valid"] is False
    assert "factual evidence feedback must be required_fix" in result["errors"]


def test_factual_low_scores_require_required_fix_for_every_failed_criterion():
    payload = review(
        review_scope="factual",
        decision="feedback",
        criteria={
            **{name: 10 for name in NORMATIVE_CRITERIA},
            "uso de evidências": 8,
            "risco de alucinação": 8,
        },
        feedback=[{
            "criterion": "uso de evidências",
            "message": "A afirmação material precisa de uma fonte primária.",
            "kind": "required_fix",
        }],
    )

    result = validate_review(payload)

    assert result["valid"] is False
    assert any("risco de alucinação" in error for error in result["errors"])


def test_low_coverage_requires_a_required_fix_matching_a_declared_gap():
    payload = review(
        review_scope="factual",
        decision="feedback",
        coverage=0.90,
        coverage_gaps=["uso de evidências", "rastreabilidade das fontes"],
        feedback=[{
            "criterion": "credibilidade",
            "message": "Uma ressalva estilística poderia deixar o texto mais claro.",
            "kind": "required_fix",
        }],
    )

    result = validate_review(payload)

    assert result["valid"] is False
    assert any("coverage_gap" in error for error in result["errors"])


def test_editorial_optional_suggestion_passes_without_retry_payload(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft com uma conclusão clara.", encoding="utf-8")
        return "draft.md"

    def reviewer(path, feedback):
        result = review(artifact=path, review_scope="editorial")
        result["criteria"]["força da abertura"] = 7
        result["feedback"] = [{
            "criterion": "força da abertura",
            "message": "Uma abertura com dado local também poderia funcionar.",
            "kind": "optional_suggestion",
        }]
        return result

    result = run_gauntlet(executor, reviewer, artifact_path="draft.md", workspace_root=tmp_path)
    assert result["status"] == "approved"
    assert result["cycle_count"] == 1
    assert calls == [[]]


def test_editorial_low_score_requires_visible_feedback_without_retrying(tmp_path):
    payload = review(review_scope="editorial", decision="approved")
    payload["criteria"]["tom humano"] = 8
    missing_feedback = validate_review(payload)
    assert missing_feedback["valid"] is False

    payload["feedback"] = [{
        "criterion": "tom humano",
        "message": "A variação de ritmo pode deixar a voz mais natural.",
        "kind": "optional_suggestion",
    }]
    result = validate_review(payload)
    assert result["valid"] is True
    assert result["gate_passed"] is True
    assert result["quality_feedback"] == []

    artifact = tmp_path / "draft.md"
    executor_calls = []

    def executor(feedback):
        executor_calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    result = run_gauntlet(
        executor,
        lambda path, feedback: {**payload, "artifact": path},
        artifact_path="draft.md",
        workspace_root=tmp_path,
    )
    assert result["status"] == "approved"
    assert result["cycle_count"] == 1
    assert executor_calls == [[]]


def test_low_coverage_with_optional_only_feedback_blocks_without_retry(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    def reviewer(path, feedback):
        result = review(
            artifact=path,
            review_scope="editorial",
            coverage=0.90,
            coverage_gaps=["uso de evidências"],
        )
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


def test_low_coverage_with_unrelated_required_fix_blocks_without_retry(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    def reviewer(path, feedback):
        result = review(
            artifact=path,
            review_scope="editorial",
            coverage=0.90,
            coverage_gaps=["uso de evidências"],
        )
        result["feedback"] = [{
            "criterion": "força da abertura",
            "message": "Variar a abertura para melhorar o estilo.",
            "kind": "required_fix",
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


def test_low_coverage_retries_only_with_fix_for_declared_gap(tmp_path):
    artifact = tmp_path / "draft.md"
    calls = []
    reviews = iter([
        review(
            artifact="draft.md",
            review_scope="editorial",
            decision="feedback",
            coverage=0.90,
            coverage_gaps=["uso de evidências"],
            feedback=[{
                "criterion": "uso de evidências",
                "message": "Avalie o vínculo causal entre a afirmação e as fontes citadas.",
                "kind": "required_fix",
            }],
        ),
        review(artifact="draft.md", review_scope="editorial"),
    ])

    def executor(feedback):
        calls.append(feedback)
        artifact.write_text("Draft revisado.", encoding="utf-8")
        return "draft.md"

    result = run_gauntlet(
        executor,
        lambda path, feedback: next(reviews),
        artifact_path="draft.md",
        workspace_root=tmp_path,
    )
    assert result["status"] == "approved"
    assert result["cycle_count"] == 2
    assert len(calls) == 2


def test_scoped_low_coverage_requires_nonempty_normative_coverage_gaps():
    result = validate_review(review(
        review_scope="editorial",
        coverage=0.90,
        coverage_gaps=[],
    ))
    assert result["valid"] is False
    assert "scoped reviews below 0.99 coverage must declare coverage_gaps" in result["errors"]


def test_editorial_required_fix_retries_executor(tmp_path):
    artifact = "draft.md"
    calls = []
    reviews = iter([
        review(artifact=artifact, review_scope="editorial", decision="feedback", feedback=[{
            "criterion": "estrutura obrigatória",
            "message": "Um título explícito foi removido.",
            "kind": "required_fix",
        }]),
        review(artifact=artifact, review_scope="editorial"),
    ])

    def executor(feedback):
        calls.append(feedback)
        (tmp_path / artifact).write_text("Draft revisado.", encoding="utf-8")
        return artifact

    result = run_gauntlet(
        executor, lambda path, feedback: next(reviews), artifact_path=artifact,
        workspace_root=tmp_path,
    )
    assert result["status"] == "approved"
    assert result["cycle_count"] == 2
    assert calls[1][0]["kind"] == "required_fix"


def test_editorial_gate_rejects_perfect_but_generic_review():
    result = validate_editorial_evidence(
        review(),
        "# Draft\n\nUm texto longo o bastante para representar um artefato editorial.",
        "content/drafts/topic.md",
    )
    assert result["valid"] is False
    assert "evidence" in " ".join(result["errors"])


def test_editorial_gate_accepts_specific_context_and_causal_evidence():
    payload = review(
        evidence={
            "context": "O leitor opera delivery e precisa decidir entre custo e disponibilidade.",
            "causal_chain": "Desperdício reduz disponibilidade; medir a perda orienta a decisão.",
            "decision": "Definir um gate antes de escalar a solução.",
            "consequence": "Sem o gate, o fluxo pode trocar economia por risco operacional.",
            "limits": "A fonte descreve pesquisa, não escala comercial.",
            "anchors": ["O passo difícil vem depois."],
        }
    )
    result = validate_editorial_evidence(
        payload,
        "# Draft\n\nO passo difícil vem depois.",
        "content/drafts/topic.md",
    )
    assert result["valid"] is True


def test_validate_review_rejects_omitted_normative_criterion():
    criteria = {name: 10 for name in NORMATIVE_CRITERIA[:-1]}
    result = validate_review(review(criteria))
    assert result["valid"] is False
    assert result["terminal"] is True


def test_validate_review_rejects_extra_normative_criterion():
    criteria = {name: 10 for name in NORMATIVE_CRITERIA} | {"clareza_extra": 10}
    result = validate_review(review(criteria))
    assert result["valid"] is False
    assert result["terminal"] is True


def test_hard_failure_blocks_a_high_coverage_complete_review(tmp_path):
    artifact = "draft.md"
    (tmp_path / artifact).write_text("draft")

    result = run_gauntlet(
        lambda feedback: artifact,
        lambda artifact, feedback: review(
            artifact=artifact,
            hard_failures=["unsupported claim"],
        ),
        artifact_path=artifact,
        workspace_root=tmp_path,
    )

    assert result["status"] == "blocked"
    assert result["cycle_count"] == 1


def test_editorial_review_contract_is_structured_and_shared():
    schema = json.loads(read_contract("docs/schemas/gauntlet-review.json"))
    assert schema["required"] == [
        "decision",
        "coverage",
        "criteria",
        "hard_failures",
        "feedback",
        "artifact",
    ]
    assert schema["properties"]["decision"]["enum"] == ["approved", "feedback"]
    assert schema["properties"]["coverage"]["type"] == "number"
    assert schema["properties"]["coverage"]["minimum"] == 0
    assert schema["properties"]["coverage"]["maximum"] == 1
    assert "humanization" in schema["properties"]["review_scope"]["enum"]
    assert schema["properties"]["hard_failures"]["type"] == "array"
    assert schema["properties"]["feedback"]["type"] == "array"
    for path in (
        ".agents/skills/research-topic/SKILL.md",
        ".agents/skills/write-post/SKILL.md",
    ):
        contract = read_contract(path)
        assert "docs/schemas/gauntlet-review.json" in contract
        assert "hard_failures" in contract


def test_brief_contract_requires_all_research_gates():
    research = read_contract(".agents/skills/research-topic/SKILL.md")
    required = (
        "duas fontes independentes",
        "fonte primária",
        "research questions",
        "conexão explícita com a experiência profissional",
        "seção de limitações",
        "aprovação do Gauntlet",
    )
    assert all(item in research for item in required)


def test_humanization_uses_one_application_and_three_cycle_critical_gate():
    write = read_contract(".agents/skills/write-post/SKILL.md")
    assert "uma única aplicação" in write
    assert "humanize_gauntlet" in write
    assert "três ciclos totais" in write
    assert "review_scope: humanization" in write
    assert "10/10" in write
    assert "hard_failures" in write
    assert "hard_failures" in write and "bloqueiam" in write
