# Author-Origin Topics: Draft-to-QA Bridge

**Status:** proposed; awaiting author review. No workflow code or project contract has been changed by this spec.

## Problem

The existing author-material entry researches and revises a full draft, but intentionally stops before topic creation and QA. This conflicts with the intended workflow when the author explicitly says a supplied draft should become a LinkedIn post: the researched draft needs a topic identity so the existing human-approval and Block 3 scheduling contracts can recognize it.

## Goal

When the author explicitly converts an integral draft into a post, create an author-origin topic linked to that draft and allow it to proceed through human QA and ordinary scheduling. Preserve the normal discovery pipeline for topics found by keyword/signal research.

## Non-goals

- Do not convert every author draft, question, or partial consultation into a topic.
- Do not run keyword discovery, signal collection, clustering, opportunity scoring, add author-origin topics to `content/backlog.md`, or present them as Block 1 discovery candidates in the topics HTML.
- Do not bypass factual research, novelty/diversity gates, human QA, or Block 3 scheduling safeguards.
- Do not automatically approve, schedule, publish, or persist optional feedback learning.

## Trigger and data flow

1. The existing Modo B (partial consultation) remains conversation-only. Modo A (integral draft) remains conversation-only unless the author explicitly requests saving. Saving alone does not convert it to a topic; topic conversion requires explicit intent for the text to become a LinkedIn post.
2. For an explicit conversion, Modo A researches factual claims and context, builds the evidence record, preserves the author's thesis and structure by default, and completes its factual/editorial/humanization passes. This is the research for the author-origin topic; do not repeat the same research or run a second `write-post` pass after it has produced the final draft.
3. Run novelty and diversity checks using the resulting topic title, thesis, mechanism, context, actor and type of change against published/archived topics and applicable current candidates. These gates remain fail-closed. If either gate fails, record/report the blocker and do not make the topic eligible for QA or scheduling.
4. If the gates pass, create a topic record with `origin: author_material`, a stable topic ID, the author's selected pillar, central question, thesis, a `draft_file` pointer to the existing draft, a link to the evidence brief, valid novelty/diversity results, and `status: drafted`. Do not invent keyword signals or opportunity scores; author-origin records may have no signal IDs and do not count toward Block 1's five-topic discovery target.
5. Keep author-origin topics outside the discovery backlog. They are already researched and drafted, so they enter at the existing human-QA boundary, not `ready_for_research` and not `run-editorial-batch` selection.
6. Human QA follows the ordinary approval contract: explicit approval of the exact current text sets topic status `approved` and the file approval marker required by scheduling. A conversion or save request alone is not approval; an explicit instruction to schedule the exact final version can be recorded as the author's approval decision. Any later text edit invalidates that approval and requires a fresh QA decision.
7. After approval, Block 3 uses the normal slot, browser, confirmation, file-move, topic-status, and backlog-sync safeguards. No schedule is written before LinkedIn confirmation. Since the author-origin topic was never in the backlog, backlog synchronization must be idempotent and must not add it there.

## Topic and file identity

The scheduler and reconciliation currently derive `topic_id` from the draft filename stem. The author asked to preserve the existing draft file, so conversion must not rename or duplicate it. Assign a canonical author-origin ID such as `topic_author_<YYYYMMDD>_<slug>` and store the exact existing `draft_file` path in the topic record. Add one shared, fail-closed resolver for the association and use it in QA, `hashtags.py`, `linkedin_scheduling.py`, `scheduling_slots.py`, `scheduling_registry.py`, `scheduling_reconciliation.py`, and post-schedule movement instead of assuming `path.stem == topic_id`. Legacy topic posts without `draft_file` keep the existing stem-based behavior. The association must be unique and validated; missing, stale or ambiguous paths fail closed. After Block 3 moves the file, update the topic's `draft_file` to the new `content/published/` path; the topic ID remains stable. The draft body and original filename remain unchanged during conversion.

Author-origin metadata belongs in the topic YAML record; the post body remains the author's draft plus its reviewed sources. The evidence brief is persisted only as part of the explicitly requested conversion, not for an ordinary Modo A conversation response. The draft file and brief must not duplicate raw content in topic metadata.

## Gates and statuses

- `novelty.verdict` remains `new` or `revisited` with its required evidence; `duplicate` and missing/invalid novelty block.
- Diversity uses the configured minimum and records nearest topics, overlaps, dimensions and rationale. A rejected author-origin topic is not silently promoted or re-evaluated in the same conversion.
- A passing author-origin topic transitions directly to `drafted`, because Modo A has already completed research and generated the draft. It does not receive a fabricated `discovered`, `clustered`, `candidate` or `ready_for_research` history.
- QA and publication remain human-gated. A draft without its matching topic/status cannot be approved or scheduled.
- Hashtags for the eventual approved author-origin topic use the existing topic hashtag rules; when no signal-source hashtags exist, any fallback must be derived from the topic's mechanism/pillar and its origin recorded.

## Failure handling

- If the author has not explicitly requested conversion, do not create a topic or file.
- If research is incomplete, retain the ordinary author-material response and do not create a schedulable topic.
- If novelty/diversity fails, leave the topic blocked with reasons; do not add it to the backlog or move the draft to `published/`.
- If topic association, topic write, approval marker or scheduling check fails, stop before the next stage and preserve the current draft state.

## Acceptance tests

1. Modo B and unconverted Modo A create no topic, backlog entry, approved marker or schedule.
2. Explicitly converted Modo A creates one author-origin topic linked to the same content, with no fabricated signal IDs or keyword-search claims.
3. The author-origin topic passes novelty/diversity before entering `drafted`; either failed gate blocks QA/scheduling and gives a reason.
4. Conversion preserves the original filename and body, records a unique `draft_file` association, and fails closed on missing, stale or ambiguous topic/file links.
5. QA, hashtag generation, slot validation, registry, reconciliation and post-schedule move resolve the author-origin topic through `draft_file`; legacy topic files continue to resolve by filename stem.
6. The existing QA path can approve the author-origin topic only after explicit human approval; scheduling and reconciliation resolve the associated file without requiring its filename stem to equal the topic ID.
7. Block 3 still enforces valid slots, authenticated browser confirmation, approval, marker registration, move, published status and a passing backlog check; no source weights or discovery quotas change.
8. Existing topic-batch selection, five-topic discovery goal, novelty/diversity gates and `run-editorial-batch` checkpoint behavior remain unchanged.

## Current-post conversion scope

The current saved draft is not converted as part of writing this design. After the author approves this spec and the implementation is complete, conversion can create its author-origin topic, run the gates, and continue to QA while preserving the existing filename and text. Because the text has been edited since the earlier scheduling request, the author must confirm the current version at QA before scheduling.
