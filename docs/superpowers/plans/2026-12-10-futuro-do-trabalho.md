# Futuro do Trabalho Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reusable `futuro_do_trabalho` editorial front and use it as the primary pillar for the 2027 labour-market contribution.

**Architecture:** Keep the taxonomy in the existing YAML configuration. Define discovery and research guidance in `config/frentes.yaml`, mirror the new key in `config/authors.yaml`, and cover both configuration shape and editorial scope with pytest.

**Tech Stack:** YAML, Python, pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-futuro-do-trabalho-design.md`

## Global Constraints

- Do not change pipeline behavior or migrate existing topics.
- Use `futuro_do_trabalho` as the primary pillar for the 2027 labour-market post.
- Keep `ia_aplicada` as an optional secondary pillar when AI is central to a topic.
- Keep the new key aligned across `config/frentes.yaml` and `config/authors.yaml`.

## Review Focus

- Themes must cover employment, skills, hiring, talent development and work design, not only AI adoption.
- The configuration must parse and expose valid research and exploratory questions.
- No existing front or topic should change.

---

### Task 1: Add the Future of Work editorial front

**Files:**
- Modify: `config/frentes.yaml`
- Modify: `config/authors.yaml`
- Modify: `README.md`
- Modify: `tests/test_food_delivery_front.py`
- Create: `tests/test_future_of_work_front.py`

**Interfaces:**
- Consumes: Existing front configuration format and YAML author-pillar mapping.
- Produces: `frentes.futuro_do_trabalho` with `name`, `priority`, `keywords`, `research_questions`, and `exploratory_questions`; an `authors.futuro_do_trabalho` list matching existing entries.

- [x] **Step 1: Write failing configuration tests**

Add tests asserting the new front is named `Futuro do trabalho`, has priority `8`, covers employment, skills, hiring and work design in its keywords, includes at least five research questions and four exploratory questions, and has only question-terminated exploratory prompts. Assert the author config contains the matching key.

Update the existing discovery documentation consistency test to expect seven fronts.

- [x] **Step 2: Run the focused tests and verify they fail**

Run: `pytest tests/test_future_of_work_front.py -q`
Expected: FAIL because the new front and author key do not yet exist.

- [x] **Step 3: Add the front and author key**

In `config/frentes.yaml`, add `futuro_do_trabalho` with name `Futuro do trabalho`, priority `8`, keywords spanning labour-market outlook, occupations, skills, hiring, talent development and work redesign, plus research and exploratory questions that keep employer forecasts distinct from observed outcomes.

In `config/authors.yaml`, add `futuro_do_trabalho` using the existing empty author-entry shape.

- [x] **Step 4: Update the documented front count**

In `README.md`, change the discovery invocation to refer to the seven editorial fronts; do not change discovery behavior or the per-front collection contract.

- [x] **Step 5: Run focused and relevant tests**

Run: `pytest tests/test_future_of_work_front.py tests/test_food_delivery_front.py tests/test_diversity.py -q`
Expected: PASS with no failures.

The current contribution will use this front as its primary pillar when its author-origin topic is converted after the separate novelty/diversity and conversion-confirmation gates.

