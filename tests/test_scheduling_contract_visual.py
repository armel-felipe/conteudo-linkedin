import pytest

from scheduling_contract import (
    can_register_timestamp,
    validate_dry_run_events,
    validate_receipt,
    validate_schedule_events,
)


BASE_EVENTS = [
    "approved_file",
    "markdown_converted",
    "browser_attempt",
    "screenshot",
    "visual_route",
]


def schedule_events(route="browser_native"):
    branches = {
        "orca_browser": ["orca_browser_attempt"],
        "browser_native": [],
        "agent_desktop": ["agent_desktop_attempt"],
        "playwright_mcp": ["playwright_mcp_attempt"],
        "playwright": ["playwright_attempt"],
    }
    return BASE_EVENTS + branches[route] + [
        "date_selected",
        "time_selected",
        "summary_confirmed",
        "advance",
        "final_preview_confirmed",
        "schedule",
        "confirmation",
        "scheduled_list_confirmed",
        "timestamp_registered",
    ]


def valid_receipt(**overrides):
    receipt = {
        "evidence_status": "real_existing_post",
        "route": "browser_native",
        "fallback": "none",
        "vision": "native",
        "vision_fallback_reason": None,
        "requested_timestamp": "2026-09-20T10:00 America/Sao_Paulo",
        "displayed_timestamp": "2026-09-20T10:00 America/Sao_Paulo",
        "date_selected": "pass",
        "time_selected": "pass",
        "summary": "pass",
        "preview": "pass",
        "confirmation": "pass",
        "scheduled_list": "pass",
        "timestamp_registered": "pass",
        "duplicate_created": False,
        "route_attempted": ["browser_native"],
        "browser_attempted": True,
        "route_reasons": {"browser_native": "visual inspection confirmed"},
        "observed_state": {"scheduled_list": "confirmed"},
        "verification_evidence": "scheduled list confirmed after visual route",
        "post_action_confirmation": "confirmed independently in scheduled list",
    }
    receipt.update(overrides)
    return receipt


@pytest.mark.parametrize(
    "route", ["orca_browser", "browser_native", "agent_desktop", "playwright_mcp"]
)
def test_visual_first_schedule_is_valid(route):
    assert validate_schedule_events(schedule_events(route), route) is True


def test_visual_first_schedule_does_not_require_playwright():
    assert "playwright_attempt" not in schedule_events("browser_native")
    assert validate_schedule_events(schedule_events("browser_native"), "browser_native") is True


def test_read_only_playwright_route_cannot_schedule():
    with pytest.raises(ValueError, match="read-only"):
        validate_schedule_events(schedule_events("playwright"), "playwright")


def test_receipt_accepts_browser_first_route_without_playwright():
    receipt = valid_receipt(playwright_attempted=False)
    assert validate_receipt(receipt) is True
    assert can_register_timestamp(
        True,
        True,
        receipt=receipt,
        summary="pass",
        requested_timestamp=receipt["requested_timestamp"],
        displayed_timestamp=receipt["displayed_timestamp"],
        timestamp_registered=True,
        failure_state=None,
    ) is True


def test_orca_browser_receipt_is_primary_route():
    receipt = valid_receipt(
        route="orca_browser",
        fallback="none",
        route_attempted=["orca_browser"],
        route_reasons={"orca_browser": "Orca tab confirmed"},
        orca_browser_attempted=True,
    )
    assert validate_receipt(receipt) is True


def test_agent_desktop_receipt_accepts_ordered_orca_and_native_fallbacks():
    receipt = valid_receipt(
        route="agent_desktop",
        fallback="agent_desktop",
        route_attempted=["orca_browser", "browser_native", "agent_desktop"],
        route_reasons={
            "orca_browser": "unavailable outside Orca session",
            "browser_native": "unavailable in this harness",
            "agent_desktop": "account confirmed and page inspected",
        },
        orca_browser_attempted=True,
        agent_desktop_attempted=True,
    )
    assert validate_receipt(receipt) is True


