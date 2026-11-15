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
