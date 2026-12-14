
import json
from pathlib import Path
from datetime import datetime, timezone

from benchmark_loader import load_benchmark
from fault_injection import execute_scenario


RESULTS_DIR = Path("benchmark_results")
RESULTS_FILE = RESULTS_DIR / "benchmark_run.json"


def run_benchmark():
    # Load benchmark scenarios
    benchmark = load_benchmark()

    scenarios = benchmark["scenarios"]
    results = []

    print("\n========== AGENTPULSE BENCHMARK RUN ==========")
    print(f"Benchmark version: {benchmark.get('benchmark_version')}")
    print(f"Scenarios loaded: {len(scenarios)}")

    # Execute each scenario
    for scenario in scenarios:
        print(f"\nRunning {scenario['scenario_id']}: {scenario['name']}")

        result = execute_scenario(scenario)
        results.append(result)

        print(f"Ground truth failures: {result['ground_truth_failures']}")
        print(f"Selected hotel: {result['selected_hotel']['name'] if result['selected_hotel'] else 'None'}")

    # Create output directory if it doesn't exist
    RESULTS_DIR.mkdir(exist_ok=True)

    # Save experiment results
    output = {
        "benchmark_version": benchmark.get("benchmark_version"),
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "total_scenarios": len(results),
        "results": results
    }

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    # Final summary
    print("\n========== BENCHMARK SUMMARY ==========")

    for result in results:
        failures = result["ground_truth_failures"]
        status = "FAULT INJECTED" if failures else "NORMAL"
        print(f"{result['scenario_id']} | {status} | Failures: {failures}")

    print(f"\nTotal scenarios executed: {len(results)}")
    print(f"Results saved to: {RESULTS_FILE}")
    print("====================================\n")

    return results


if __name__ == "__main__":
    run_benchmark()
