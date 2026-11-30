"""The job message is the company, the job, and the file key."""

import unittest

from core.job_message import CLAUSE_TOPIC, PARTITIONS, TOPIC, clause_message, job_message, message_key


class TestJobMessage(unittest.TestCase):
    def test_the_topic_has_two_partitions(self):
        self.assertEqual(TOPIC, "contract-checker-jobs")
        self.assertEqual(PARTITIONS, 2)

    def test_a_message_keeps_three_fields_and_the_job_id_is_the_key(self):
        message = job_message("acme", "job-1", "contracts/file.pdf")
        self.assertEqual(
            list(message),
            ["company_id", "job_id", "object_key"],
        )
        self.assertEqual(message_key(message), "job-1")

    def test_a_blank_field_is_rejected(self):
        with self.assertRaises(ValueError):
            job_message("acme", "  ", "contracts/file.pdf")

    def test_a_clause_message_names_the_company_and_the_job(self):
        self.assertEqual(CLAUSE_TOPIC, "contract-checker-clauses")
        self.assertEqual(PARTITIONS, 2)
        message = clause_message("acme", "job-1")
        self.assertEqual(list(message), ["company_id", "job_id"])
        self.assertNotIn("clause_text", message)
        with self.assertRaises(ValueError):
            clause_message(" ", "job-1")
