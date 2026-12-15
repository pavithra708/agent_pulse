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

    from hotel_data import HOTELS

    location = _extract_requested_location(request.message)
    if location and not any(
        hotel["location"].casefold() == location.casefold()
        for hotel in HOTELS
    ):
        return {
            "response": f"No hotels found for {location.title()}.",
            "events": [],
        }

    from agent import agent, TrajectoryRecorder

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
        <title>AgentPulse | Hotel reliability demo</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
          :root {
            color-scheme: light;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            color: #17213a;
            background: #f4f7fc;
          }
          * { box-sizing: border-box; }
          body {
            min-height: 100vh;
            margin: 0;
            background:
              radial-gradient(ellipse at 85% 0%, rgba(196, 211, 255, .48), transparent 36rem),
              #f4f7fc;
          }
          button, textarea { font: inherit; }
          [hidden] { display: none !important; }
          .shell { width: min(100% - 40px, 920px); margin: 0 auto; padding: 28px 0 64px; }
          .topbar { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
          .brand { display: flex; align-items: center; gap: 12px; }
          .brand-mark {
            display: grid; width: 42px; height: 42px; place-items: center;
            border-radius: 14px; background: #3157d5; color: white; font-weight: 800;
            box-shadow: 0 8px 18px rgba(49, 87, 213, .22);
          }
          .brand-name { font-size: 16px; font-weight: 750; letter-spacing: -.02em; }
          .brand-caption { margin-top: 2px; color: #7a849a; font-size: 12px; }
          .top-badge, .inventory-note {
            display: inline-flex; align-items: center; gap: 8px;
            border: 1px solid #dfe6f3; border-radius: 999px;
            background: rgba(255, 255, 255, .76); color: #596781;
            font-size: 12px; font-weight: 650;
          }
          .top-badge { padding: 9px 13px; }
          .badge-dot { width: 7px; height: 7px; border-radius: 50%; background: #22a879; }
          main { max-width: 700px; margin: 76px auto 0; }
          .intro { margin: 0 0 28px 4px; }
          .eyebrow {
            color: #3157d5; font-size: 11px; font-weight: 800;
            letter-spacing: .12em; text-transform: uppercase;
          }
          h1 { margin: 12px 0 10px; font-size: clamp(32px, 6vw, 48px); line-height: 1.08; letter-spacing: -.045em; }
          .intro-copy { max-width: 560px; margin: 0; color: #6b7690; font-size: 16px; line-height: 1.65; }
          .card {
            padding: clamp(20px, 5vw, 32px); border: 1px solid #e4e9f2;
            border-radius: 22px; background: rgba(255, 255, 255, .94);
            box-shadow: 0 24px 70px rgba(32, 50, 92, .09);
          }
          .inventory-note { padding: 8px 12px; background: #f7f9ff; }
          .inventory-note .badge-dot { background: #7892eb; }
          label { display: block; margin: 24px 0 9px; font-size: 13px; font-weight: 750; }
          textarea {
            display: block; width: 100%; min-height: 124px; resize: vertical;
            padding: 15px 16px; border: 1px solid #dce3ef; border-radius: 13px;
            outline: none; background: #fbfcfe; color: #17213a; line-height: 1.55;
            transition: border-color .15s, box-shadow .15s;
          }
          textarea::placeholder { color: #9aa4b6; }
          textarea:focus { border-color: #7089e3; box-shadow: 0 0 0 4px rgba(88, 117, 220, .12); }
          .form-hint { display: flex; justify-content: space-between; gap: 12px; margin: 9px 1px 18px; color: #8791a5; font-size: 12px; }
          .example-button { padding: 0; border: 0; background: none; color: #3157d5; font-weight: 700; cursor: pointer; }
          .example-button:hover { color: #203fae; text-decoration: underline; }
          .send-button {
            display: flex; width: 100%; min-height: 48px; align-items: center; justify-content: center; gap: 10px;
            border: 0; border-radius: 12px; background: #3157d5; color: white;
            font-weight: 750; cursor: pointer; box-shadow: 0 8px 18px rgba(49, 87, 213, .2);
            transition: background .15s, transform .15s;
          }
          .send-button:hover:not(:disabled) { transform: translateY(-1px); background: #284ac0; }
          .send-button:focus-visible, .example-button:focus-visible { outline: 3px solid #9db0ff; outline-offset: 3px; }
          .send-button:disabled { cursor: wait; opacity: .76; }
          .spinner {
            width: 15px; height: 15px; border: 2px solid rgba(255, 255, 255, .45);
            border-top-color: white; border-radius: 50%; animation: spin .75s linear infinite;
          }
          @keyframes spin { to { transform: rotate(360deg); } }
          .response { margin-top: 18px; padding: 20px; border: 1px solid #e4e9f2; border-radius: 16px; background: #fff; }
          .response-label { margin-bottom: 10px; color: #7d879b; font-size: 11px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; }
          .response-text { margin: 0; color: #26324a; font-size: 14px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; }
          .response-meta { margin: 14px 0 0; color: #8791a5; font-size: 12px; }
          .response.is-error { border-color: #f2d2ce; background: #fffafa; }
          .response.is-error .response-text { color: #a53d34; }
          details { margin-top: 16px; border-top: 1px solid #edf0f5; padding-top: 13px; }
          summary { color: #586781; font-size: 12px; font-weight: 700; cursor: pointer; }
          .trace {
            max-height: 260px; overflow: auto; margin: 12px 0 0; padding: 13px;
            border-radius: 10px; background: #f5f7fb; color: #596781;
            font: 11px/1.55 ui-monospace, SFMono-Regular, Consolas, monospace; white-space: pre-wrap;
          }
          .footer { margin-top: 20px; color: #929caf; font-size: 12px; text-align: center; }
          @media (max-width: 560px) {
            .shell { width: min(100% - 28px, 920px); padding-top: 18px; }
            main { margin-top: 54px; }
            .top-badge { padding: 8px 10px; font-size: 11px; }
            .brand-caption { display: none; }
            .form-hint { align-items: flex-start; }
          }
          @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { scroll-behavior: auto !important; animation-duration: .01ms !important; transition-duration: .01ms !important; }
          }
        </style>
      </head>
      <body>
        <div class="shell">
          <header class="topbar">
            <div class="brand">
              <div class="brand-mark" aria-hidden="true">A</div>
              <div>
                <div class="brand-name">AgentPulse</div>
                <div class="brand-caption">Agent reliability, made visible</div>
              </div>
            </div>
            <div class="top-badge"><span class="badge-dot"></span> Live demo</div>
          </header>
          <main>
            <section class="intro">
              <div class="eyebrow">Hotel agent reliability demo</div>
              <h1>Find a stay that fits.</h1>
              <p class="intro-copy">Ask the hotel agent for a Bangalore stay. AgentPulse captures the execution so you can see more than just the final answer.</p>
            </section>
            <section class="card" aria-label="Hotel search">
              <div class="inventory-note"><span class="badge-dot"></span> Demo inventory · Bangalore only</div>
              <form id="chatForm">
                <label for="message">What are you looking for?</label>
                <textarea id="message" maxlength="500" placeholder="Find an available hotel in Bangalore under 3000 rupees per night"></textarea>
                <div class="form-hint">
                  <span>Mock hotel data · No bookings are made</span>
                  <button class="example-button" id="exampleButton" type="button">Use example</button>
                </div>
                <button class="send-button" id="sendButton" type="submit">
                  <span id="sendLabel">Ask AgentPulse</span>
                  <span class="spinner" id="spinner" hidden aria-hidden="true"></span>
                </button>
              </form>
            </section>
            <section class="response" id="responsePanel" hidden aria-live="polite">
              <div class="response-label">Agent response</div>
              <p class="response-text" id="result"></p>
              <p class="response-meta" id="responseMeta"></p>
              <details id="tracePanel" hidden>
                <summary id="traceSummary">Execution trace</summary>
                <pre class="trace" id="trace"></pre>
              </details>
            </section>
            <p class="footer">AgentPulse · Hotel inventory is simulated for this demo.</p>
          </main>
        </div>
        <script>
          const form = document.getElementById("chatForm");
          const messageInput = document.getElementById("message");
          const sendButton = document.getElementById("sendButton");
          const sendLabel = document.getElementById("sendLabel");
          const spinner = document.getElementById("spinner");
          const responsePanel = document.getElementById("responsePanel");
          const result = document.getElementById("result");
          const responseMeta = document.getElementById("responseMeta");
          const tracePanel = document.getElementById("tracePanel");
          const traceSummary = document.getElementById("traceSummary");
          const trace = document.getElementById("trace");

          document.getElementById("exampleButton").addEventListener("click", () => {
            messageInput.value = "Find me an available hotel in Bangalore under 3000 rupees per night.";
            messageInput.focus();
          });

          form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = messageInput.value.trim();
            if (!message) {
              responsePanel.hidden = false;
              responsePanel.className = "response is-error";
              result.textContent = "Enter a hotel request to get started.";
              responseMeta.textContent = "";
              tracePanel.hidden = true;
              trace.textContent = "";
              messageInput.focus();
              return;
            }

            responsePanel.hidden = false;
            responsePanel.className = "response";
            result.textContent = "Checking the demo inventory...";
            responseMeta.textContent = "";
            tracePanel.hidden = true;
            trace.textContent = "";
            sendButton.disabled = true;
            sendButton.setAttribute("aria-busy", "true");
            sendLabel.textContent = "Checking...";
            spinner.hidden = false;

            try {
              const response = await fetch("/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({message})
              });
              const body = await response.text();
              let data;
              try {
                data = body ? JSON.parse(body) : {};
              } catch {
                data = {detail: body};
              }
              if (!response.ok) {
                const detail = typeof data.detail === "string" ? data.detail : `Request failed (${response.status}).`;
                throw new Error(detail);
              }

              result.textContent = data.response || "The server returned no response.";
              const events = Array.isArray(data.events) ? data.events : [];
              responseMeta.textContent = events.length
                ? `${events.length} execution events captured.`
                : "No agent execution events were recorded for this response.";
              if (events.length) {
                traceSummary.textContent = `Execution trace · ${events.length} events`;
                trace.textContent = JSON.stringify(events, null, 2);
                tracePanel.hidden = false;
              }
            } catch (error) {
              responsePanel.className = "response is-error";
              result.textContent = error instanceof Error ? error.message : "The request could not be completed.";
              responseMeta.textContent = "Please retry. If the problem continues, check the service logs.";
            } finally {
              sendButton.disabled = false;
              sendButton.removeAttribute("aria-busy");
              sendLabel.textContent = "Ask AgentPulse";
              spinner.hidden = true;
            }
          });
        </script>
      </body>
    </html>
    """
