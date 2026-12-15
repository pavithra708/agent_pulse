import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel


ROOT = Path(__file__).resolve().parent
STEP2 = ROOT / "step2"
sys.path.insert(0, str(STEP2))

load_dotenv(ROOT / ".env")


class ChatRequest(BaseModel):
    message: str


def _extract_requested_location(message: str) -> str | None:
    match = re.search(
        r"\b(?:in|near|around)\s+([A-Za-z][A-Za-z .'-]*?)"
        r"(?=\s+(?:under|below|less than|within|for|with|and|but|please|"
        r"tonight|tomorrow|near|around|that|which)\b|[,?.!]|$)",
        message,
        re.IGNORECASE,
    )
    if not match:
        return None

    location = match.group(1).strip()
    return re.sub(
        r"^(?:(?:the\s+)?city\s+of\s+)",
        "",
        location,
        flags=re.IGNORECASE,
    )


app = FastAPI(
    title="AgentPulse",
    description="Agent reliability monitoring and benchmark API",
)


@app.get("/health")
def health():
    return {"status": "ok", "groq_configured": bool(os.getenv("GROQ_API_KEY"))}


@app.post("/chat")
def chat(request: ChatRequest):
    if not os.getenv("GROQ_API_KEY"):
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured.",
        )

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    from agent import HOTELS, agent, TrajectoryRecorder

    location = _extract_requested_location(request.message)
    if location and not any(
        hotel["location"].casefold() == location.casefold()
        for hotel in HOTELS
    ):
        return {
            "response": f"No hotels found for {location.title()}.",
            "events": [],
        }

    recorder = TrajectoryRecorder()
    result = agent.invoke(
        {"messages": [{"role": "user", "content": request.message}]},
        config={"callbacks": [recorder]},
    )
    response = result["messages"][-1].content

    return {
        "response": response,
        "events": recorder.events,
    }


@app.get("/benchmark")
def benchmark():
    benchmark_file = STEP2 / "benchmark_cases.json"

    if not benchmark_file.exists():
        raise HTTPException(status_code=404, detail="Benchmark cases not found.")

    from benchmark_loader import load_benchmark
    from fault_injection import execute_scenario

    data = load_benchmark(str(benchmark_file))
    results = [
        execute_scenario(scenario)
        for scenario in data["scenarios"]
    ]

    return {
        "benchmark_version": data.get("benchmark_version"),
        "total_scenarios": len(results),
        "results": results,
    }


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!doctype html>
    <html>
      <head>
        <title>AgentPulse</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
          body { max-width: 760px; margin: 40px auto; padding: 0 20px; font-family: sans-serif; }
          textarea, button { width: 100%; box-sizing: border-box; }
          textarea { height: 100px; margin: 12px 0; padding: 10px; }
          button { padding: 12px; cursor: pointer; }
          pre { background: #f4f4f4; padding: 16px; white-space: pre-wrap; }
        </style>
      </head>
      <body>
        <h1>AgentPulse</h1>
        <p>Hotel agent reliability demo</p>
        <p>Demo hotel data is available for Bangalore only.</p>
        <p>Try: <strong>Find me an available hotel in Bangalore under 3000 rupees per night.</strong></p>
        <textarea id="message" placeholder="Find an available hotel in Bangalore under 3000 rupees"></textarea>
        <button onclick="sendChat()">Send</button>
        <pre id="result">Ready</pre>
        <script>
          async function sendChat() {
            const message = document.getElementById("message").value;
            document.getElementById("result").textContent = "Thinking...";
            try {
              const response = await fetch("/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({message})
              });
              const data = await response.json();
              document.getElementById("result").textContent =
                response.ok ? data.response : JSON.stringify(data, null, 2);
            } catch (error) {
              document.getElementById("result").textContent = error.toString();
            }
          }
        </script>
      </body>
    </html>
    """
