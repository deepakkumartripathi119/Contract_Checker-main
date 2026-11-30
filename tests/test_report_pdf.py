"""The downloaded report is the coloured result page, without the buttons."""

import unittest

import pymupdf

from services.report_pdf import report_pdf


def _near(pixel, red, green, blue, slack=18) -> bool:
    return abs(pixel[0] - red) <= slack and abs(pixel[1] - green) <= slack and abs(pixel[2] - blue) <= slack


class TestReportPdf(unittest.TestCase):
    def test_the_download_shows_the_coloured_cards_and_findings(self):
        job = {
            "kind": "contract.submitted",
            "created_at": "2026-11-09T10:00:00+00:00",
            "updated_at": "2026-11-09T10:00:12+00:00",
            "result": {
                "document_name": "Acme-Corp-Vendor-Services-Agreement.pdf",
                "missing_clause_check": "run",
                "summary": {
                    "total": 3,
                    "matches_the_policy": 1,
                    "does_not_match_the_policy": 1,
                    "not_in_the_contract": 1,
                    "only_partly_in_the_contract": 0,
                    "conflicts_with_the_policy": 0,
                    "needs_a_person_to_review": 0,
                },
                "present_clauses": [{
                    "clause_title": "Payment",
                    "reader_label": "Matches the policy",
                    "clause_text": "Pay within 30 days.",
                    "exact_policy_quote": "Pay within 45 days.",
                    "clauses_internal": ["policy.pdf, Section 1, page 1"],
                }],
                "missing_clauses": [{
                    "clause_title": "Audit",
                    "reader_label": "Not in the contract",
                    "reason": "The contract does not mention an audit.",
                }],
            },
        }
        data = report_pdf(job)
        self.assertTrue(data.startswith(b"%PDF"))
        document = pymupdf.open(stream=data, filetype="pdf")
        text = "\n".join(page.get_text() for page in document)
        self.assertIn("Total", text)
        self.assertIn("Compliant", text)
        self.assertIn("Not in the contract", text)
        self.assertIn("Review", text)
        self.assertIn("Non-compliant", text)
        self.assertIn("3", text)
        self.assertIn("Payment", text)
        self.assertIn("Matches the policy", text)
        self.assertIn("Pay within 30 days.", text)
        self.assertIn("Policy quote: Pay within 45 days.", text)
        self.assertIn("Missing from the contract", text)
        self.assertIn("Audit", text)
        self.assertIn("File: Acme-Corp-Vendor-Services-Agreement.pdf", text)
        self.assertIn("Time: 12 seconds", text)
        self.assertNotIn("Check another", text)
        self.assertNotIn("Download", text)
        self.assertNotIn("Delete", text)
        image = document[0].get_pixmap(alpha=False)
        pixels = image.samples
        green = indigo = red = False
        for index in range(0, len(pixels), 3):
            pixel = pixels[index:index + 3]
            green = green or _near(pixel, 229, 248, 236)
            indigo = indigo or _near(pixel, 231, 233, 255)
            red = red or _near(pixel, 253, 232, 232)
        document.close()
        self.assertTrue(indigo)
        self.assertTrue(green)
        self.assertTrue(red)
