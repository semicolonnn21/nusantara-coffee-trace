# Landing Page and MetaMask Authentication Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a public landing page, MetaMask sign-message login/register flow, approved role registry, protected Streamlit navigation, and admin approval page while remaining deployable on Streamlit Community Cloud.

**Architecture:** Keep Streamlit as the only application runtime. A session-scoped auth service creates and verifies one-time challenges through the existing MetaMask custom component, stores the authenticated user in `st.session_state`, and delegates persistent account data to a replaceable registry adapter. The existing blockchain transaction flow remains authoritative for ownership and transaction signing; application role checks control page and action access.

**Tech Stack:** Python, Streamlit multipage navigation, existing custom Streamlit components, Web3.py/Ethereum signature recovery, JSON-compatible external registry adapter, pytest.

**Spec:** `docs/superpowers/specs/2026-11-30-auth-landing-design.md`

## Global Constraints

- Deployment target is Streamlit Community Cloud; do not add a separate FastAPI or Flask service.
- Authentication is intentionally limited to one Streamlit browser session; refreshes, reconnects, and other tabs require a new signature.
- A wallet address is authenticated only after a one-time, short-lived challenge is signed and verified.
- `Admin` is configuration/invitation-only and cannot be requested from public registration.
- Pending, rejected, or revoked accounts cannot access operational pages.
- The registry must survive app restarts and remain behind a replaceable service boundary.
- Existing Hardhat/Sepolia transaction authorization remains unchanged.

## Review Focus

- Signature from the wrong wallet: reject it and do not create an authenticated session. Test in the authentication service task.
- Expired or replayed challenge: reject it and consume challenges exactly once. Test in the authentication service task.
- Malformed or missing admin configuration: fail closed with a clear configuration error. Test in the registry task.
- Duplicate registration and status transitions: preserve one wallet record and enforce allowed transitions. Test in the registry task.
- Unapproved user opening a protected page directly: show the auth gate and do not render operational actions. Test in the guard/navigation task.

---

### Task 1: Persistent User Registry Contract

**Files:**
- Create: `services/auth_registry.py`
- Create: `tests/test_auth_registry.py`
- Modify: `config/settings.py` for the configured initial admin value, using an environment variable with validation
- Modify: `.env.example` if the project has one; otherwise document the required variable in `README.md`

**Interfaces:**
- Produces `UserRole`, `UserStatus`, `UserRecord`, `AuthRegistry.list_users()`, `AuthRegistry.get_user(wallet_address)`, `AuthRegistry.submit_registration(wallet_address, display_name, role)`, `AuthRegistry.approve(wallet_address, admin_wallet)`, `AuthRegistry.reject(wallet_address, admin_wallet)`, `AuthRegistry.revoke(wallet_address, admin_wallet)`, and `AuthRegistry.is_admin(wallet_address)`.
- Wallet keys are normalized lowercase strings; public methods validate role, status, display-name length, and wallet format at the boundary.

- [ ] **Step 1: Write failing tests** for initial-admin bootstrap, duplicate registration, forbidden public Admin role, approve/reject/revoke transitions, and malformed configuration.
- [ ] **Step 2: Run `pytest tests/test_auth_registry.py -v` and confirm the new interfaces fail.**
- [ ] **Step 3: Implement the registry adapter** with persistent storage selected for Community Cloud configuration, keeping storage operations behind the service contract and using atomic updates where supported.
- [ ] **Step 4: Run the focused registry tests and confirm all pass.**
- [ ] **Step 5: Add configuration documentation** for the initial admin wallet and registry backend required by deployment.

### Task 2: Session-Scoped Challenge and Signature Authentication

**Files:**
- Create: `services/auth_service.py`
- Create: `tests/test_auth_service.py`
- Modify: `utils/state.py` to add auth session and pending challenge fields
- Modify: `components/wallet.py` or add a focused auth component module for connect/sign-message events

**Interfaces:**
- Produces `AuthService.create_challenge(wallet_address, purpose)`, `AuthService.verify_challenge(wallet_address, signature, purpose)`, `AuthService.login(wallet_address, signature)`, and `AuthService.register(wallet_address, signature, display_name, role)`.
- Challenge verification recovers the signer from the exact message, checks wallet binding, purpose, expiry, and single-use state, then returns the approved `UserRecord` or a typed auth error.

- [ ] **Step 1: Write failing tests** for valid signatures, wrong signer, expired challenge, replay, unsupported purpose, pending login, approved login, and unknown wallet login.
- [ ] **Step 2: Run `pytest tests/test_auth_service.py -v` and confirm failure.**
- [ ] **Step 3: Implement challenge generation and Ethereum signature recovery** using a vetted existing Web3.py/eth-account dependency already compatible with `requirements.txt`; do not accept arbitrary client-provided challenge text.
- [ ] **Step 4: Implement session writes and logout** through `SessionState`, with no cross-tab or refresh persistence claim.
- [ ] **Step 5: Run focused auth tests and confirm pass.**

