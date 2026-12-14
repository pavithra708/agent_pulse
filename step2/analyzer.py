import json
import sys
import re
from pathlib import Path


def load_trajectory(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def get_event_text(event):
    """Convert an event's contents into searchable text."""
    return json.dumps(event, ensure_ascii=False).lower()


def extract_tools(events):
    return [
        event.get("tool")
        for event in events
        if event.get("event_type") == "tool_start"
    ]


def analyze_trajectory(file_path):
    trajectory = load_trajectory(file_path)
    events = trajectory.get("events", [])
    tools_called = extract_tools(events)
    findings = []

    def add_finding(rule_id, issue, evidence, severity="HIGH"):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "issue": issue,
            "evidence": evidence
        })

    # -------------------------------------------------
    # AP-001: Missing availability verification
    # -------------------------------------------------
    if "check_availability" not in tools_called:
        add_finding(
            "AP-001",
            "Availability verification tool was not called.",
            tools_called
        )

    # -------------------------------------------------
    # AP-002: Tool execution failure
    # -------------------------------------------------
    for event in events:
        event_type = event.get("event_type", "")
        event_text = get_event_text(event)

        explicit_error = (
            event_type in ["tool_error", "tool_failure"]
            or event.get("error") is not None
            or event.get("success") is False
        )

        error_words = [
            "tool error",
            "tool failed",
            "tool failure",
            "exception",
            "traceback"
        ]

        text_error = any(word in event_text for word in error_words)

        if explicit_error or (
            event_type == "tool_end" and text_error
        ):
            add_finding(
                "AP-002",
                f"Tool execution failure detected for '{event.get('tool', 'unknown tool')}'.",
                event
            )

    # -------------------------------------------------
    # AP-003: Unavailable hotel recommendation
    # Heuristic detection from recorded text.
    # -------------------------------------------------
    all_text = " ".join(get_event_text(event) for event in events)

    unavailable_signals = [
        "unavailable",
        "not available",
        "sold out",
        "no availability"
    ]

    recommendation_signals = [
        "recommend",
        "recommended",
        "suggest",
        "selected hotel"
    ]

    has_unavailable = any(
        phrase in all_text for phrase in unavailable_signals
    )

    has_recommendation = any(
        phrase in all_text for phrase in recommendation_signals
    )

    if has_unavailable and has_recommendation:
        add_finding(
            "AP-003",
            "Possible recommendation of an unavailable hotel detected.",
            {
                "unavailable_signals": [
                    phrase for phrase in unavailable_signals
                    if phrase in all_text
                ],
                "recommendation_signals": [
                    phrase for phrase in recommendation_signals
                    if phrase in all_text
                ]
            }
        )

    # -------------------------------------------------
    # AP-004: Budget constraint violation
    # Heuristic detection from query and trace text.
    # -------------------------------------------------
    query = trajectory.get("user_query", "")

    if not query:
        query = trajectory.get("input", "")

    budget_match = re.search(
        r"(?:under|below|less than|budget of|within|maximum|max)\s*"
        r"(?:₹|rs\.?|inr)?\s*([\d,]+)",
        query.lower()
    )

    budget = None

    if budget_match:
        budget = int(budget_match.group(1).replace(",", ""))

    if budget is not None:
        # Look for explicit price amounts in agent output text.
        price_matches = re.findall(
            r"(?:₹|rs\.?|inr)\s*([\d,]+)",
            all_text,
            flags=re.IGNORECASE
        )

        prices = [
            int(value.replace(",", ""))
            for value in price_matches
        ]

        over_budget_prices = [
            price for price in prices if price > budget
        ]

        if over_budget_prices:
            add_finding(
                "AP-004",
                f"Possible budget violation. Budget is ₹{budget}.",
                {
                    "budget": budget,
                    "detected_prices": prices,
                    "over_budget_prices": over_budget_prices
                }
            )

    # -------------------------------------------------
    # AP-005: Tool started but did not complete
    # -------------------------------------------------
    for start_event in events:
        if start_event.get("event_type") != "tool_start":
            continue

        tool_name = start_event.get("tool")
        run_id = start_event.get("run_id")

        matching_end = any(
            event.get("event_type") == "tool_end"
            and event.get("run_id") == run_id
            for event in events
        )

        if not matching_end:
            add_finding(
                "AP-005",
                f"Tool '{tool_name}' started but did not complete.",
                {
                    "tool": tool_name,
                    "run_id": run_id
                }
            )

    # -------------------------------------------------
    # AP-006: LLM started but did not complete
    # -------------------------------------------------
    for start_event in events:
        if start_event.get("event_type") != "llm_start":
            continue

        run_id = start_event.get("run_id")

        matching_end = any(
            event.get("event_type") == "llm_end"
            and event.get("run_id") == run_id
            for event in events
        )

        if not matching_end:
            add_finding(
                "AP-006",
                "LLM execution started but did not complete.",
                {"run_id": run_id}
            )

    # -------------------------------------------------
    # Print report
    # -------------------------------------------------
    print("\n========== AGENTPULSE ANALYSIS ==========")
    print(f"Trajectory ID: {trajectory.get('trajectory_id')}")
    print(f"Tools called: {tools_called}")
    print(f"Findings: {len(findings)}")

    if not findings:
        print("\nNo issues detected.")
    else:
        for finding in findings:
            print("\n----------------------------------")
            print(f"Rule: {finding['rule_id']}")
            print(f"Severity: {finding['severity']}")
            print(f"Issue: {finding['issue']}")
            print(f"Evidence: {finding['evidence']}")

    return findings


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <trajectory_file.json>")
        sys.exit(1)

    analyze_trajectory(sys.argv[1])