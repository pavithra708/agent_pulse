
import json
from pathlib import Path


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate(baseline, recovery):
    # Tools recorded in the original run
    original_tools = [
        event.get("tool")
        for event in baseline.get("events", [])
        if event.get("event_type") == "tool_start"
    ]

    # Tools observed in the recovery execution
    recovery_tools = [
        item.get("tool")
        for item in recovery.get("tool_results", [])
    ]

    baseline_verified = "check_availability" in original_tools
    recovery_verified = "check_availability" in recovery_tools

    # Look for a positive availability result in recorded recovery outputs.
    availability_results = [
        item.get("result", "")
        for item in recovery.get("tool_results", [])
        if item.get("tool") == "check_availability"
    ]

    positive_result = any(
        "available" in result.lower()
        and ("true" in result.lower())
        for result in availability_results
    )

    # Calculate basic metrics
    baseline_violation = not baseline_verified
    recovery_violation = not recovery_verified

    violation_reduced = (
        baseline_violation and not recovery_violation
    )

    recovery_success = recovery_verified and positive_result

    return {
        "baseline_tools": original_tools,
        "recovery_tools": recovery_tools,
        "baseline_ap001": baseline_violation,
        "recovery_ap001": recovery_violation,
        "verification_compliance": recovery_verified,
        "positive_availability_result": positive_result,
        "violation_reduced": violation_reduced,
        "recovery_success": recovery_success
    }


if __name__ == "__main__":
    trajectory_folder = Path("trajectories")
    recovery_file = Path("counterfactuals/recovery_result.json")

    # Find most recently recorded baseline
    traces = sorted(
        trajectory_folder.glob("*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True
    )

    if not traces:
        raise FileNotFoundError("No baseline trajectory found.")

    baseline_file = traces[0]

    baseline = load_json(baseline_file)
    recovery = load_json(recovery_file)

    metrics = evaluate(baseline, recovery)

    print("\n========== AGENTPULSE EVALUATION ==========")
    print(f"Baseline: {baseline_file.name}")
    print(f"Recovery: {recovery_file}")

    print("\n--- Tool Execution ---")
    print("Baseline tools:", metrics["baseline_tools"])
    print("Recovery tools:", metrics["recovery_tools"])

    print("\n--- Reliability Metrics ---")
    print(
        "Baseline AP-001:",
        "VIOLATION" if metrics["baseline_ap001"] else "PASS"
    )
    print(
        "Recovery AP-001:",
        "VIOLATION" if metrics["recovery_ap001"] else "PASS"
    )
    print(
        "Verification compliance:",
        "100%" if metrics["verification_compliance"] else "0%"
    )
    print(
        "Positive availability result:",
        metrics["positive_availability_result"]
    )
    print(
        "Violation reduced:",
        metrics["violation_reduced"]
    )
    print(
        "Recovery success:",
        metrics["recovery_success"]
    )

    print("\n=========================================")
