# AgentPulse

AgentPulse is a FastAPI-hosted hotel-agent reliability demo and benchmark.

## Local setup

1. Copy `.env.example` to `.env`.
2. Set `GROQ_API_KEY`.
3. Install dependencies: `pip install -r requirements.txt`
4. Start the service: `uvicorn app:app --reload`
5. Open `http://localhost:8000`.

## Using the demo

The hotel inventory is mock data for Bangalore only. Try this request:

> Find me an available hotel in Bangalore under 3000 rupees per night.

Requests for other cities return a no-hotels-found message. This demo does not use live hotel inventory or make bookings.

## API

- `GET /health` - service and API-key status
- `POST /chat` - send a hotel-agent request
- `GET /benchmark` - execute benchmark scenarios
- `GET /docs` - interactive Swagger documentation

## Render deployment

1. Push this project to GitHub.
2. Create a Render Web Service from the repository.
3. Set the environment variable `GROQ_API_KEY` to a newly issued key.
4. Render will use `render.yaml` for the build and start commands.
