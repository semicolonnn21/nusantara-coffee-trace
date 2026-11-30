# Streamlit Sepolia Configuration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the Streamlit application use Sepolia RPC and contract address from Streamlit Secrets while loading the committed ABI from `contracts/CoffeeTraceability.json`.

**Architecture:** Production configuration is read from `st.secrets` when available; local development keeps the existing `.env` and `deployment.json` fallback. Contract loading validates chain ID `11155111`, checksum-validates the configured address, and constructs the Web3 contract from the committed ABI.

**Tech Stack:** Python, Streamlit, Web3.py, unittest.

**Spec:** `docs/superpowers/specs/2026-11-30-auth-landing-design.md`

## Global Constraints

- Streamlit Community Cloud is the production target.
- Do not commit RPC credentials, private keys, or Supabase secrets.
- User transactions continue to be submitted through MetaMask.
- Sepolia chain ID is `11155111`.
- The production ABI source is `contracts/CoffeeTraceability.json`.

## Review Focus

- Missing Streamlit secrets must produce a useful configuration error or use the documented local fallback.
- An RPC connected to the wrong chain must fail closed before contract reads.
- An invalid or missing contract address must fail before creating the contract object.
- The committed ABI must be usable without Hardhat `artifacts/` output.
- Local Hardhat development must continue to work with `.env` and `deployment.json`.

---

### Task 1: Add configuration and contract-loading tests

**Files:**
- Modify: `tests/test_blockchain.py` or create it if absent

**Interfaces:**
- Test `get_web3()` with mocked Streamlit secrets and a mocked Web3 provider.
- Test production configuration, wrong chain ID, missing address, and committed ABI loading.

- [ ] Add tests that pin chain ID `11155111`, `CONTRACT_ADDRESS`, and ABI loading from `contracts/CoffeeTraceability.json`.
- [ ] Run the focused tests and confirm the new behavior fails before implementation.

### Task 2: Implement Streamlit Secrets Sepolia configuration

**Files:**
- Modify: `services/blockchain.py`
- Modify: `config/constants.py` if needed for the committed ABI path

**Interfaces:**
- Preserve `get_web3(rpc_url: str | None = None) -> Web3`.
- Preserve `load_contract(w3: Web3) -> tuple[Contract, str]`.
- Add production configuration helpers only if needed; keep names descriptive and testable.

- [ ] Read `SEPOLIA_RPC_URL` and `CONTRACT_ADDRESS` from `st.secrets` when configured.
- [ ] Load ABI from `contracts/CoffeeTraceability.json` for production, with local artifact fallback only for local development.
- [ ] Validate `w3.eth.chain_id == 11155111` for production configuration.
- [ ] Keep local `.env`/`deployment.json` behavior available when production secrets are absent.
- [ ] Run focused tests and confirm they pass.

### Task 3: Update documentation and verify integration

**Files:**
- Modify: `README.md`
- Modify: `.gitignore` only if required to keep the committed ABI tracked

- [ ] Document the exact Streamlit Secrets:
  `SEPOLIA_RPC_URL`, `CONTRACT_ADDRESS`, `SUPABASE_URL`, `SUPABASE_KEY`, and `INITIAL_ADMIN_WALLET`.
- [ ] Document that the ABI is read from `contracts/CoffeeTraceability.json` and that `PRIVATE_KEY` is not needed by Streamlit.
- [ ] Run Python compile checks.
- [ ] Run the full Python unittest suite.
- [ ] Run `npx hardhat clean && npx hardhat compile`.
- [ ] Confirm no secrets or private keys are tracked by Git.
