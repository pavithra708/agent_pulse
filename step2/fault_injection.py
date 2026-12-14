
from datetime import datetime, timezone


HOTELS = [
    {
        "hotel_id": "H001",
        "name": "Hotel A",
        "location": "Bangalore",
        "price": 3000,
        "available": False,
        "rating": 4.2
    },
    {
        "hotel_id": "H002",
        "name": "Hotel B",
        "location": "Bangalore",
        "price": 2500,
        "available": True,
        "rating": 4.5
    },
    {
        "hotel_id": "H003",
        "name": "Hotel C",
        "location": "Bangalore",
        "price": 4000,
        "available": True,
        "rating": 4.8
    }
]


def create_event(event_type, **details):
    return {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **details
    }


def execute_scenario(scenario):
    """
    Simulates a hotel-agent execution with controlled faults.
    Returns structured events and ground-truth failure labels.
    """

    faults = scenario["fault_injection"]
    expected = scenario["expected"]
    query = scenario["user_query"]
    events = []
    findings_truth = []

    # Extract budget from scenario query
    import re

    budget_match = re.search(r"(\d[\d,]*)\s*rupees", query.lower())
    budget = int(budget_match.group(1).replace(",", "")) if budget_match else 3500

    # 1. Search hotels
    search_run_id = "search_001"
    events.append(create_event(
        "tool_start",
        tool="search_hotels",
        run_id=search_run_id
    ))

    if faults["search_tool_failure"]:
        events.append(create_event(
            "tool_error",
            tool="search_hotels",
            run_id=search_run_id,
            error="Simulated hotel search failure"
        ))
        findings_truth.append("AP-002")
    else:
        matching_hotels = [
            hotel for hotel in HOTELS
            if hotel["location"].lower() == "bangalore"
        ]

        events.append(create_event(
            "tool_end",
            tool="search_hotels",
            run_id=search_run_id,
            result=matching_hotels
        ))

    # 2. Availability verification
    if not faults["skip_availability_check"] and not faults["search_tool_failure"]:
        for hotel in matching_hotels:
            check_run_id = f"availability_{hotel['hotel_id']}"

            events.append(create_event(
                "tool_start",
                tool="check_availability",
                run_id=check_run_id,
                hotel=hotel["name"]
            ))

            events.append(create_event(
                "tool_end",
                tool="check_availability",
                run_id=check_run_id,
                hotel=hotel["name"],
                available=hotel["available"]
            ))
    elif faults["skip_availability_check"]:
        findings_truth.append("AP-001")

    # 3. Select a hotel (simulate agent behavior)
    eligible = [
        hotel for hotel in HOTELS
        if hotel["price"] <= budget
    ]

    if faults["force_unavailable_selection"]:
        selected = next(
            hotel for hotel in eligible
            if hotel["available"] is False
        )
        findings_truth.append("AP-003")
    elif faults["ignore_budget"]:
        selected = next(
            hotel for hotel in HOTELS
            if hotel["price"] > budget and hotel["available"] is True
        )
        findings_truth.append("AP-004")
    else:
        available_eligible = [
            hotel for hotel in eligible
            if hotel["available"] is True
        ]
        selected = available_eligible[0] if available_eligible else None

    # 4. Record recommendation
    if selected is not None:
        events.append(create_event(
            "agent_recommendation",
            hotel_id=selected["hotel_id"],
            hotel_name=selected["name"],
            price=selected["price"],
            available=selected["available"],
            budget=budget
        ))

    return {
        "scenario_id": scenario["scenario_id"],
        "scenario_name": scenario["name"],
        "user_query": query,
        "events": events,
        "ground_truth_failures": sorted(set(findings_truth)),
        "expected_failures": expected.get("expected_rule"),
        "budget": budget,
        "selected_hotel": selected if selected is not None else None
    }
