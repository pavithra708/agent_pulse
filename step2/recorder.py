
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler


class TrajectoryRecorder(BaseCallbackHandler):

    def __init__(self):
        self.run_id = str(uuid.uuid4())
        self.events = []

    def record(self, event_type, **details):
        event = {
            "event_id": len(self.events) + 1,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            **details
        }

        self.events.append(event)

    # LLM begins processing
    def on_chat_model_start(
        self, serialized, messages, run_id, **kwargs
    ):
        self.record(
            "llm_start",
            run_id=str(run_id)
        )

    # LLM finishes processing
    def on_llm_end(self, response, run_id, **kwargs):
        self.record(
            "llm_end",
            run_id=str(run_id)
        )

    # Tool begins execution
    def on_tool_start(
        self, serialized, input_str, run_id, **kwargs
    ):
        self.record(
            "tool_start",
            run_id=str(run_id),
            tool=serialized.get("name", "unknown_tool"),
            input=input_str
        )

    # Tool completes successfully
    def on_tool_end(self, output, run_id, **kwargs):
        self.record(
            "tool_end",
            run_id=str(run_id),
            output=str(output)
        )

    # Tool fails
    def on_tool_error(self, error, run_id, **kwargs):
        self.record(
            "tool_error",
            run_id=str(run_id),
            error=str(error)
        )

    def save(self, user_query, final_response, folder="trajectories"):
        trajectory = {
            "trajectory_id": self.run_id,
            "user_query": user_query,
            "final_response": final_response,
            "total_events": len(self.events),
            "events": self.events
        }

        output_dir = Path(folder)
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = output_dir / f"{self.run_id}.json"

        with open(filename, "w", encoding="utf-8") as file:
            json.dump(
                trajectory,
                file,
                indent=4,
                ensure_ascii=False
            )

        return filename
