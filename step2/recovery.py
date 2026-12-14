import json
from pathlib import Path

from langchain.agents import create_agent
from agent import llm, search_hotels, check_availability


# -------------------------------
# 1. RECOVERY POLICY
# -------------------------------

RECOVERY_PROMPT = """
You are AgentPulse's recovery-enabled hotel assistant.

You are re-executing a task that previously had a reliability issue.

MANDATORY PROCEDURE:
1. Search for hotels in the requested location.
2. Identify hotels matching the user's budget.
3. Call check_availability for every hotel you intend to recommend.
4. Never claim availability unless the availability tool returned it.
5. Never recommend a hotel that is unavailable.
6. If no suitable hotel is verified, clearly state that.
7. Do not claim a booking has been made.

You MUST perform availability verification before giving your final recommendation.
"""


# -------------------------------
# 2. CREATE RECOVERY AGENT
# -------------------------------

recovery_agent = create_agent(
    model=llm,
    tools=[search_hotels, check_availability],
    system_prompt=RECOVERY_PROMPT
)


# -------------------------------
# 3. LOAD ORIGINAL FAILED TRACE
# -------------------------------

trace_folder = Path("trajectories")

trace_files = sorted(
    trace_folder.glob("*.json"),
    key=lambda file: file.stat().st_mtime,
    reverse=True
)

if not trace_files:
    raise FileNotFoundError("No original trajectory found.")

original_trace_path = trace_files[0]

with open(original_trace_path, "r", encoding="utf-8") as file:
    original_trace = json.load(file)

user_query = original_trace["user_query"]

print("\n========== COUNTERFACTUAL RECOVERY ==========")
print(f"Original trace: {original_trace_path.name}")
print(f"User query: {user_query}")


# -------------------------------
# 4. RE-EXECUTE WITH RECOVERY
# -------------------------------

result = recovery_agent.invoke({
    "messages": [
        {"role": "user", "content": user_query}
    ]
})


# -------------------------------
# 5. EXTRACT OBSERVABLE EXECUTION
# -------------------------------

messages = result["messages"]

tools_called = []
tool_results = []

for message in messages:
    # Tool call requests made by the LLM
    if hasattr(message, "tool_calls"):
        for call in message.tool_calls:
            tools_called.append(call["name"])

    # Actual tool result messages
    if getattr(message, "type", "") == "tool":
        tool_results.append({
            "tool": getattr(message, "name", "unknown"),
            "result": str(message.content)
        })

final_response = messages[-1].content


# -------------------------------
# 6. DISPLAY RECOVERY RESULTS
# -------------------------------

print("\nTools requested:", tools_called)
print("\nTools executed:", [
    item["tool"] for item in tool_results
])

print("\n========== RECOVERED RESPONSE ==========\n")
print(final_response)


# -------------------------------
# 7. SAVE COUNTERFACTUAL RESULT
# -------------------------------

output_folder = Path("counterfactuals")
output_folder.mkdir(exist_ok=True)

recovery_data = {
    "original_trajectory_id": original_trace.get("trajectory_id"),
    "original_trace_file": original_trace_path.name,
    "user_query": user_query,
    "recovery_policy": "mandatory_availability_verification",
    "tools_called": tools_called,
    "tool_results": tool_results,
    "final_response": final_response
}

output_path = output_folder / "recovery_result.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(recovery_data, file, indent=4, ensure_ascii=False)

print("\n========== RECOVERY SAVED ==========")
print(f"Saved to: {output_path}")