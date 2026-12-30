"""Unit tests for NumberGateway, LLMNumericGuard, Tranche Optimizer, and Dissent Ledger."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.engine import UnderwritingEngine
from backend.number_gateway import LLMNumericGuard, NumberGateway


class TestUnderwritingDesk(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = UnderwritingEngine()

    def test_number_gateway_rejects_invented_numbers(self) -> None:
        gw = NumberGateway()
        gw.register("budget", 1_000_000, "₹10,00,000", "INR", "manager", "SIM")
        allowed = gw.allowed_numeric_strings()
        ok, bad = LLMNumericGuard.validate("Budget is ₹10,00,000 for C-007.", allowed)
        self.assertTrue(ok, f"Unexpected violations: {bad}")

        ok2, bad2 = LLMNumericGuard.validate("Guaranteed 9999999 views for ₹10,00,000.", allowed)
        self.assertFalse(ok2)
        self.assertIn("9999999", bad2)

    def test_tranche_budget_split_and_receipts(self) -> None:
        memo = self.engine.underwrite(
            "We are launching a sunscreen for college students and we have ₹10,00,000.",
            ["sunscreen", "college", "skincare"],
            1_000_000,
        )
        s = memo["summary"]
        self.assertEqual(s["pilot_inr"] + s["scale_inr"] + s["reserve_inr"], 1_000_000)
        self.assertGreater(len(memo["allocations"]), 2)
        for alloc in memo["allocations"]:
            self.assertRegex(alloc["creator_id"], r"^C-\d{3}$")
            self.assertLessEqual(alloc["p10_views"], alloc["p50_views"])
            self.assertLessEqual(alloc["p50_views"], alloc["p90_views"])
            self.assertIn(alloc["audit_grade"], ("TRUSTED", "VERIFY", "HIGH RISK"))

    def test_budget_cut_and_creator_challenge(self) -> None:
        memo = self.engine.underwrite(
            "We are launching a sunscreen for college students and we have ₹10,00,000.",
            ["sunscreen", "college", "skincare"],
            1_000_000,
        )
        cut = self.engine.challenge(memo, "Cut the budget to ₹6,00,000")
        self.assertEqual(cut["challenge_type"], "budget_reunderwrite")
        self.assertEqual(cut["diff"]["new_budget_inr"], 600_000)

        comp = self.engine.challenge(memo, "Why not C-007?")
        self.assertEqual(comp["challenge_type"], "creator_compare")
        self.assertEqual(comp["target_creator"]["creator_id"], "C-007")


if __name__ == "__main__":
    unittest.main()
