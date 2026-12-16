import subprocess
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "archive_unapproved_topics.py"


def _write(root: Path, path: str, text: str) -> Path:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _run(root: Path, *, apply: bool = False) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, str(SCRIPT), "--root", str(root)]
    if apply:
        command.append("--apply")
    return subprocess.run(command, cwd=root, text=True, capture_output=True)


def _topics(path: Path) -> dict[str, dict]:
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))["topics"]
    return {row["id"]: row for row in rows}


def test_dry_run_reports_archive_plan_without_mutating_topics_or_drafts(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- {id: ready_1, title: Ready, status: ready_for_research}\n"
        "- {id: approved_1, title: Approved, status: approved}\n",
    )
    draft = _write(tmp_path, "content/drafts/ready_1.md", "pending draft\n")
    original_topics = topics_file.read_text(encoding="utf-8")

    result = _run(tmp_path)

    assert result.returncode == 0, result.stderr
    assert "ready_1" in result.stdout
    assert "approved_1" in result.stdout
    assert topics_file.read_text(encoding="utf-8") == original_topics
    assert draft.read_text(encoding="utf-8") == "pending draft\n"
    assert not (tmp_path / "content/arquived/ready_1.md").exists()


def test_apply_archives_all_nonterminal_topics_and_moves_registered_and_legacy_drafts(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- id: candidate_1\n  title: Candidate\n  status: candidate\n  evidence: preserved\n"
        "- id: revisited_1\n  title: Revisited\n  status: ready_for_research\n"
        "  novelty: {verdict: revisited, vs_published: [topic_old], delta: verified}\n"
        "  draft_file: content/drafts/custom-revisited.md\n"
        "- {id: drafted_1, title: Drafted, status: drafted}\n"
        "- {id: blocked_1, title: Blocked, status: blocked}\n"
        "- {id: duplicate_1, title: Duplicate, status: duplicate}\n"
        "- {id: archived_1, title: Archived, status: archived}\n"
        "- {id: approved_1, title: Approved, status: approved, draft_file: content/drafts/approved_1.md}\n"
        "- {id: published_1, title: Published, status: published}\n",
    )
    registered = _write(tmp_path, "content/drafts/custom-revisited.md", "revisited draft\n")
    legacy = _write(tmp_path, "content/drafts/drafted_1.md", "drafted post\n")
    approved = _write(tmp_path, "content/drafts/approved_1.md", "approved post\n")

    result = _run(tmp_path, apply=True)

    assert result.returncode == 0, result.stderr
    rows = _topics(topics_file)
    for topic_id in ("candidate_1", "revisited_1", "drafted_1", "blocked_1", "duplicate_1", "archived_1"):
        assert rows[topic_id]["status"] == "archived"
    assert rows["candidate_1"]["evidence"] == "preserved"
    assert rows["revisited_1"]["novelty"]["verdict"] == "revisited"
    assert rows["revisited_1"]["draft_file"] == "content/arquived/custom-revisited.md"
    assert rows["drafted_1"]["draft_file"] == "content/arquived/drafted_1.md"
    assert rows["approved_1"]["status"] == "approved"
    assert rows["approved_1"]["draft_file"] == "content/drafts/approved_1.md"
    assert rows["published_1"]["status"] == "published"
    assert not registered.exists()
    assert not legacy.exists()
    assert (tmp_path / "content/arquived/custom-revisited.md").read_text(encoding="utf-8") == "revisited draft\n"
    assert (tmp_path / "content/arquived/drafted_1.md").read_text(encoding="utf-8") == "drafted post\n"
    assert approved.read_text(encoding="utf-8") == "approved post\n"
    panel = tmp_path / "research/topics/conteudo_os.html"
    assert panel.is_file()
    panel_text = panel.read_text(encoding="utf-8")
    assert "Candidate" not in panel_text
    assert "Approved" not in panel_text
    assert "Published" not in panel_text


def test_apply_fails_closed_on_destination_collision_before_any_mutation(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- {id: draft_1, title: Draft, status: drafted}\n"
        "- {id: ready_1, title: Ready, status: ready_for_research}\n",
    )
    draft = _write(tmp_path, "content/drafts/draft_1.md", "source draft\n")
    _write(tmp_path, "content/arquived/draft_1.md", "do not overwrite\n")
    ready_before = topics_file.read_text(encoding="utf-8")
    archived_before = (tmp_path / "content/arquived/draft_1.md").read_text(encoding="utf-8")

    result = _run(tmp_path, apply=True)

    assert result.returncode != 0
    assert "destination already exists" in result.stderr.lower()
    assert draft.read_text(encoding="utf-8") == "source draft\n"
    assert topics_file.read_text(encoding="utf-8") == ready_before
    assert (tmp_path / "content/arquived/draft_1.md").read_text(encoding="utf-8") == archived_before


def test_apply_fails_closed_on_invalid_registered_draft_path(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- id: draft_1\n  title: Draft\n  status: drafted\n"
        "  draft_file: ../outside.md\n",
    )
    before = topics_file.read_text(encoding="utf-8")

    result = _run(tmp_path, apply=True)

    assert result.returncode != 0
    assert "draft_file" in result.stderr
    assert topics_file.read_text(encoding="utf-8") == before


def test_apply_fails_closed_on_ambiguous_draft_mapping(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- {id: first_1, title: First, status: drafted, draft_file: content/drafts/shared.md}\n"
        "- {id: second_1, title: Second, status: drafted, draft_file: content/drafts/shared.md}\n",
    )
    draft = _write(tmp_path, "content/drafts/shared.md", "shared draft\n")
    before = topics_file.read_text(encoding="utf-8")

    result = _run(tmp_path, apply=True)

    assert result.returncode != 0
    assert "ambiguous" in result.stderr.lower()
    assert topics_file.read_text(encoding="utf-8") == before
    assert draft.read_text(encoding="utf-8") == "shared draft\n"


def test_apply_fails_closed_on_missing_registered_draft_before_any_mutation(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n"
        "- {id: legacy_1, title: Legacy, status: drafted}\n"
        "- id: missing_1\n  title: Missing\n  status: drafted\n"
        "  draft_file: content/drafts/missing.md\n",
    )
    legacy_draft = _write(tmp_path, "content/drafts/legacy_1.md", "legacy draft\n")
    before = topics_file.read_text(encoding="utf-8")

    result = _run(tmp_path, apply=True)

    assert result.returncode != 0
    assert "does not exist" in result.stderr.lower()
    assert topics_file.read_text(encoding="utf-8") == before
    assert legacy_draft.read_text(encoding="utf-8") == "legacy draft\n"
    assert not (tmp_path / "content/arquived/legacy_1.md").exists()


def test_second_apply_is_idempotent(tmp_path):
    topics_file = _write(
        tmp_path,
        "research/topics/topics_2026-12-01.yaml",
        "topics:\n- {id: draft_1, title: Draft, status: drafted}\n",
    )
    _write(tmp_path, "content/drafts/draft_1.md", "draft\n")

    first = _run(tmp_path, apply=True)
    assert first.returncode == 0, first.stderr
    archived_file = tmp_path / "content/arquived/draft_1.md"
    archived_content = archived_file.read_text(encoding="utf-8")
    after_first = topics_file.read_text(encoding="utf-8")
    second = _run(tmp_path, apply=True)

    assert second.returncode == 0, second.stderr
    assert topics_file.read_text(encoding="utf-8") == after_first
    assert archived_file.read_text(encoding="utf-8") == archived_content
