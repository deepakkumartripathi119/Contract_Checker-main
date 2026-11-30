"""A Kafka message runs its job, and a finished job is not run again."""

import unittest

from core.job_consumer import consume_value, next_finished, next_topic


class TestJobConsumer(unittest.TestCase):
    def test_three_finished_clauses_then_one_contract(self):
        finished = 0
        for _ in range(3):
            self.assertEqual(next_topic(finished, True, True), "clause")
            finished = next_finished(finished, "clause")
        self.assertEqual(finished, 3)
        self.assertEqual(next_topic(finished, True, True), "contract")
        self.assertEqual(next_finished(finished, "contract"), 0)
        self.assertEqual(next_topic(3, True, False), "clause")
        self.assertEqual(next_finished(3, "clause"), 1)
        self.assertEqual(next_topic(0, False, True), "contract")
        self.assertEqual(next_topic(1, False, False), "")
    def test_a_finished_job_is_not_run(self):
        ran = []
        self.assertTrue(consume_value(
            {"company_id": "acme", "job_id": "job-1", "object_key": "contracts/a.pdf"},
            lambda company, job: None,
            ran.append,
        ))
        self.assertEqual(ran, [])

    def test_a_queued_job_is_run_before_the_offset_can_be_saved(self):
        ran = []
        job = {"job_id": "job-1", "org_id": "acme", "kind": "contract.submitted", "files": []}
        self.assertTrue(consume_value(
            {"company_id": "acme", "job_id": "job-1", "object_key": "contracts/a.pdf"},
            lambda company, job_id: job,
            ran.append,
        ))
        self.assertEqual(ran, [job])

    def test_a_run_that_throws_does_not_save_the_offset(self):
        def explode(job):
            raise RuntimeError("still running")

        self.assertFalse(consume_value(
            {"company_id": "acme", "job_id": "job-1"},
            lambda company, job_id: {"job_id": "job-1"},
            explode,
        ))
        self.assertTrue(consume_value({"company_id": "", "job_id": "job-1"}, lambda *_: None, explode))

    def test_a_live_check_is_not_started_again(self):
        from core.jobs import LiveCheck

        ran = []
        self.assertFalse(consume_value(
            {"company_id": "acme", "job_id": "job-1"},
            lambda company, job_id: LiveCheck(),
            ran.append,
        ))
        self.assertEqual(ran, [])

    def test_a_fresh_running_row_waits_and_a_stale_one_is_taken(self):
        import os
        import sqlite3
        import tempfile
        from unittest.mock import patch

        from core import jobs

        handle, path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        try:
            with patch.dict(os.environ, {
                "VECTOR_STORE_BACKEND": "sqlite",
                "SQLITE_DB_PATH": path,
                "JOB_LEASE_SECONDS": "900",
            }, clear=False):
                jobs._jobs_ready_for = None
                jobs.ensure_jobs_table()
                connection = sqlite3.connect(path)
                connection.execute(
                    """
                    INSERT INTO jobs (job_id, org_id, kind, status, files, updated_at)
                    VALUES (?, ?, ?, ?, ?, datetime('now'))
                    """,
                    ("job-1", "acme", "contract.submitted", "running", "[]"),
                )
                connection.commit()
                connection.close()
                self.assertIsInstance(jobs.claim_message_job("acme", "job-1"), jobs.LiveCheck)
                connection = sqlite3.connect(path)
                connection.execute(
                    "UPDATE jobs SET updated_at = '2000-01-01 00:00:00' WHERE job_id = 'job-1'"
                )
                connection.commit()
                connection.close()
                claimed = jobs.claim_message_job("acme", "job-1")
                self.assertEqual(claimed["job_id"], "job-1")
                self.assertEqual(claimed["status"], "running")
        finally:
            jobs._jobs_ready_for = None
            os.remove(path)

    def test_the_retry_wait_doubles_and_stops_at_sixty_seconds(self):
        from core.job_consumer import capacity_error, retry_wait_seconds

        self.assertEqual(
            [retry_wait_seconds(n) for n in range(7)],
            [1, 2, 4, 8, 16, 32, 60],
        )

        class RateLimit(Exception):
            status_code = 429

        self.assertTrue(capacity_error(RateLimit()))
        self.assertFalse(capacity_error(ValueError("This file is not a PDF")))

    def test_the_third_job_failure_is_copied_to_the_dead_letter(self):
        import os
        from unittest.mock import patch

        from scripts.worker import run_claimed

        runs = {"n": 0}

        def boom(job):
            runs["n"] += 1
            raise ValueError("This file is not a PDF")

        with patch.dict(os.environ, {"DOCUMENT_SECRECY": "0", "CACHE_BACKEND": "sqlite"}, clear=False):
            with patch("scripts.worker.run_job", boom):
                with patch("scripts.worker.mark_failed") as failed:
                    with patch("scripts.worker.time.sleep"):
                        with patch("core.job_publisher.publish_dead", return_value=True) as dead:
                            with patch("core.jobs.extend_running_lease"):
                                with patch("core.document_secrecy.forget_job_key"):
                                    run_claimed({
                                    "job_id": "job-dead",
                                    "org_id": "acme",
                                    "kind": "contract.submitted",
                                    "files": [{"object_key": "contracts/a.pdf"}],
                                })
        self.assertEqual(runs["n"], 3)
        failed.assert_called_once()
        self.assertEqual(dead.call_args.args[1], "job-dead")
        self.assertEqual(dead.call_args.args[2], "contracts/a.pdf")
