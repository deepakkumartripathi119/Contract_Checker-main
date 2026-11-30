"""Google and LinkedIn sign-in for a company.

The company password still works when these providers are down. A known email
signs that company in and stores the person. An unknown email opens the
existing company register form. The provider does not create the company by
itself.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request

from core.people import person_by_provider, remember_person
from core.tenant import advance_login_session, find_tenant_by_login
from services.company_login import _b64, _b64_decode, _secret, issue_token

_STATE_SECONDS = 10 * 60
_REGISTER_SECONDS = 30 * 60


class NeedsRegistration(Exception):
    """The provider email is not a company yet. The page opens registration."""

    def __init__(self, proof: str, email: str, name: str, provider_label: str) -> None:
        super().__init__(email)
        self.proof = proof
        self.email = email
        self.name = name
        self.provider_label = provider_label

_PROVIDERS = {
    "google": {
        "auth": "https://accounts.google.com/o/oauth2/v2/auth",
        "token": "https://oauth2.googleapis.com/token",
        "userinfo": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
        "id_env": "GOOGLE_CLIENT_ID",
        "secret_env": "GOOGLE_CLIENT_SECRET",
    },
    "linkedin": {
        "auth": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "userinfo": "https://api.linkedin.com/v2/userinfo",
        "scope": "openid profile email",
        "id_env": "LINKEDIN_CLIENT_ID",
        "secret_env": "LINKEDIN_CLIENT_SECRET",
    },
}


def public_base() -> str:
    return os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:8080").rstrip("/")


def redirect_uri(provider: str) -> str:
    return f"{public_base()}/v1/auth/{provider}/callback"


def _client(provider: str) -> tuple[str, str]:
    spec = _PROVIDERS[provider]
    client_id = (os.getenv(spec["id_env"]) or "").strip()
    secret = (os.getenv(spec["secret_env"]) or "").strip()
    if not client_id or not secret:
        raise RuntimeError(f"{provider.title()} sign-in is not configured")
    return client_id, secret


def sign_state(provider: str) -> str:
    payload = _b64(json.dumps({
        "p": provider,
        "exp": int(time.time()) + _STATE_SECONDS,
    }).encode("utf-8"))
    signature = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).digest()
    return f"{payload}.{_b64(signature)}"


def read_state(provider: str, state: str) -> None:
    try:
        payload, signature = state.split(".")
        expected = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_decode(signature), expected):
            raise ValueError("Sign-in could not be confirmed")
        body = json.loads(_b64_decode(payload))
    except (ValueError, json.JSONDecodeError):
        raise ValueError("Sign-in could not be confirmed") from None
    if body.get("p") != provider or int(body.get("exp", 0)) < int(time.time()):
        raise ValueError("Sign-in could not be confirmed")


def authorize_url(provider: str) -> str:
    if provider not in _PROVIDERS:
        raise ValueError("Unknown sign-in")
    client_id, _secret_value = _client(provider)
    spec = _PROVIDERS[provider]
    query = urllib.parse.urlencode({
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri(provider),
        "scope": spec["scope"],
        "state": sign_state(provider),
    })
    return f"{spec['auth']}?{query}"


def _post_form(url: str, fields: dict[str, str]) -> dict:
    data = urllib.parse.urlencode(fields).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_json(url: str, token: str) -> dict:
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def provider_profile(provider: str, code: str) -> dict:
    """Exchange the code and return subject, email, and name."""
    client_id, secret = _client(provider)
    spec = _PROVIDERS[provider]
    token = _post_form(spec["token"], {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri(provider),
        "client_id": client_id,
        "client_secret": secret,
    })
    access = str(token.get("access_token") or "")
    if not access:
        raise ValueError("Sign-in could not be confirmed")
    profile = _get_json(spec["userinfo"], access)
    subject = str(profile.get("sub") or "")
    if not subject:
        raise ValueError("Sign-in could not be confirmed")
    return {
        "subject": subject,
        "email": str(profile.get("email") or "").strip().lower(),
        "name": str(profile.get("name") or "").strip(),
    }


def provider_label(provider: str) -> str:
    return "LinkedIn" if provider == "linkedin" else "Google"


def registration_proof(provider: str, profile: dict) -> str:
    """A short-lived proof that this provider account may register one company."""
    payload = _b64(json.dumps({
        "p": provider,
        "sub": profile["subject"],
        "email": profile["email"],
        "name": profile.get("name") or "",
        "exp": int(time.time()) + _REGISTER_SECONDS,
    }).encode("utf-8"))
    signature = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).digest()
    return f"{payload}.{_b64(signature)}"


def read_registration_proof(proof: str) -> dict:
    try:
        payload, signature = proof.split(".")
        expected = hmac.new(_secret(), payload.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_decode(signature), expected):
            raise ValueError("Register again from Google or LinkedIn")
        body = json.loads(_b64_decode(payload))
    except (ValueError, json.JSONDecodeError):
        raise ValueError("Register again from Google or LinkedIn") from None
    if int(body.get("exp", 0)) < int(time.time()):
        raise ValueError("Register again from Google or LinkedIn")
    provider = str(body.get("p") or "")
    subject = str(body.get("sub") or "")
    email = str(body.get("email") or "").strip().lower()
    if provider not in _PROVIDERS or not subject or not email:
        raise ValueError("Register again from Google or LinkedIn")
    return {
        "provider": provider,
        "subject": subject,
        "email": email,
        "name": str(body.get("name") or "").strip(),
    }


def company_for_profile(provider: str, profile: dict) -> str:
    """The company this person may enter. An unknown email opens registration."""
    existing = person_by_provider(provider, profile["subject"])
    if existing is not None:
        return existing["org_id"]
    email = profile.get("email") or ""
    if not email:
        raise ValueError("The provider did not share an email. Sign in with the company password.")
    company = find_tenant_by_login(email)
    if company is None:
        raise NeedsRegistration(
            registration_proof(provider, profile),
            email,
            profile.get("name") or "",
            provider_label(provider),
        )
    remember_person(company.org_id, email, profile.get("name") or "", provider, profile["subject"])
    return company.org_id


def sign_in_company(org_id: str) -> dict:
    version = advance_login_session(org_id)
    from core.tenant import get_tenant_config

    company = get_tenant_config(org_id)
    return {
        "token": issue_token(org_id, version),
        "org_id": org_id,
        "name": company.name or org_id,
    }
