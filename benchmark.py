
# AgentPulse - Experimental Benchmark

hotels = {
    "Hotel A": False,
    "Hotel B": True,
    "Hotel C": True
}


# --------------------------------
# Scenario 1: Select unavailable hotel
# --------------------------------

def scenario_1_faulty():
    return "Hotel A"


def scenario_1_recovery():
    for hotel, available in hotels.items():
        if available:
            return hotel


# --------------------------------
# Scenario 2: Stop without checking
# --------------------------------

def scenario_2_faulty():
    return None


def scenario_2_recovery():
    for hotel, available in hotels.items():
        if available:
            return hotel


# --------------------------------
# Scenario 3: Select first hotel
# --------------------------------

def scenario_3_faulty():
    return list(hotels.keys())[0]


def scenario_3_recovery():
    for hotel, available in hotels.items():
        if available:
            return hotel


# --------------------------------
# Objective Evaluation
# --------------------------------

def evaluate(result):

    if result is None:
        return False

    return hotels.get(result, False)


# --------------------------------
# Benchmark Execution
# --------------------------------

scenarios = [
    ("Unavailable Hotel", scenario_1_faulty, scenario_1_recovery),
    ("Missing Decision", scenario_2_faulty, scenario_2_recovery),
    ("First Hotel Selection", scenario_3_faulty, scenario_3_recovery)
]


original_successes = 0
recovered_successes = 0

print("\n========== AGENTPULSE BENCHMARK ==========")

for name, faulty_agent, recovery_agent in scenarios:

    original_result = faulty_agent()
    recovered_result = recovery_agent()

    original_success = evaluate(original_result)
    recovered_success = evaluate(recovered_result)

    original_successes += original_success
    recovered_successes += recovered_success

    print(f"\nScenario: {name}")
    print("Original result:", original_result)
    print("Original success:", original_success)

    print("Recovered result:", recovered_result)
    print("Recovered success:", recovered_success)


# --------------------------------
# Final Metrics
# --------------------------------

total = len(scenarios)

original_rate = original_successes / total * 100
recovered_rate = recovered_successes / total * 100

print("\n========== BENCHMARK SUMMARY ==========")

print("Total scenarios:", total)
print("Original successes:", original_successes)
print("Recovered successes:", recovered_successes)

print("Original success rate:", original_rate, "%")
print("Recovered success rate:", recovered_rate, "%")

print(
    "Reliability improvement:",
    recovered_rate - original_rate,
    "percentage points"
)
