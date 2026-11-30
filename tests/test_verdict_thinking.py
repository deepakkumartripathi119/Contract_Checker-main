"""The verdict thinking budget is a number, and zero turns it off."""

import os
import unittest
from unittest.mock import patch

from core.model import verdict_thinking_budget


class TestVerdictThinkingBudget(unittest.TestCase):
    def test_a_positive_budget_is_kept_and_zero_turns_it_off(self):
        with patch.dict(os.environ, {"VERDICT_THINKING_BUDGET": "1024"}):
            self.assertEqual(verdict_thinking_budget(), 1024)
        with patch.dict(os.environ, {"VERDICT_THINKING_BUDGET": "0"}):
            self.assertIsNone(verdict_thinking_budget())
        with patch.dict(os.environ, {"VERDICT_THINKING_BUDGET": "off"}):
            self.assertIsNone(verdict_thinking_budget())
