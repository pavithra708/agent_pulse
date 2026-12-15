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
        page = home()
        self.assertIn("Demo inventory · Bangalore only", page)
        self.assertIn("Use example", page)
        self.assertIn("Execution trace", page)

    def test_unknown_city_returns_no_hotels_without_invoking_agent(self):
        hotel_data_module = types.ModuleType("hotel_data")
        hotel_data_module.HOTELS = [
            {"location": "Bangalore"},
        ]

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            with patch.dict(sys.modules, {"hotel_data": hotel_data_module}):
                result = chat(
                    ChatRequest(
                        message="Find me a hotel in mumbai under 3500 rupees."
                    )
                )

        self.assertEqual(result["response"], "No hotels found for Mumbai.")
        self.assertEqual(result["events"], [])


if __name__ == "__main__":
    unittest.main()