### Task 3: Public Landing, Login, and Register Pages

**Files:**
- Create: `app_pages/landing.py`
- Create: `app_pages/login.py`
- Create: `app_pages/register.py`
- Modify: `app.py` to expose public pages and route unauthenticated users safely
- Modify: `ui/styles.css` and/or `ui/components.py` for reusable landing/auth presentation
- Create or modify focused UI tests under `tests/`

**Interfaces:**
- Pages consume the `AuthService` contract from Task 2 and render only user-facing state; they do not perform signature recovery or mutate registry storage directly.

- [ ] **Step 1: Write failing tests** for public landing access, login success/pending/unknown states, register role options excluding Admin, and invalid form input.
- [ ] **Step 2: Run the focused page tests and confirm failure.**
- [ ] **Step 3: Implement the landing page** using existing brand assets and design tokens, with clear Login and Register actions.
- [ ] **Step 4: Implement login/register UI** around the existing wallet component protocol and session-scoped challenge flow.
- [ ] **Step 5: Run focused page tests and compile checks.**

### Task 4: Protected Navigation and Role-Based Action Guards

**Files:**
- Create: `services/authorization.py`
- Create: `tests/test_authorization.py`
- Modify: `app.py` navigation construction and protected-page entry guard
- Modify: relevant `app_pages/*.py` action entry points to apply role checks
- Modify: `ui/components.py` or `ui/page_utils.py` for auth status and logout controls

**Interfaces:**
- Produces `require_authenticated_user()`, `require_approved_user()`, `require_role(*roles)`, and `can_perform(action, user)`.
- Conservative role matrix for this iteration: all approved roles may view traceability/read-only pages; Farmer may create batches and update farmer-owned progress; Processor may update processing progress; Warehouse may receive and manage warehouse custody; Retailer may manage retail/sold progress; Admin may manage users and view the application but is not granted implicit custody actions.

- [ ] **Step 1: Write failing authorization tests** for anonymous, pending, rejected, revoked, approved, and role-specific users.
- [ ] **Step 2: Run `pytest tests/test_authorization.py -v` and confirm failure.**
- [ ] **Step 3: Implement reusable guards** and apply them before protected page content or mutation controls render.
- [ ] **Step 4: Update navigation** so public pages remain available while protected pages redirect/show the login gate.
- [ ] **Step 5: Run focused authorization tests and the existing dashboard UI tests.**

### Task 5: Admin User Approval Page

**Files:**
- Create: `app_pages/admin_users.py`
- Create: `tests/test_admin_users.py`
- Modify: `app.py` to expose the admin page only to approved admins

**Interfaces:**
- Page consumes `AuthRegistry.list_users()`, `approve()`, `reject()`, and `revoke()` and applies `require_role("Admin")` before rendering mutations.

- [ ] **Step 1: Write failing tests** for admin-only access, pending approval, rejection, revocation, and protection of the configured initial admin.
- [ ] **Step 2: Run the focused admin tests and confirm failure.**
- [ ] **Step 3: Implement the admin table and explicit action controls** with confirmation for destructive/revocation actions and clear status feedback.
- [ ] **Step 4: Run focused admin tests and confirm pass.**

### Task 6: Community Cloud and Sepolia Verification

**Files:**
- Modify: `README.md` with Community Cloud secrets, initial admin, registry backend, MetaMask Sepolia network, and limitations
- Modify: `config/settings.py` and `services/blockchain.py` only where Sepolia configuration is currently missing
- Create/modify: `tests/test_config.py` if configuration behavior is not covered

- [ ] **Step 1: Run `python -m compileall app.py app_pages components config services ui utils`.**
- [ ] **Step 2: Run `pytest -q`.**
- [ ] **Step 3: Run the native dependency checks available for the project and inspect failures without weakening tests or adding suppressions.**
- [ ] **Step 4: Start Streamlit locally and verify landing, login/register states, protected navigation, and admin access with a configured test wallet.**
- [ ] **Step 5: Document that Streamlit Community Cloud session auth is single-session and that refresh/new tabs require MetaMask signing again.**

## Execution Notes

- Do not commit secrets, private keys, or live RPC credentials.
- Do not claim cross-tab or refresh persistence in UI copy or documentation.
- Keep existing MetaMask transaction confirmation behavior intact.
- If the chosen persistent registry requires a new dependency or external service, stop and surface that deployment prerequisite before implementation.
