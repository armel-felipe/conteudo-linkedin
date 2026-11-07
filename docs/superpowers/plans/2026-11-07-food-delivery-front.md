# Food Delivery Editorial Front Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a dedicated Food delivery and platforms editorial front that guides discovery and research from Brazilian news through business/operational levers, contextualized global benchmarks, and evidence-based commentary.

**Architecture:** Add `food_delivery` as a sixth configured front while preserving `logistica_last_mile_cx`. Update the discovery and research skill contracts to apply its questions, and update the existing pillar-label and hashtag fallback mappings so the new key renders consistently in existing artifacts.

**Tech Stack:** YAML configuration, Markdown skill/README documentation, Python, pytest.

## Global Constraints

- Keep `logistica_last_mile_cx` and all existing fronts unchanged.
- Cover iFood, 99Food, Keeta, Rappi, related ecosystem participants in Brazil, and global benchmarks even when they do not operate in Brazil.
- Compare context, mechanism, and evidence; do not presume a practice transfers between markets.
- Keep novelty/diversity gates, scoring, backlog selection, and editorial/publishing flow unchanged.
- Keep research claims and benchmark results traceable to verifiable sources.

---

## File map

- `config/frentes.yaml` — declare the new front, priority 9, search keywords, research questions, and exploratory questions.
- `.agents/skills/discover-signals/SKILL.md` — direct signal discovery to apply configured research questions and require separate `food_delivery_analysis` fields for fact, source interpretation, and hypothesis.
- `.agents/skills/research-topic/SKILL.md` — direct topic research to answer the new front's configured research questions.
- `scripts/generate_topics_html.py` — map the new pillar key to its human-readable label in topic HTML.
- `hashtags.py` — provide domain-specific fallback hashtags when food-delivery sources provide none.
- `README.md` — update the invocation text from five fronts to six.
- `tests/test_food_delivery_front.py` — validate the new front's required configuration and analysis sequence.
- `tests/test_topics_html_contract.py` — test the new pillar label in generated HTML.
- `tests/test_hashtags.py` — test fallback hashtags for the new pillar.

## Task 1: Add and validate the new front configuration

**Files:**
- Modify: `config/frentes.yaml`
- Create: `tests/test_food_delivery_front.py`

- [x] **Step 1: Write failing configuration contract tests**

Create `tests/test_food_delivery_front.py`:

```python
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
```

- [x] **Step 2: Run the contract tests and confirm RED**

Run: `pytest tests/test_food_delivery_front.py -q`

Expected: FAIL because `food_delivery` is not yet present in `config/frentes.yaml`.

- [x] **Step 3: Add the configured front**

Append a new top-level `food_delivery` entry under `frentes:` in `config/frentes.yaml`, leaving all existing entries untouched. Set its name to `Food delivery e plataformas`, priority to `9`, and include these keyword groups:

```yaml
  food_delivery:
    name: Food delivery e plataformas
    priority: 9
    keywords:
      - iFood Brazil food delivery
      - 99Food Brazil marketplace delivery
      - Keeta Brazil food delivery Meituan
      - Rappi Brazil food delivery
      - DoorDash marketplace unit economics delivery
      - Meituan food delivery local density incentives
      - GrabFood delivery operations marketplace
      - Deliveroo marketplace restaurant economics
      - food delivery restaurant commissions promotions coupons
      - food delivery advertising subscriptions monetization
      - food delivery courier incentives fulfillment logistics
      - food delivery market entry local supply demand density
    research_questions:
      - "O que aconteceu e qual evidência confirma a mudança?"
      - "Qual empresa, mercado e participantes são afetados?"
      - "Qual alavanca de negócio ou operação está sendo acionada e por qual mecanismo?"
      - "Que benchmark global oferece comparação útil, em que contexto, com quais resultados e limitações?"
      - "O que é comparável ou diferente no Brasil, e que comentário analítico os fatos sustentam?"
    exploratory_questions:
      - "Onde crescimento e margem entram em conflito no food delivery?"
      - "Quando subsídios e incentivos geram retenção, e quando apenas compram volume temporário?"
      - "Que custo operacional ou efeito sobre restaurantes e entregadores fica invisível na promessa de conveniência?"
      - "Que prática de um benchmark global falhou ou precisou ser adaptada em outro mercado?"
      - "Como escala e densidade local afetam preço, qualidade e confiabilidade do serviço?"
```

- [x] **Step 4: Run the contract tests and confirm GREEN**

Run: `pytest tests/test_food_delivery_front.py tests/test_diversity.py -q`

Expected: PASS; the existing exploratory-question loader accepts all configured fronts.

- [x] **Step 5: Commit the configuration and tests**

```bash
git add config/frentes.yaml tests/test_food_delivery_front.py
git commit -m "feat: add food delivery editorial front"
```

## Task 2: Apply the new research questions in discovery and topic research

**Files:**
- Modify: `.agents/skills/discover-signals/SKILL.md:31`
- Modify: `.agents/skills/research-topic/SKILL.md:128-131`
- Modify: `README.md:42`
- Modify: `tests/test_food_delivery_front.py`

- [x] **Step 1: Write failing assertions for the research contract**

Extend `test_discovery_and_research_contracts_apply_food_delivery_lens` to assert:

```python
assert "exigir evidência para o acontecimento brasileiro" in discovery
assert "fato reportado, interpretação da fonte e hipótese de análise" in discovery
assert "food_delivery_analysis:" in discovery
assert "reported_fact:" in discovery
assert "source_interpretation:" in discovery
assert "analysis_hypothesis:" in discovery
assert "comparar citando contexto, resultados e limitações" in research
assert "não podem preencher lacunas de evidência do caso brasileiro" in research
assert "explicitar o que é e não é comparável ao Brasil" in research
```

