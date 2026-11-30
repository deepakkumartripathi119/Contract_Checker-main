"""A job message is sent only after its database transaction commits."""

import os
import unittest
from unittest.mock import patch

from core.job_publisher import publish_clause, publish_job
from core.jobs import _in_transaction


class TestJobPublisher(unittest.TestCase):
    def test_publish_is_skipped_when_kafka_is_not_configured(self):
        with patch.dict(os.environ, {"KAFKA_BOOTSTRAP_SERVERS": ""}, clear=False):
            self.assertFalse(publish_job("acme", "job-1", "contracts/a.pdf"))

    def test_publish_sends_the_job_id_as_the_record_key(self):
        sent = {}

        class FakeProducer:
            def send(self, topic, key, value):
                sent["topic"] = topic
                sent["key"] = key
                sent["value"] = value

            def flush(self, timeout=None):
                sent["flushed"] = True

        with patch.dict(os.environ, {"KAFKA_BOOTSTRAP_SERVERS": "kafka:19092"}, clear=False):
            with patch("core.job_publisher._producer", return_value=FakeProducer()):
                self.assertTrue(publish_job("acme", "job-1", "contracts/a.pdf"))
        self.assertEqual(sent["topic"], "contract-checker-jobs")
        self.assertEqual(sent["key"], "job-1")
        self.assertEqual(sent["value"]["company_id"], "acme")
        self.assertEqual(sent["value"]["object_key"], "contracts/a.pdf")
        self.assertNotIn("pdf", sent["value"])

    def test_a_failed_transaction_does_not_publish(self):
        published = []

        def write(connection, postgres):
            from core.job_publisher import note_job_publish
            note_job_publish("acme", "job-1", "contracts/a.pdf")
            raise RuntimeError("rolled back")

        with patch.dict(os.environ, {"VECTOR_STORE_BACKEND": "sqlite"}, clear=False):
            with patch("core.job_publisher.publish_job", side_effect=published.append):
                with self.assertRaises(RuntimeError):
                    _in_transaction(write)
        self.assertEqual(published, [])

    def test_a_committed_transaction_publishes_the_noted_message(self):
        published = []

        def write(connection, postgres):
            from core.job_publisher import note_job_publish
            note_job_publish("acme", "job-1", "contracts/a.pdf")

        with patch.dict(os.environ, {"VECTOR_STORE_BACKEND": "sqlite"}, clear=False):
            with patch("core.job_publisher.publish_job", side_effect=lambda *args: published.append(args)):
                _in_transaction(write)
        self.assertEqual(published, [("acme", "job-1", "contracts/a.pdf")])

    def test_a_clause_message_is_sent_without_the_text(self):
        sent = {}

        class FakeProducer:
            def send(self, topic, key, value):
                sent["topic"] = topic
                sent["key"] = key
                sent["value"] = value

            def flush(self, timeout=None):
                sent["flushed"] = True

        with patch.dict(os.environ, {"KAFKA_BOOTSTRAP_SERVERS": "kafka:19092"}, clear=False):
            with patch("core.job_publisher._producer", return_value=FakeProducer()):
                self.assertTrue(publish_clause("acme", "job-1"))
        self.assertEqual(sent["topic"], "contract-checker-clauses")
        self.assertEqual(sent["key"], "job-1")
        self.assertEqual(sent["value"], {"company_id": "acme", "job_id": "job-1"})

    def test_a_committed_transaction_publishes_the_clause(self):
        published = []

        def write(connection, postgres):
            from core.job_publisher import note_clause_publish
            note_clause_publish("acme", "job-1")

        with patch.dict(os.environ, {"VECTOR_STORE_BACKEND": "sqlite"}, clear=False):
            with patch("core.job_publisher.publish_clause", side_effect=lambda *args: published.append(args)):
                _in_transaction(write)
        self.assertEqual(published, [("acme", "job-1")])

    def test_a_failed_transaction_does_not_publish_a_clause(self):
        published = []

        def write(connection, postgres):
            from core.job_publisher import note_clause_publish
            note_clause_publish("acme", "job-1")
            raise RuntimeError("rolled back")

        with patch.dict(os.environ, {"VECTOR_STORE_BACKEND": "sqlite"}, clear=False):
            with patch("core.job_publisher.publish_clause", side_effect=lambda *args: published.append(args)):
                with self.assertRaises(RuntimeError):
                    _in_transaction(write)
        self.assertEqual(published, [])
