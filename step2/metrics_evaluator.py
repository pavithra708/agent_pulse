
import json
from pathlib import Path

RESULTS_FILE = Path("benchmark_results/detection_results.json")

RULES = [
    "AP-001",
    "AP-002",
    "AP-003",
    "AP-004",
    "AP-005",
    "AP-006"
]


def safe_divide(numerator, denominator):
    if denominator == 0:
        return None
    return numerator / denominator


def evaluate_metrics():
    with open(RESULTS_FILE, "r", encoding="utf-8") as file:
        results = json.load(file)

    print("\n========== AGENTPULSE METRICS ==========")

    metrics_results = []

    for rule in RULES:
        tp = fp = fn = tn = 0

        for scenario in results:
            actual = rule in scenario["ground_truth"]
            predicted = rule in scenario["detected"]

            if actual and predicted:
                tp += 1
            elif not actual and predicted:
                fp += 1
            elif actual and not predicted:
                fn += 1
            else:
                tn += 1

        precision = safe_divide(tp, tp + fp)
        recall = safe_divide(tp, tp + fn)

        if precision is not None and recall is not None:
            f1 = safe_divide(2 * precision * recall, precision + recall)
        else:
            f1 = None

        metrics_results.append({
            "rule_id": rule,
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "TN": tn,
            "precision": precision,
            "recall": recall,
            "f1": f1
        })

    # Print rule-level metrics
    print("\nRule-wise evaluation:")
    print("-" * 75)
    print(f"{'Rule':<10}{'TP':<6}{'FP':<6}{'FN':<6}{'TN':<6}{'Prec.':<12}{'Recall':<12}{'F1':<12}")
    print("-" * 75)

    for item in metrics_results:
        def fmt(value):
            return "N/A" if value is None else f"{value * 100:.1f}%"

        print(
            f"{item['rule_id']:<10}"
            f"{item['TP']:<6}"
            f"{item['FP']:<6}"
            f"{item['FN']:<6}"
            f"{item['TN']:<6}"
            f"{fmt(item['precision']):<12}"
            f"{fmt(item['recall']):<12}"
            f"{fmt(item['f1']):<12}"
        )

    total = len(results)
    exact_matches = sum(
        scenario["ground_truth"] == scenario["detected"]
        for scenario in results
    )

    accuracy = exact_matches / total if total else 0

    print("-" * 75)
    print(f"Scenario exact-match accuracy: {accuracy * 100:.2f}%")
    print(f"Scenarios evaluated: {total}")
    print("======================================")

    # Save results
    output_file = Path("benchmark_results/metrics.json")

    output = {
        "scenario_accuracy": accuracy,
        "total_scenarios": total,
        "rule_metrics": metrics_results
    }

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4)

    print(f"\nMetrics saved to: {output_file}")

    return output


if __name__ == "__main__":
    evaluate_metrics()
