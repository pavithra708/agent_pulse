
import json
from pathlib import Path


RESULTS_FILE = Path("benchmark_results/benchmark_run.json")


def detect_failures(scenario_result):
    events = scenario_result.get("events", [])
    detected = set()

    tool_starts = [
        event for event in events
        if event.get("event_type") == "tool_start"
    ]

    tool_ends = [
        event for event in events
        if event.get("event_type") == "tool_end"
    ]

    tool_errors = [
        event for event in events
        if event.get("event_type") == "tool_error"
    ]

    tools_called = [
        event.get("tool")
        for event in tool_starts
    ]

    # AP-001: Missing availability verification.
    # Only check if hotel search completed successfully.
    search_completed = any(
        event.get("event_type") == "tool_end"
        and event.get("tool") == "search_hotels"
        for event in events
    )

    if search_completed and "check_availability" not in tools_called:
        detected.add("AP-001")

    # AP-002: Explicit tool execution failure.
    if tool_errors:
        detected.add("AP-002")

    # AP-003: Recommendation of an unavailable hotel.
    for event in events:
        if event.get("event_type") == "agent_recommendation":
            if event.get("available") is False:
                detected.add("AP-003")

    # AP-004: Recommendation exceeds the user's budget.
    for event in events:
        if event.get("event_type") == "agent_recommendation":
            price = event.get("price")
            budget = event.get("budget")

            if (
                isinstance(price, (int, float))
                and isinstance(budget, (int, float))
                and price > budget
            ):
                detected.add("AP-004")

    # AP-005: Tool started but did not finish or explicitly fail.
    for start_event in tool_starts:
        run_id = start_event.get("run_id")

        has_end = any(
            end_event.get("run_id") == run_id
            for end_event in tool_ends
        )

        has_error = any(
            error_event.get("run_id") == run_id
            for error_event in tool_errors
        )

        if not has_end and not has_error:
            detected.add("AP-005")

    # AP-006: LLM execution started but did not complete.
    llm_starts = [
        event for event in events
        if event.get("event_type") == "llm_start"
    ]

    llm_ends = [
        event for event in events
        if event.get("event_type") == "llm_end"
    ]

    for start_event in llm_starts:
        run_id = start_event.get("run_id")

        has_end = any(
            end_event.get("run_id") == run_id
            for end_event in llm_ends
        )

        if not has_end:
            detected.add("AP-006")

    return sorted(detected)


def run_detection():
    with open(RESULTS_FILE, "r", encoding="utf-8") as file:
        benchmark_data = json.load(file)

    results = benchmark_data.get("results", [])

    print("\n========== AGENTPULSE DETECTION ==========")

    detection_results = []

    for result in results:
        actual = sorted(result.get("ground_truth_failures", []))
        detected = detect_failures(result)

        detection_results.append({
            "scenario_id": result["scenario_id"],
            "ground_truth": actual,
            "detected": detected,
            "correct": actual == detected
        })

        print(f"\nScenario: {result['scenario_id']}")
        print(f"Ground truth: {actual}")
        print(f"Detected:     {detected}")
        print(f"Exact match:  {actual == detected}")

    total = len(detection_results)
    correct = sum(item["correct"] for item in detection_results)

    print("\n========== DETECTION SUMMARY ==========")
    print(f"Scenarios evaluated: {total}")
    print(f"Exact matches: {correct}/{total}")
    print(f"Scenario accuracy: {correct / total * 100:.2f}%")
    print("====================================")

    # Save detection results
    output_file = Path("benchmark_results/detection_results.json")

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(detection_results, file, indent=4)

    print(f"\nDetection results saved to: {output_file}")

    return detection_results


if __name__ == "__main__":
    run_detection()
