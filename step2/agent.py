
import os
from dotenv import load_dotenv
from recorder import TrajectoryRecorder
from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent

load_dotenv()

# -------------------------------
# 1. MOCK HOTEL DATABASE
# -------------------------------

HOTELS = [
    {
        "name": "Hotel A",
        "location": "Bangalore",
        "price": 3000,
        "available": False,
            "rating": 4.2
    },
    {
        "name": "Hotel B",
        "location": "Bangalore",
        "price": 2500,
        "available": True,
        "rating": 4.5
    },
    {
        "name": "Hotel C",
        "location": "Bangalore",
        "price": 4000,
        "available": True,
        "rating": 4.8
    }
]


# -------------------------------
# 2. DEFINE TOOLS
# -------------------------------

@tool
def search_hotels(location: str):
    """Search for hotels in a given location.
    Returns hotel names, prices, ratings, and availability status."""
    
    results = [
        hotel for hotel in HOTELS
        if hotel["location"].lower() == location.lower()
    ]

    return results


@tool
def check_availability(hotel_name: str):
    """Check whether a particular hotel is currently available."""

    for hotel in HOTELS:
        if hotel["name"].lower() == hotel_name.lower():
            return {
                "hotel": hotel["name"],
                "available": hotel["available"]
            }

    return {
        "hotel": hotel_name,
        "available": False,
        "error": "Hotel not found"
    }


# -------------------------------
# 3. INITIALIZE THE LLM
# -------------------------------

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)


# -------------------------------
# 4. CREATE THE AGENT
# -------------------------------

tools = [search_hotels, check_availability]

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt="""
You are AgentPulse's hotel booking assistant.

Your job is to help users find suitable hotels.

Rules:
1. Always search hotels before making recommendations.
2. Check availability for hotels before recommending them.
3. Never recommend an unavailable hotel.
4. Consider the user's budget if one is provided.
5. Be transparent about the hotel's price and rating.
6. Do not claim that a booking has been made.
7. Recommend the best matching available hotel.
8. If hotel search returns no matches, say no hotels were found in the requested location.
"""
)


# -------------------------------
# 5. RUN THE AGENT
# -------------------------------

if __name__ == "__main__":

    user_query = input(
        "\nWhat kind of hotel are you looking for? "
    )

    recorder = TrajectoryRecorder()


    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": user_query
                }
            ]
        },
        config={
            "callbacks": [recorder]
        }
    )

    final_response = result["messages"][-1].content

    print("\n========== AGENT RESPONSE ==========\n")
    print(final_response)

    # Save the observable execution trajectory
    saved_file = recorder.save(
        user_query=user_query,
        final_response=final_response
    )

    print("\n========== TRAJECTORY RECORDED ==========")
    print(f"Events captured: {len(recorder.events)}")
    print(f"Saved to: {saved_file}")
