
import json


def analyze_trajectory(filename="trajectory.json"):

    # Load recorded execution
    with open(filename, "r") as file:
        events = json.load(file)

    # Store availability observations
    availability_results = {}

    # Store final agent result
    agent_result = None

    # Examine every event
    for event in events:

        # Extract availability observations
        if (
            event["event_type"] == "observation"
            and event["tool"] == "check_availability"
        ):
            hotel = next(
                e["input"]["hotel"]
                for e in events
                if e["event_type"] == "tool_call"
                and e["tool"] == "check_availability"
                and e["step"] < event["step"]
                and e["input"]["hotel"]
                not in availability_results
            )

            availability_results[hotel] = (
                event["output"]["available"]
            )

        # Extract final agent result
        if event["event_type"] == "agent_result":
            agent_result = event["result"]

    # Check whether selected hotel was unavailable
    if agent_result in availability_results:

        if not availability_results[agent_result]:

            print("\n[ANALYZER] FAILURE DETECTED")

            print(
                f"Selected hotel: {agent_result}"
            )

            print(
                "Observed availability:",
                availability_results[agent_result]
            )

            print(
                "Diagnosis: Agent selected an unavailable hotel."
            )

            return {
                "failure_detected": True,
                "selected_hotel": agent_result,
                "reason": "Selected hotel was unavailable"
            }

    print("\n[ANALYZER] No failure detected.")

    return {
        "failure_detected": False
    }


if __name__ == "__main__":
    analyze_trajectory()
