#!/usr/bin/env python3
"""Blomp monthly keep-alive: real dashboard login, not just a ping.

Why this exists:
- Blomp free plan: Terms say a free account can be terminated if it
  hasn't accessed the service for 2 consecutive months.
- Blomp's own forum/support says free users must log in to
  https://dashboard.blomp.com monthly to stay active.
- Newer Blomp wording says paid plans need "No Yearly Logins Required",
  implying free still needs regular logins. Monthly satisfies all versions.

Login is email + password at https://dashboard.blomp.com/
(form POST to /authorize, fields email/password/login=login).
There is NO "Sign in with Google" button on that page - the account
email is Haikal's Gmail, the password is the separate Blomp password.
Never put a Google password here.

Credentials come only from environment variables (GitHub Secrets in CI):
  BLOMP_EMAIL, BLOMP_PASSWORD
Nothing secret is printed. Exit 0 = logged in and dashboard loaded.
Exit non-zero = login failed, so the GitHub run turns red.
"""
import os, re, sys, time
import requests

BASE = "https://dashboard.blomp.com"
LOGIN_URL = BASE + "/"
AUTH_URL = BASE + "/authorize"
DASH_URL = BASE + "/dashboard/index"

def fail(msg):
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)

def http(s, method, url, **kw):
    """One retry on transient network/proxy errors; clean failure, no traceback."""
    last = None
    for attempt in (1, 2):
        try:
            return s.request(method, url, timeout=30, **kw)
        except requests.RequestException as e:
            last = e
            print(f"network error on {method} {url} (attempt {attempt}/2): {type(e).__name__}")
            time.sleep(5)
    fail(f"network error reaching {url}: {type(last).__name__} - {last}")

def main():
    email = os.environ.get("BLOMP_EMAIL", "").strip()
    password = os.environ.get("BLOMP_PASSWORD", "")
    if not email or not password:
        fail("BLOMP_EMAIL / BLOMP_PASSWORD not set (set them as GitHub Secrets)")

    s = requests.Session()
    s.headers.update({"User-Agent": "blomp-keepalive/1.0 (monthly login; owner-operated)"})

    # 1. GET login page -> cookies + CSRF token
    r = http(s, "GET", LOGIN_URL)
    if r.status_code != 200:
        fail(f"GET login page returned HTTP {r.status_code}")
    m = re.search(r'name="csrf-token" content="([^"]+)"', r.text)
    csrf = m.group(1) if m else ""
    print(f"login page OK (HTTP 200, csrf={'yes' if csrf else 'no'}, cookies={len(s.cookies)})")
    if "Log in" not in r.text and "Let's get Blomp" not in r.text:
        fail("login page did not look like the Blomp login page")

    # 2. POST credentials to /authorize
    data = {"email": email, "password": password, "login": "login"}
    if csrf:
        data["_token"] = csrf
    headers = {}
    if csrf:
        headers["X-CSRF-TOKEN"] = csrf
        headers["X-XSRF-TOKEN"] = csrf
    r = http(s, "POST", AUTH_URL, data=data, headers=headers, allow_redirects=True)
    print(f"POST /authorize -> HTTP {r.status_code}, final URL {r.url}")

    # 3. Prove we are inside: dashboard must load and login form must be gone
    if r.status_code not in (200, 302):
        fail(f"login POST returned HTTP {r.status_code}")
    # If still on the login page, login failed (wrong password / deactivated / captcha)
    if r.url.rstrip("/") == LOGIN_URL.rstrip("/") and "Log in to your account" in r.text:
        fail("still on login page after POST - wrong credentials, deactivated account, or a captcha/bot check")
    if "Account deactivated" in r.text or "reactivate" in r.url.lower():
        fail("account shows as deactivated - use Reactivate on dashboard.blomp.com (may need $5 fee)")

    r2 = http(s, "GET", DASH_URL)
    print(f"GET dashboard -> HTTP {r2.status_code}, final URL {r2.url}")
    if r2.status_code != 200:
        fail(f"dashboard GET returned HTTP {r2.status_code}")
    if "Log in to your account" in r2.text:
        fail("dashboard redirected back to login - session did not stick")

    # Best-effort quota sniff (page wording may change; never fail on this alone)
    q = re.search(r"(\d+(?:\.\d+)?\s?(?:GB|MB|TB)[^<]{0,40})", r2.text)
    if q:
        print(f"dashboard content hint: {q.group(1).strip()[:80]}")
    print("OK: Blomp dashboard login succeeded - monthly activity recorded")
    return 0

if __name__ == "__main__":
    sys.exit(main())
