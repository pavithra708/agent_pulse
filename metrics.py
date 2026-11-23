
def calculate_metrics(results):

    total = len(results)

    successful = sum(results)

    failed = total - successful

    success_rate = (successful / total) * 100
    failure_rate = (failed / total) * 100

    return {
        "total": total,
        "successful": successful,
        "failed": failed,
        "success_rate": success_rate,
        "failure_rate": failure_rate
    }


def calculate_recovery_rate(original_results, recovered_results):

    failed_originals = sum(
        not result for result in original_results
    )

    recovered_failures = sum(
        original_results[i] is False and recovered_results[i] is True
        for i in range(len(original_results))
    )

    if failed_originals == 0:
        return 0

    return (recovered_failures / failed_originals) * 100


if __name__ == "__main__":

    # Simulated results for 100 trials
    original_results = [False] * 100
    recovered_results = [True] * 100

    original_metrics = calculate_metrics(original_results)
    recovered_metrics = calculate_metrics(recovered_results)

    recovery_rate = calculate_recovery_rate(
        original_results,
        recovered_results
    )

    print("\n========== ORIGINAL METRICS ==========")
    print(original_metrics)

    print("\n========== RECOVERED METRICS ==========")
    print(recovered_metrics)

    print("\nRecovery Success Rate:", recovery_rate, "%")

    improvement = (
        recovered_metrics["success_rate"]
        - original_metrics["success_rate"]
    )

    print("Reliability Improvement:", improvement, "percentage points")
