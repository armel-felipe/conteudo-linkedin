import pytest
from pathlib import Path
import yaml

from research_source_policy import build_source_policy


ROOT = Path(__file__).resolve().parents[1]


def test_real_source_config_enables_manual_fallback_only_for_searchable_classes():
    config = yaml.safe_load((ROOT / "config/sources.yaml").read_text(encoding="utf-8"))["sources"]
    expected = {
        "news": True,
        "reports": True,
        "company_blogs": True,
        "google_search": True,
        "linkedin_public": True,
        "reddit": False,
        "hacker_news": False,
    }
    assert {name: item["manual_web_fallback"] for name, item in config.items()} == expected
    assert all("provider" in item["mapping_note"].lower() for item in config.values() if "grounding" in item["mapping_note"].lower())
    assert "publisher" in config["news"]["mapping_note"].lower()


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
