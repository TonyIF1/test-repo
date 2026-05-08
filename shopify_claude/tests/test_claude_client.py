"""Unit tests for ClaudeClient helpers (no API calls)."""

import json
import unittest
from unittest.mock import MagicMock, patch


class TestClaudeClientParsing(unittest.TestCase):
    """Test JSON parsing in classify_order_risk without hitting the API."""

    def _make_client(self, raw_response: str):
        with patch("shopify_claude.claude_client.anthropic.Anthropic"):
            from shopify_claude.claude_client import ClaudeClient
            client = ClaudeClient()
            client.complete = MagicMock(return_value=raw_response)
            return client

    def test_valid_json_response(self):
        payload = json.dumps({
            "risk_level": "low",
            "risk_score": 10,
            "flags": [],
            "recommendation": "fulfill",
            "reasoning": "All signals nominal",
        })
        client = self._make_client(payload)
        result = client.classify_order_risk({"id": 1})
        self.assertEqual(result["risk_level"], "low")
        self.assertEqual(result["recommendation"], "fulfill")

    def test_markdown_fenced_json(self):
        payload = "```json\n" + json.dumps({
            "risk_level": "high",
            "risk_score": 90,
            "flags": ["mismatched_billing"],
            "recommendation": "cancel",
            "reasoning": "High risk detected",
        }) + "\n```"
        client = self._make_client(payload)
        result = client.classify_order_risk({"id": 2})
        self.assertEqual(result["risk_level"], "high")

    def test_malformed_json_fallback(self):
        client = self._make_client("not valid json at all")
        result = client.classify_order_risk({"id": 3})
        self.assertEqual(result["recommendation"], "review")
        self.assertIn("parse_error", result["flags"])


if __name__ == "__main__":
    unittest.main()