- [x] **Step 2: Run the contract test and confirm RED**

Run: `pytest tests/test_food_delivery_front.py::test_discovery_and_research_contracts_apply_food_delivery_lens -q`

Expected: FAIL because discovery does not yet provide the food-delivery evidence schema.

- [x] **Step 3: Update discovery instructions and Signal format**

Apply each front's configured `research_questions` when evaluating signals. For `food_delivery`, require evidence of the Brazilian event and keep global benchmarks separate. Add the following object to the Signal YAML format, required only for signals tagged with `food_delivery`; state that hypotheses are not evidence:

```yaml
food_delivery_analysis:
  reported_fact: "Fato reportado pela fonte, sem acrescentar inferências."
  source_interpretation: "Interpretação ou enquadramento atribuído explicitamente à fonte."
  analysis_hypothesis: "Hipótese analítica a testar; não apresentar como fato."
```

- [x] **Step 4: Update topic research instructions**

Apply configured `research_questions` for any selected front. For `food_delivery`, require Brazilian event/outcome evidence to be recorded separately from global benchmark evidence; do not let benchmarks fill Brazil evidence gaps; identify the mechanism and discuss benchmark context/results/limits and what is or is not comparable to Brazil. Keep the existing instruction to answer every configured research question.

- [x] **Step 5: Update the README invocation count**

In `README.md`, change the discovery invocation in the “Descobrir sinais” row from “cinco frentes” to “seis frentes”; do not change the per-front collection contract.

- [x] **Step 6: Verify the documentation and front contract**

Run: `pytest tests/test_food_delivery_front.py tests/test_diversity.py -q`

Expected: PASS. Manually verify both skill instructions distinguish Brazilian evidence from global comparisons and the README says six fronts.

- [x] **Step 7: Commit the research-contract updates**

```bash
git add .agents/skills/discover-signals/SKILL.md .agents/skills/research-topic/SKILL.md README.md tests/test_food_delivery_front.py
git commit -m "docs: apply food delivery research lens"
```

## Task 3: Render the new pillar consistently in topic artifacts and hashtags

**Files:**
- Modify: `scripts/generate_topics_html.py:27-33`
- Modify: `hashtags.py:60-66`
- Modify: `tests/test_topics_html_contract.py`
- Modify: `tests/test_hashtags.py`

- [x] **Step 1: Add failing tests for the pillar label and fallback tags**

In `tests/test_topics_html_contract.py`, add:

```python
def test_html_uses_food_delivery_pillar_label(tmp_path):
    source = tmp_path / "food-delivery.yaml"
    source.write_text(
        "topics:\n"
        "- id: t-food\n"
        "  title: Delivery\n"
        "  status: candidate\n"
        "  pillars: [food_delivery]\n"
        "  scores: {total: 80}\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["python", "scripts/generate_topics_html.py", str(source)],
        cwd=ROOT,
        check=True,
    )
    assert "Food delivery e plataformas" in source.with_suffix(".html").read_text(
        encoding="utf-8"
    )
```

In `tests/test_hashtags.py`, add:

```python
def test_food_delivery_pillar_has_domain_specific_fallback_tags():
    tags = fallback_hashtags(
        {"title": "Estratégia do setor", "pillars": ["food_delivery"]},
        {},
    )
    values = {item["tag"] for item in tags}

    assert {"#FoodDelivery", "#Marketplaces", "#EconomiaDePlataformas"} <= values
    assert "#IAAplicada" not in values
```

- [x] **Step 2: Run targeted tests and confirm RED**

Run: `pytest tests/test_topics_html_contract.py tests/test_hashtags.py -q`

Expected: at least the new label and hashtag assertions fail because `food_delivery` has no mapping yet.

- [x] **Step 3: Add the mappings**

In `scripts/generate_topics_html.py`, add `"food_delivery": "Food delivery e plataformas"` to `PILLAR_LABELS`.

In `hashtags.py`, add a `food_delivery` entry to `PILLAR_TAGS` with food-delivery-specific fallback tags, for example `FoodDelivery`, `Marketplaces`, and `EconomiaDePlataformas`.

- [x] **Step 4: Run related tests and confirm GREEN**

Run: `pytest tests/test_topics_html_contract.py tests/test_hashtags.py -q`

Expected: PASS.

- [x] **Step 5: Commit artifact mappings and tests**

```bash
git add scripts/generate_topics_html.py hashtags.py tests/test_topics_html_contract.py tests/test_hashtags.py
git commit -m "feat: render food delivery pillar consistently"
```

## Final verification

- [x] Run: `pytest tests/test_food_delivery_front.py tests/test_diversity.py tests/test_topics_html_contract.py tests/test_hashtags.py -q`
- [x] Run: `python -c 'import yaml; yaml.safe_load(open("config/frentes.yaml", encoding="utf-8"))'`
- [x] Confirm `git diff --check` reports no whitespace errors.
- [x] Confirm novelty/diversity scoring, backlog contents, and publishing behavior were not changed by this implementation.

## Self-review

- **Spec coverage:** The configuration and sequence of questions are tested in Task 1; discovery and research behavior are updated in Task 2; the HTML label and hashtag fallback are covered in Task 3. Existing logistics, scoring, gates, backlog, and publishing behavior are explicitly preserved.
- **Placeholder scan:** No TODO/TBD instructions; each implementation step names concrete files, content, and commands.
- **Type consistency:** No runtime interfaces or Python function signatures are introduced or changed.
