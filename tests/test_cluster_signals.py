import pytest
import yaml

from cluster_signals import cluster_signals, load_signals


def signal(signal_id, title, pillar, side_a, side_b):
    return {
        "id": signal_id,
        "title": title,
        "pillars": [pillar],
        "debate": {"side_a": side_a, "side_b": side_b},
        "evidence": ["source evidence"],
    }


def test_groups_signals_by_pillar_and_preserves_fields():
    clusters = cluster_signals([
        signal("s1", "ERP e workflow", "ia_aplicada", "integrar", "substituir"),
        signal("s2", "Agentes e workflow", "ia_aplicada", "integrar", "substituir"),
    ])
    assert len(clusters) == 1
    assert clusters[0]["signal_ids"] == ["s1", "s2"]
    assert clusters[0]["pillars"] == ["ia_aplicada"]
    assert clusters[0]["signals"][0]["evidence"] == ["source evidence"]


def test_empty_input_is_valid_and_duplicate_ids_fail():
    assert cluster_signals([]) == []
    item = signal("s1", "title", "pillar", "a", "b")
    with pytest.raises(ValueError, match="duplicate"):
        cluster_signals([item, item])


def test_missing_required_signal_fields_fail():
    with pytest.raises(ValueError, match="required"):
        cluster_signals([{"id": "s1", "title": "missing fields"}])


def test_load_signals_ignores_persisted_research_coverage(tmp_path):
    first = signal("s1", "ERP e workflow", "ia_aplicada", "integrar", "substituir")
    second = signal("s2", "Agentes e workflow", "ia_aplicada", "integrar", "substituir")
    coverage = {"runs": [{"run_id": "run-1", "executed_queries": [{"query": "q"}]}]}
    path = tmp_path / "signals.yaml"
    path.write_text(yaml.safe_dump({"research_coverage": coverage, "signals": [first, second]}), encoding="utf-8")

    loaded = load_signals(path)

    assert loaded == [first, second]
    assert len(cluster_signals(loaded)) == 1
    assert cluster_signals(loaded)[0]["signal_ids"] == ["s1", "s2"]
