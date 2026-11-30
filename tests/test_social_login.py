"""Google and LinkedIn sign in a company. A new email opens registration."""

import os
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote_plus, urlparse

from fastapi.testclient import TestClient

from core import tenant, tenant_repository
from core.people import person_by_provider
from core.social_login import sign_state
from services.api import app
from services.company_login import company_from_token


class TestSocialLogin(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.env = patch.dict(
            os.environ,
            {
                "SQLITE_DB_PATH": os.path.join(self.tmp.name, "tenants.db"),
                "OBJECT_STORE_PATH": os.path.join(self.tmp.name, "objects"),
                "OBJECT_STORE_BACKEND": "local",
                "JWT_SECRET": "test-secret",
                "DOCUMENT_SECRECY": "0",
                "VECTOR_STORE_BACKEND": "sqlite",
                "PUBLIC_BASE_URL": "http://127.0.0.1:8080",
                "GOOGLE_CLIENT_ID": "",
                "GOOGLE_CLIENT_SECRET": "",
                "LINKEDIN_CLIENT_ID": "",
                "LINKEDIN_CLIENT_SECRET": "",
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

    def _register(self) -> None:
        response = self.client.post(
            "/v1/register",
            json={
                "name": "Nexify",
                "business_email": "owner@nexify.example",
                "password": "correct-horse",
                "company_size": "1–10",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)

    def test_google_without_a_client_id_does_not_sign_in(self):
        response = self.client.get("/v1/auth/google", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("not configured", unquote_plus(response.headers["location"]))
        self.assertNotIn("accounts.google.com", response.headers["location"])

    def test_google_starts_at_google_when_configured(self):
        os.environ["GOOGLE_CLIENT_ID"] = "google-client"
        os.environ["GOOGLE_CLIENT_SECRET"] = "google-secret"
        response = self.client.get("/v1/auth/google", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        location = urlparse(response.headers["location"])
        self.assertEqual(location.netloc, "accounts.google.com")
        query = parse_qs(location.query)
        self.assertEqual(query["client_id"], ["google-client"])
        self.assertEqual(
            query["redirect_uri"],
            ["http://127.0.0.1:8080/v1/auth/google/callback"],
        )
        self.assertIn("email", query["scope"][0])

    def test_google_signs_in_the_company_with_that_email(self):
        self._register()
        os.environ["GOOGLE_CLIENT_ID"] = "google-client"
        os.environ["GOOGLE_CLIENT_SECRET"] = "google-secret"
        state = sign_state("google")
        with patch("core.social_login._post_form", return_value={"access_token": "provider-token"}), \
             patch("core.social_login._get_json", return_value={
                 "sub": "google-subject",
                 "email": "owner@nexify.example",
                 "name": "Owner",
             }):
            response = self.client.get(
                "/v1/auth/google/callback",
                params={"code": "auth-code", "state": state},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 302)
        fields = parse_qs(urlparse(response.headers["location"]).fragment)
        self.assertEqual(company_from_token(fields["token"][0]), fields["org_id"][0])
        self.assertEqual(fields["name"], ["Nexify"])
        stored = person_by_provider("google", "google-subject")
        self.assertEqual(stored["org_id"], fields["org_id"][0])
        self.assertEqual(stored["email"], "owner@nexify.example")

    def _new_google_email(self):
        os.environ["GOOGLE_CLIENT_ID"] = "google-client"
        os.environ["GOOGLE_CLIENT_SECRET"] = "google-secret"
        state = sign_state("google")
        with patch("core.social_login._post_form", return_value={"access_token": "provider-token"}), \
             patch("core.social_login._get_json", return_value={
                 "sub": "new-person",
                 "email": "nobody@example.com",
                 "name": "Nobody",
             }):
            response = self.client.get(
                "/v1/auth/google/callback",
                params={"code": "auth-code", "state": state},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 302)
        fields = parse_qs(urlparse(response.headers["location"]).fragment)
        self.assertNotIn("token", fields)
        self.assertEqual(fields["email"], ["nobody@example.com"])
        self.assertEqual(fields["provider"], ["Google"])
        self.assertTrue(fields["social_register"][0])
        self.assertIsNone(person_by_provider("google", "new-person"))
        self.assertIsNone(tenant_repository.get_tenant_repository().find_by_login("nobody@example.com"))
        return fields["social_register"][0]

    def test_an_unknown_email_opens_registration_without_creating_a_company(self):
        self._new_google_email()

    def test_registering_from_google_creates_the_company_and_the_person(self):
        proof = self._new_google_email()
        response = self.client.post(
            "/v1/register",
            json={
                "name": "Nobody Goods",
                "business_email": "nobody@example.com",
                "password": "correct-horse",
                "company_size": "1–10",
                "industry": "Goods",
                "headquarters": "Pune",
                "social_proof": proof,
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(company_from_token(body["token"]), body["org_id"])
        self.assertEqual(body["name"], "Nobody Goods")
        stored = person_by_provider("google", "new-person")
        self.assertEqual(stored["org_id"], body["org_id"])
        self.assertEqual(stored["email"], "nobody@example.com")
        company = tenant_repository.get_tenant_repository().find_by_login("nobody@example.com")
        self.assertEqual(company.org_id, body["org_id"])

    def test_a_social_registration_cannot_use_a_different_email(self):
        proof = self._new_google_email()
        response = self.client.post(
            "/v1/register",
            json={
                "name": "Nobody Goods",
                "business_email": "other@example.com",
                "password": "correct-horse",
                "company_size": "1–10",
                "social_proof": proof,
            },
        )
        self.assertEqual(response.status_code, 400, response.text)
        self.assertIn("Google or LinkedIn", response.json()["detail"])
        self.assertIsNone(person_by_provider("google", "new-person"))
        self.assertIsNone(tenant_repository.get_tenant_repository().find_by_login("other@example.com"))

    def test_a_bad_registration_proof_is_rejected(self):
        response = self.client.post(
            "/v1/register",
            json={
                "name": "Nobody Goods",
                "business_email": "nobody@example.com",
                "password": "correct-horse",
                "company_size": "1–10",
                "social_proof": "not-a-proof",
            },
        )
        self.assertEqual(response.status_code, 400, response.text)
        self.assertIn("Register again", response.json()["detail"])
        self.assertIsNone(tenant_repository.get_tenant_repository().find_by_login("nobody@example.com"))

    def test_linkedin_without_an_email_does_not_sign_in_a_new_person(self):
        os.environ["LINKEDIN_CLIENT_ID"] = "linkedin-client"
        os.environ["LINKEDIN_CLIENT_SECRET"] = "linkedin-secret"
        state = sign_state("linkedin")
        with patch("core.social_login._post_form", return_value={"access_token": "provider-token"}), \
             patch("core.social_login._get_json", return_value={"sub": "linkedin-subject", "name": "No Email"}):
            response = self.client.get(
                "/v1/auth/linkedin/callback",
                params={"code": "auth-code", "state": state},
                follow_redirects=False,
            )
        self.assertIn("did not share an email", unquote_plus(response.headers["location"]))
        self.assertIsNone(person_by_provider("linkedin", "linkedin-subject"))

    def test_a_bad_state_is_rejected(self):
        os.environ["GOOGLE_CLIENT_ID"] = "google-client"
        os.environ["GOOGLE_CLIENT_SECRET"] = "google-secret"
        response = self.client.get(
            "/v1/auth/google/callback",
            params={"code": "auth-code", "state": "not-a-state"},
            follow_redirects=False,
        )
        self.assertIn("could not be confirmed", unquote_plus(response.headers["location"]))
