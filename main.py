
import json
import uuid
from datetime import datetime, timezone


# -------------------------------
# 1. TRAJECTORY RECORDER
# -------------------------------

class TrajectoryRecorder:

    def __init__(self):
        self.run_id = str(uuid.uuid4())
        self.events = []
        self.step = 0

    def record(self, event_type, **details):
        self.step += 1

        event = {
            "run_id": self.run_id,
            "step": self.step,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            **details
        }

        self.events.append(event)
        print(f"[RECORDER] Captured event: {event_type}")

    def save(self, filename):
        with open(filename, "w") as file:
            json.dump(self.events, file, indent=4)

        print(f"Trajectory saved to {filename}")


# -------------------------------
# 2. MOCK TOOLS
# -------------------------------

def search_hotels(city):
    print(f"[TOOL] Searching hotels in {city}")

    return {
        "hotels": ["Hotel A", "Hotel B"]
    }


def check_availability(hotel):
    print(f"[TOOL] Checking availability of {hotel}")

    if hotel == "Hotel A":
        return {"available": False}

    return {"available": True}


# -------------------------------
# 3. TOOL EXECUTION WRAPPER
# -------------------------------

def execute_tool(recorder, tool_name, tool_function, **inputs):

    recorder.record(
        "tool_call",
        tool=tool_name,
        input=inputs
    )

    result = tool_function(**inputs)

    recorder.record(
        "observation",
        tool=tool_name,
        input=inputs,
        output=result
    )

    return result


# -------------------------------
# 4. AGENT EXECUTION
# -------------------------------

def run_agent(recorder, policy):

    print(f"\n[AGENT] Running with policy: {policy}")

    search_result = execute_tool(
        recorder,
        "search_hotels",
        search_hotels,
        city="Bangalore"
    )

    for hotel in search_result["hotels"]:

        availability = execute_tool(
            recorder,
            "check_availability",
            check_availability,
            hotel=hotel
        )

        # Faulty policy deliberately ignores availability
        if policy == "faulty":

            if hotel == "Hotel A":

                recorder.record(
                    "agent_decision",
                    action="select_hotel",
                    hotel=hotel,
                    reason="Injected faulty decision"
                )

                return hotel

        # Recovery policy checks availability
        elif policy == "recovery":

            if availability["available"]:

                recorder.record(
                    "agent_decision",
                    action="select_hotel",
                    hotel=hotel,
                    reason="Selected an available hotel"
                )

                return hotel

    return None


# -------------------------------
# 5. OBJECTIVE TASK EVALUATION
# -------------------------------

def evaluate_result(hotel):

    if hotel is None:
        return False

    availability = check_availability(hotel)

    return availability["available"]


# -------------------------------
# 6. COUNTERFACTUAL EXPERIMENT
# -------------------------------

def run_experiment():

    print("\n========== ORIGINAL EXECUTION ==========")

    original_recorder = TrajectoryRecorder()

    original_result = run_agent(
        original_recorder,
        policy="faulty"
    )

    original_success = evaluate_result(original_result)

    original_recorder.record(
        "agent_result",
        result=original_result,
        status="success" if original_success else "failure"
    )

    original_recorder.save("original_trajectory.json")


    print("\n========== COUNTERFACTUAL EXECUTION ==========")

    counterfactual_recorder = TrajectoryRecorder()

    counterfactual_result = run_agent(
        counterfactual_recorder,
        policy="recovery"
    )

    counterfactual_success = evaluate_result(
        counterfactual_result
    )

    counterfactual_recorder.record(
        "agent_result",
        result=counterfactual_result,
        status="success" if counterfactual_success else "failure"
    )

    counterfactual_recorder.save(
        "counterfactual_trajectory.json"
    )


    # -------------------------------
    # 7. COMPARE OUTCOMES
    # -------------------------------

    print("\n========== AGENTPULSE COMPARISON ==========")

    print(
        "Original result:",
        original_result,
        "| Success:",
        original_success
    )

    print(
        "Counterfactual result:",
        counterfactual_result,
        "| Success:",
        counterfactual_success
    )

    improvement = (
        counterfactual_success and not original_success
    )

    print("\nRecovery improved reliability:", improvement)


# -------------------------------
# 8. MAIN
# -------------------------------

if __name__ == "__main__":
    run_experiment()
