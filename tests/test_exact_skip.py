"""An exact saved verdict does not embed the clause again."""

import unittest
from unittest.mock import MagicMock, patch


class _Tenant:
    active_policy_version = "1"
    silent_policy_behavior = "review_required"
    favorable_deviation_behavior = "compliant"


class _Cache:
    def get_verdict(self, *_args, **_kwargs):
        return {
            "compliant": True,
            "compliance_status": "compliant",
            "cached": True,
            "cache_tier": "tier1_exact",
        }


class TestExactSkip(unittest.TestCase):
    def test_every_exact_hit_skips_the_embedding_call(self):
        from pipeline.nodes.compliance_checker import compliance_checker

        embedder = MagicMock(side_effect=AssertionError("embedding model was called"))
        clauses = [
            {"text": "Pay in 30 days.", "clause_type": "Payment"},
            {"text": "Disputes go to arbitration.", "clause_type": "Disputes"},
        ]
        with patch("pipeline.nodes.compliance_checker.get_cache", return_value=_Cache()), \
             patch("core.tenant.get_tenant_config", return_value=_Tenant()), \
             patch("core.model.get_embedding_model", embedder):
            answers = []
            for clause in clauses:
                result = compliance_checker({
                    "org_id": "nexify",
                    "clause": clause,
                    "clause_embedding": [0.1],
                })
                answers.extend(result["answer"])

        embedder.assert_not_called()
        self.assertEqual(len(answers), 2)
        self.assertTrue(all(row["cache_tier"] == "tier1_exact" for row in answers))
