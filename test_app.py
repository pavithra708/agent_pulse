import os
import sys
import types
import unittest
from unittest.mock import patch

from app import ChatRequest, _extract_requested_location, chat, home


class AppChatTests(unittest.TestCase):
    def test_extracts_requested_location(self):
        self.assertEqual(
            _extract_requested_location(
                "Find a hotel in New Delhi under 3500 rupees."
            ),
            "New Delhi",
        )

    def test_home_page_shows_supported_query(self):
        self.assertIn(
            "Demo hotel data is available for Bangalore only.",
            home(),
        )

    def test_unknown_city_returns_no_hotels_without_invoking_agent(self):
        agent_module = types.ModuleType("agent")
        agent_module.HOTELS = [
            {"location": "Bangalore"},
        ]
        agent_module.agent = types.SimpleNamespace(
            invoke=lambda *args, **kwargs: self.fail("Agent should not be invoked")
        )
        agent_module.TrajectoryRecorder = object

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            with patch.dict(sys.modules, {"agent": agent_module}):
                result = chat(
                    ChatRequest(
                        message="Find me a hotel in mumbai under 3500 rupees."
                    )
                )

        self.assertEqual(result["response"], "No hotels found for Mumbai.")
        self.assertEqual(result["events"], [])


if __name__ == "__main__":
    unittest.main()
