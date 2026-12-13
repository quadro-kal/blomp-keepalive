# blomp-keepalive

Monthly GitHub Action that logs in to Blomp (blomp.com, free cloud
storage, 40 GB free) so the free account does not go inactive.

## Why

- Blomp Terms: a free account can be terminated if it hasn't accessed
  the service for **2 consecutive months**.
- Blomp forum/support: free users must log in to
  `https://dashboard.blomp.com` **monthly** to stay active.
- Current pricing says paid plans need "No Yearly Logins Required" —
  free still needs regular logins. Monthly satisfies every version.

## How it logs in

Real dashboard login, not a ping: `GET dashboard.blomp.com/` for the
CSRF token + cookies, then `POST /authorize` with email + password,
then `GET /dashboard/index` to prove the session stuck. Exit non-zero
on failure, so a failed run turns red on GitHub.

Blomp's login page is **email + password only** — there is no
"Sign in with Google" button. The email is the Gmail the Blomp
account was registered with; the password is the separate Blomp
password, **not** the Google password.

## Setup by forking (for friends who got a Blomp invite)

1. Fork this repo to your own GitHub account.
2. In your fork: Settings → Secrets and variables → Actions →
   New repository secret:
   - `BLOMP_EMAIL` — the email of your Blomp account
   - `BLOMP_PASSWORD` — your Blomp password (not your Google password)
3. **Enable the workflow in your fork.** GitHub disables scheduled
   workflows in forks of public repositories by default, so forking
   alone does not start the monthly login. Open the Actions tab in
   your fork, select "Blomp monthly keep-alive", and click
   "Enable workflow" (GitHub may first ask you to enable Actions).
4. Test it once: Actions → "Blomp monthly keep-alive" → Run workflow.
   Green means the Blomp login worked. After that it runs on the 1st
   and 15th of each month, 03:00 UTC (10:00 WIB), and a failed run
   opens an alert issue in your fork.
5. Keep an eye on it every couple of months: in a public repository,
   GitHub automatically disables scheduled workflows after 60 days
   with no repository activity. If that happens, open Actions and
   click "Enable workflow" again, then run it manually once so that
   month's Blomp login is not missed.

## Setup (owner does this once, in the repo on GitHub)

1. Create this repo on GitHub, push these files.
2. Repo → Settings → Secrets and variables → Actions → New repository secret:
   - `BLOMP_EMAIL` — the email of the Blomp account
   - `BLOMP_PASSWORD` — the Blomp password (not the Google password)
3. Actions → "Blomp monthly keep-alive" → Run workflow, to test it
   immediately. Then it runs automatically on the 1st of each month,
   03:00 UTC (10:00 WIB), with a backup run on the 15th at the same
   time in case GitHub's scheduler misses the 1st (it did on
   2026-12-01). A failed run opens an alert issue in this repo.

If a run fails with "still on login page", the Blomp password is wrong,
the account is deactivated (use Reactivate on dashboard.blomp.com —
Blomp charges a $5 reactivation fee), or Blomp added a captcha/bot
check that automation cannot pass — then log in manually that month.
