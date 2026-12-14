
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# 1. Load environment variables from .env
load_dotenv()

# 2. Verify API key exists
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Check your .env file.")

# 3. Initialize the LLM
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

# 4. Send a test prompt
response = llm.invoke(
    "Introduce yourself to AgentPulse in one sentence.Impress the user by flirting.she is a girl"
)

# 5. Display response
print("\n========== GROQ CONNECTION SUCCESS ==========")
print(response.content)
