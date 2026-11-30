"""A stored policy cannot be read from the file store without the company key."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from core import tenant, tenant_repository
from scripts.worker import run_once
from services.api import app


class TestDocumentSecrecy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.env = patch.dict(
            os.environ,
            {
                "SQLITE_DB_PATH": os.path.join(self.tmp.name, "secret.db"),
                "OBJECT_STORE_PATH": os.path.join(self.tmp.name, "objects"),
                "OBJECT_STORE_BACKEND": "local",
                "JOB_KEY_PATH": os.path.join(self.tmp.name, "job_keys.db"),
                "JWT_SECRET": "test-secret",
                "VECTOR_STORE_BACKEND": "sqlite",
                "CACHE_BACKEND": "sqlite",
                "DOCUMENT_SECRECY": "1",
            },
        )
        self.env.start()
        tenant._IN_MEMORY_TENANTS.clear()
        tenant_repository._MEM_CONN = None
        self.client = TestClient(app)

    def tearDown(self):
        tenant._IN_MEMORY_TENANTS.clear()
        tenant_repository._MEM_CONN = None
        self.env.stop()
        self.tmp.cleanup()

    def _company(self) -> tuple[dict, dict]:
        response = self.client.post(
            "/v1/register",
            json={
                "name": "Locked Goods",
                "business_email": "locked@example.com",
                "password": "correct-horse",
                "company_size": "1–10",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["document_key"])
        self.assertNotIn(body["document_key"], body["token"])
        headers = {
            "Authorization": f"Bearer {body['token']}",
            "X-Document-Key": body["document_key"],
        }
        return body, headers

    def test_the_stored_policy_is_not_readable_and_preview_needs_the_key(self):
        _body, headers = self._company()
        import pymupdf

        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "1. Payment")
        page.insert_text((72, 96), "Pay within 30 days.")
        pdf = document.tobytes()
        document.close()
        uploaded = self.client.post(
            "/v1/policies",
            headers=headers,
            files={"files": ("policy.pdf", pdf, "application/pdf")},
        )
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        stored = list(Path(self.tmp.name, "objects").rglob("policy.pdf"))
        self.assertEqual(len(stored), 1)
        self.assertFalse(stored[0].read_bytes().startswith(b"%PDF"))
        self.assertNotIn(b"Pay within 30 days.", stored[0].read_bytes())
        missing = self.client.get(
            "/v1/policies/preview",
            headers={"Authorization": headers["Authorization"]},
        )
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(missing.json()["detail"], "Document key is required")
        with patch("services.contract_check.process_uploaded_files", return_value=["indexed"]):
            self.assertTrue(run_once())
        preview = self.client.get("/v1/policies/preview", headers=headers)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertGreaterEqual(preview.json()["pages"], 1)
        self.assertTrue(any(word["t"] == "Payment" for word in preview.json()["words"]))
        login = self.client.post(
            "/v1/login",
            json={"login_name": "locked@example.com", "password": "correct-horse"},
        )
        self.assertEqual(login.status_code, 200, login.text)
        self.assertEqual(login.json()["document_key"], headers["X-Document-Key"])
        self.assertNotIn(login.json()["document_key"], login.json()["token"])
        import sqlite3

        connection = sqlite3.connect(os.environ["SQLITE_DB_PATH"])
        locked = connection.execute(
            "SELECT document_key_locked FROM tenant_configs"
        ).fetchone()[0]
        connection.close()
        self.assertTrue(locked)
        self.assertNotIn(headers["X-Document-Key"], locked)

    def _pdf(self) -> bytes:
        import pymupdf

        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "1. Payment")
        page.insert_text((72, 96), "Pay within 30 days.")
        data = document.tobytes()
        document.close()
        return data

    def test_a_different_key_cannot_open_the_policy(self):
        from core.document_secrecy import encode_document_key

        _body, headers = self._company()
        uploaded = self.client.post(
            "/v1/policies",
            headers=headers,
            files={"files": ("policy.pdf", self._pdf(), "application/pdf")},
        )
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        with patch("services.contract_check.process_uploaded_files", return_value=["indexed"]):
            self.assertTrue(run_once())
        wrong = dict(headers)
        wrong["X-Document-Key"] = encode_document_key(os.urandom(32))
        preview = self.client.get("/v1/policies/preview", headers=wrong)
        self.assertEqual(preview.status_code, 400)
        self.assertEqual(preview.json()["detail"], "Document seal is not valid")

    def test_a_new_password_opens_the_same_key(self):
        _body, headers = self._company()
        changed = self.client.patch(
            "/v1/company",
            headers={"Authorization": headers["Authorization"]},
            json={"current_password": "correct-horse", "new_password": "new-secret-1"},
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(changed.json()["document_key"], headers["X-Document-Key"])
        again = self.client.post(
            "/v1/login",
            json={"login_name": "locked@example.com", "password": "new-secret-1"},
        )
        self.assertEqual(again.status_code, 200, again.text)
        self.assertEqual(again.json()["document_key"], headers["X-Document-Key"])
        old = self.client.post(
            "/v1/login",
            json={"login_name": "locked@example.com", "password": "correct-horse"},
        )
        self.assertEqual(old.status_code, 401)

    def test_delete_does_not_need_the_key_and_a_social_sign_in_does_not_return_it(self):
        from core.social_login import sign_in_company

        body, headers = self._company()
        created = self.client.post(
            "/v1/vendors",
            headers={"Authorization": headers["Authorization"]},
            json={"name": "Acme"},
        )
        self.assertEqual(created.status_code, 200, created.text)
        vendor_id = created.json()["vendor_id"]
        uploaded = self.client.post(
            f"/v1/vendors/{vendor_id}/contract",
            headers=headers,
            files={"contract": ("contract.pdf", self._pdf(), "application/pdf")},
        )
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        self.assertTrue(list(Path(self.tmp.name, "objects").rglob("contract.pdf")))
        removed = self.client.delete(
            f"/v1/vendors/{vendor_id}",
            headers={"Authorization": headers["Authorization"]},
        )
        self.assertEqual(removed.status_code, 200, removed.text)
        self.assertTrue(run_once())
        self.assertEqual(list(Path(self.tmp.name, "objects").rglob("contract.pdf")), [])
        session = sign_in_company(body["org_id"])
        self.assertNotIn("document_key", session)

    def test_a_finished_report_stays_sealed_until_the_key_is_sent(self):
        _body, headers = self._company()
        accepted = self.client.post(
            "/v1/checks",
            headers=headers,
            files={"contract": ("contract.pdf", self._pdf(), "application/pdf")},
        )
        self.assertEqual(accepted.status_code, 200, accepted.text)
        job_id = accepted.json()["job_id"]
        with patch(
            "services.contract_check.parse_vendor_contract",
            return_value=([{"text": "Pay within 30 days.", "clause_type": "Payment"}], False),
        ), patch(
            "services.contract_check.contract_graph.invoke",
            return_value={
                "answer": [{"clause_title": "Payment", "compliant": True}],
                "missing_clauses": [],
            },
        ):
            self.assertTrue(run_once())
        import sqlite3

        connection = sqlite3.connect(os.environ["SQLITE_DB_PATH"])
        stored = connection.execute(
            "SELECT result FROM jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()[0]
        connection.close()
        self.assertTrue(str(stored).startswith("ENC1:"))
        self.assertNotIn("Pay within 30 days.", str(stored))
        hidden = self.client.get(
            f"/v1/jobs/{job_id}",
            headers={"Authorization": headers["Authorization"]},
        )
        self.assertEqual(hidden.status_code, 400, hidden.text)
        self.assertEqual(hidden.json()["detail"], "Document key is required")
        self.assertNotIn("Payment", hidden.text)
        opened = self.client.get(f"/v1/jobs/{job_id}", headers=headers)
        self.assertEqual(opened.status_code, 200, opened.text)
        self.assertEqual(opened.json()["result"]["present_clauses"][0]["clause_title"], "Payment")

    def test_an_older_company_gets_a_key_on_the_next_password_login(self):
        with patch.dict(os.environ, {"DOCUMENT_SECRECY": "0"}):
            created = self.client.post(
                "/v1/register",
                json={
                    "name": "Older Goods",
                    "business_email": "older@example.com",
                    "password": "correct-horse",
                    "company_size": "1–10",
                },
            )
            self.assertEqual(created.status_code, 200, created.text)
            self.assertFalse(created.json()["document_key"])
        opened = self.client.post(
            "/v1/login",
            json={"login_name": "older@example.com", "password": "correct-horse"},
        )
        self.assertEqual(opened.status_code, 200, opened.text)
        self.assertTrue(opened.json()["document_key"])
        headers = {
            "Authorization": f"Bearer {opened.json()['token']}",
            "X-Document-Key": opened.json()["document_key"],
        }
        uploaded = self.client.post(
            "/v1/policies",
            headers=headers,
            files={"files": ("policy.pdf", self._pdf(), "application/pdf")},
        )
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        stored = list(Path(self.tmp.name, "objects").rglob("policy.pdf"))
        self.assertEqual(len(stored), 1)
        self.assertFalse(stored[0].read_bytes().startswith(b"%PDF"))

    def test_a_redis_cache_holds_the_job_key_for_another_copy(self):
        from core.document_secrecy import (
            forget_job_key,
            load_job_key,
            remember_job_key,
            set_document_key,
        )

        class Shared:
            def __init__(self):
                self.values = {}

            def set(self, key, value, ex=None):
                self.values[key] = value

            def get(self, key):
                return self.values.get(key)

            def delete(self, key):
                self.values.pop(key, None)

        shared = Shared()
        raw = os.urandom(32)
        set_document_key(raw)
        with patch.dict(os.environ, {"CACHE_BACKEND": "redis", "REDIS_URL": "redis://example"}):
            with patch("core.document_secrecy._redis_client", return_value=shared):
                remember_job_key("job-1")
                self.assertEqual(load_job_key("job-1"), raw)
                self.assertFalse(Path(self.tmp.name, "job_keys.db").exists())
                forget_job_key("job-1")
                self.assertIsNone(load_job_key("job-1"))
