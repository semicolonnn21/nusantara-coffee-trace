# Landing Page and MetaMask Authentication Design

## Intent

Add a public landing page and wallet-based authentication flow to Nusantara Coffee Trace. Users identify themselves with a MetaMask wallet signature, request a role, and only receive operational access after administrator approval. The first deployment target is Streamlit Community Cloud, so authentication is scoped to one Streamlit browser session.

## Goals

- Make the product introduction publicly accessible at `/`.
- Support login and registration with MetaMask `signMessage`, without passwords.
- Store a user profile keyed by normalized wallet address.
- Support `Farmer`, `Processor`, `Warehouse`, `Retailer`, and `Admin` roles.
- Keep new registrations in `Pending` status until an approved admin acts.
- Restrict the existing application area to authenticated, approved users.
- Provide an admin user-management page for approve/reject actions.
- Preserve the existing Hardhat and Streamlit architecture.
- Run without a separate FastAPI or Flask authentication service.

## Non-goals

- No password, email, social login, or custodial wallet support.
- No on-chain role registry in this iteration.
- No replacement of the existing transaction authorization flow.
- No production-grade multi-admin governance in this iteration.

## Security and constraints

- A wallet address is not authenticated until MetaMask signs a challenge generated for the current Streamlit session.
- Challenges are single-use, short-lived, bound to the wallet and intended action, and must not be accepted from arbitrary client-provided text.
- The application must verify the signature in the Streamlit execution context before creating a session or registration request.
- Wallet addresses are normalized before lookup and storage.
- The first admin comes from a trusted configuration value, not from a self-selected registration role.
- Approval status and role are application data; smart-contract ownership rules remain authoritative for blockchain transactions.
- A user with a pending or rejected account cannot access operational pages.
- Authentication is intentionally limited to one Streamlit browser session. Refreshes, reconnects, and other tabs require a new signature.

## User flows

### Public

`/` shows the brand, traceability value, visible product capabilities, and actions to log in or register. It does not require a wallet connection.

### Register

The user connects MetaMask, requests a challenge, signs it, supplies a display name, and chooses one non-admin role. The registry creates or updates a `Pending` request. The UI clearly shows that access begins only after approval.

### Login

The user connects MetaMask, signs a fresh challenge, and is looked up by wallet. Approved users enter the dashboard. Pending users see their approval state. Rejected or unknown wallets are directed to registration.

### Admin

An approved admin sees `/admin/users`, including wallet, display name, requested role, status, and timestamps. Admins can approve or reject pending registrations and revoke an existing account. The first configured admin cannot be removed through the normal UI.

## Data model

The registry is an application store compatible with Streamlit Community Cloud. Its persistence must survive app restarts; the builder will use the least invasive supported external store for deployment and isolate it behind a registry service. It contains:

- `wallet_address` (primary key, lowercase checksum-independent form)
- `display_name`
- `role`
- `status` (`pending`, `approved`, `rejected`, `revoked`)
- `created_at`, `updated_at`, `approved_at`
- `approved_by`

The implementation should isolate storage behind a registry service so a database or on-chain registry can replace it later without changing pages or authentication UI.

## Page structure

```text
/                 Public landing page
/login            MetaMask challenge/sign-in
/register         MetaMask challenge + profile and role request
/dashboard        Existing protected application entry point
/admin/users      Admin approval and account management
```

The existing operational pages remain available through the existing Streamlit navigation only after the protection check passes. Role checks are applied to actions as well as navigation visibility.

## Approaches considered

1. Admin-only allowlist: strongest manual control, but poor onboarding and more operational work.
2. Self-register with admin approval: selected because it keeps onboarding simple while preventing unverified role claims; it fits the current Streamlit application without requiring a contract migration.
3. On-chain role registry: strongest cross-application auditability, but adds contract changes, deployment coordination, and a larger initial surface than this iteration needs.

## Builder decisions

- Use the existing Streamlit multipage navigation and custom components rather than introducing a separate frontend framework.
- Use `st.session_state` for the current authenticated browser session; do not promise cross-tab or refresh persistence in this iteration.
- Use a local registry adapter for the first implementation, with a clearly replaceable service boundary.
- Treat `Admin` as an invitation/configuration-only role; the public registration form cannot request it.
- Use role-based access as an application guard while retaining MetaMask ownership checks for blockchain operations.
- Keep the landing page visual language consistent with the existing coffee brand assets and design system.

## Open implementation details

The builder will choose the least invasive persistent store supported by Streamlit Community Cloud, add focused tests for challenge verification, registry transitions, and access guards, then verify the Streamlit pages and existing test suite.
