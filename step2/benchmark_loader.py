
import json
from pathlib import Path


BENCHMARK_FILE = Path("benchmark_cases.json")


REQUIRED_SCENARIO_FIELDS = {
    "scenario_id",
    "name",
    "failure_type",
    "user_query",
    "fault_injection",
    "expected"
}

REQUIRED_FAULT_FIELDS = {
    "skip_availability_check",
    "search_tool_failure",
    "force_unavailable_selection",
    "ignore_budget"
}


def load_benchmark(file_path=BENCHMARK_FILE):
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    scenarios = data.get("scenarios")

    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("Benchmark must contain a non-empty scenarios list.")

    seen_ids = set()

    for index, scenario in enumerate(scenarios, start=1):

        # Validate scenario structure
        missing_fields = REQUIRED_SCENARIO_FIELDS - scenario.keys()

        if missing_fields:
            raise ValueError(
                f"Scenario {index} missing fields: {missing_fields}"
            )

        # Ensure unique IDs
        scenario_id = scenario["scenario_id"]

        if scenario_id in seen_ids:
            raise ValueError(f"Duplicate scenario ID: {scenario_id}")

        seen_ids.add(scenario_id)

        # Validate fault injection structure
        fault_config = scenario["fault_injection"]

        missing_faults = REQUIRED_FAULT_FIELDS - fault_config.keys()

        if missing_faults:
            raise ValueError(
                f"{scenario_id} missing fault fields: {missing_faults}"
            )

        # Fault switches must be booleans
        for fault_name, value in fault_config.items():
            if not isinstance(value, bool):
                raise ValueError(
                    f"{scenario_id}: {fault_name} must be boolean"
                )

    return data


def print_benchmark_summary(data):
    scenarios = data["scenarios"]

    print("\n========== AGENTPULSE BENCHMARK ==========")
    print("Version:", data.get("benchmark_version"))
    print("Total scenarios:", len(scenarios))

    print("\nScenario list:")

    for scenario in scenarios:
        print(
            f"{scenario['scenario_id']} | "
            f"{scenario['name']} | "
            f"Failure: {scenario['failure_type']}"
        )

    print("\nBenchmark dataset validation: PASSED")
    print("=======================================\n")


if __name__ == "__main__":
    benchmark = load_benchmark()
    print_benchmark_summary(benchmark)
