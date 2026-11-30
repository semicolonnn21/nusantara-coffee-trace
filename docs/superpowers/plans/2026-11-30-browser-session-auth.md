# Browser Session Auth Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Preserve an approved MetaMask login across Streamlit page navigation and same-tab reloads without storing a MetaMask signature or private key.

**Architecture:** After a successful login, the server creates a short-lived HMAC-signed session token containing only the normalized wallet and expiry. A Streamlit browser component stores the token in `sessionStorage`; each rerun sends it back through the component, where Python verifies the signature and reloads the user from the registry. Invalid, expired, revoked, or malformed tokens are rejected and removed.

**Tech Stack:** Python standard library `hmac`/`hashlib`, Streamlit components v2, browser `sessionStorage`, existing Supabase-backed `AuthRegistry`, unittest.

**Spec:** Approved design from the conversation on 2026-11-30.

## Global Constraints

- Never store MetaMask signatures or private keys.
- The token is scoped to the current browser tab via `sessionStorage`.
- Token verification is server-side and requires `AUTH_SESSION_SECRET`.
- Protected pages must still check current registry status and role.
- Existing local development fallback remains functional.

## Review Focus

- Missing or weak session secret must fail closed rather than use a hardcoded secret.
- Token tampering, expiry, malformed payloads, and wallet mismatch must be rejected.
- A revoked or deleted Supabase user must not remain authorized from an old token.
- Browser component reruns must not repeatedly overwrite or clear valid state.
- Login and logout behavior must remain compatible with Streamlit reruns.

### Task 1: Signed Session Token Service

**Files:**
- Create: `services/session_auth.py`
- Test: `tests/test_session_auth.py`
- Modify: `.env.example` and `README.md` for the required secret.

- [ ] Write failing tests for issue, verification, expiry, tampering, malformed tokens, and missing secret.
- [ ] Run the focused tests and confirm they fail because the service does not exist.
- [ ] Implement `issue_session_token(wallet, secret, ttl_seconds=...)`, `verify_session_token(token, secret)`, and a typed verification result using constant-time HMAC comparison.
- [ ] Run focused tests and the full Python suite.
- [ ] Commit the isolated token service.

### Task 2: Streamlit Browser Storage Integration

**Files:**
- Modify: `components/auth_wallet.py`
- Modify: `ui/auth.py`
- Modify: `utils/state.py`
- Modify: `services/authorization.py`
- Modify: `app.py`
- Modify: `tests/test_authorization.py` and auth-flow tests.

- [ ] Write failing tests for storing a token after login, restoring a valid token before navigation, and clearing invalid tokens.
- [ ] Run the focused tests and confirm the expected failures.
- [ ] Add a small browser component event for session-token read/write/clear using `sessionStorage` only.
- [ ] Issue the token after `AuthService.login`, restore it at app startup, and reload the user from the registry before navigation.
- [ ] Clear the token on explicit logout and on failed verification.
- [ ] Run the complete test suite, compile checks, and browser smoke verification.
- [ ] Commit the integration.

### Task 3: Deployment Verification

- [ ] Add `AUTH_SESSION_SECRET` to the deployment documentation and `.env.example` without including a real value.
- [ ] Run `git diff --check`, tests, compile checks, and inspect the staged diff for secrets.
- [ ] Push the verified commits to `origin/main` only after confirming the working tree still excludes the user-owned `deployment.json` change.