@pytest.mark.parametrize(
    "attempted",
    [
        ["orca_browser", "agent_desktop"],
        ["browser_native", "orca_browser", "agent_desktop"],
    ],
)
def test_receipt_rejects_skipped_or_reordered_orca_fallback(attempted):
    receipt = valid_receipt(
        route="agent_desktop",
        fallback="agent_desktop",
        route_attempted=attempted,
        route_reasons={
            "orca_browser": "unavailable",
            "browser_native": "unavailable",
            "agent_desktop": "account confirmed and page inspected",
        },
        orca_browser_attempted=True,
        agent_desktop_attempted=True,
    )
    with pytest.raises(ValueError, match="route order"):
        validate_receipt(receipt)


def test_orca_schedule_requires_orca_attempt_event():
    events = schedule_events("orca_browser")
    events.remove("orca_browser_attempt")
    with pytest.raises(ValueError, match="event sequence"):
        validate_schedule_events(events, "orca_browser")


def test_fallback_schedule_records_orca_attempt_before_effective_route():
    events = schedule_events("agent_desktop")
    events.insert(5, "orca_browser_attempt")
    assert validate_schedule_events(
        events,
        "agent_desktop",
        route_attempted=["orca_browser", "browser_native", "agent_desktop"],
    ) is True


def test_fallback_schedule_rejects_missing_orca_attempt_event():
    with pytest.raises(ValueError, match="event sequence"):
        validate_schedule_events(
            schedule_events("agent_desktop"),
            "agent_desktop",
            route_attempted=["orca_browser", "browser_native", "agent_desktop"],
        )


def test_orca_receipt_requires_attempt_evidence():
    receipt = valid_receipt(
        route="orca_browser",
        fallback="none",
        route_attempted=["orca_browser"],
        route_reasons={"orca_browser": "Orca tab confirmed"},
    )
    with pytest.raises(ValueError, match="attempt evidence"):
        validate_receipt(receipt)


def test_orca_receipt_rejects_non_primary_fallback_value():
    receipt = valid_receipt(
        route="orca_browser",
        fallback="browser_native",
        route_attempted=["orca_browser"],
        route_reasons={"orca_browser": "Orca tab confirmed"},
        orca_browser_attempted=True,
    )
    with pytest.raises(ValueError, match="no fallback"):
        validate_receipt(receipt)


def test_playwright_receipt_must_declare_visual_failure():
    receipt = valid_receipt(
        route="playwright",
        route_attempted=["browser_native", "playwright"],
        route_reasons={
            "browser_native": "native_failed",
            "playwright": "read-only diagnostic inspection completed",
        },
        playwright_attempted=True,
        fallback="playwright",
    )
    assert validate_receipt(receipt) is True


def test_image_analyzer_receipt_accepts_explicit_native_failure_evidence():
    receipt = valid_receipt(
        vision="image-analyzer",
        vision_fallback_reason="native_failed",
        image_analyzer_failure=True,
    )
    assert validate_receipt(receipt) is True


def test_playwright_mcp_receipt_accepts_attempt_evidence():
    receipt = valid_receipt(
        route="playwright_mcp",
        fallback="playwright_mcp",
        route_attempted=["browser_native", "playwright_mcp"],
        route_reasons={
            "browser_native": "no_embedded_browser",
            "playwright_mcp": "mcp inspection completed",
        },
        playwright_mcp_attempted=True,
    )
    assert validate_receipt(receipt) is True


def test_visual_route_is_primary_and_playwright_only_fallback():
    with pytest.raises(ValueError):
        validate_receipt(valid_receipt(
            route="playwright",
            route_attempted=["playwright"],
            route_reasons={"playwright": "direct mutation"},
        ))


def test_dry_run_stops_before_advance_after_visual_route():
    events = BASE_EVENTS + [
        "date_selected",
        "time_selected",
        "summary_confirmed",
        "blocked_before_advance",
    ]
    assert validate_dry_run_events(events) is True


def test_dry_run_rejects_browser_attempt_without_screenshot():
    events = [
        "approved_file",
        "markdown_converted",
        "browser_attempt",
        "visual_route",
        "date_selected",
        "time_selected",
        "summary_confirmed",
        "blocked_before_advance",
    ]
    with pytest.raises(ValueError):
        validate_dry_run_events(events)
