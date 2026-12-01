# Publicnode Primary Configuration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Document the Secrets values that make publicnode the primary Sepolia RPC so the app stops exhausting the Alchemy free-tier quota.

**Architecture:** No application logic changes. The existing runtime config already reads `SEPOLIA_RPC_URL`, `ETH_GETLOGS_CHUNK_SIZE`, and `DEPLOY_BLOCK` from Streamlit Secrets. The change is documentation only, plus deployment configuration performed by the user in Streamlit Cloud.

**Tech Stack:** Streamlit Secrets, Streamlit Community Cloud, publicnode Sepolia RPC.

**Spec:** Approved design in the 2026-12-01 conversation — publicnode as primary without automatic failover; `DEPLOY_BLOCK` set to the verified deploy block; public endpoint reliability risk accepted.

## Global Constraints

- Do not commit real credentials, API keys, or private keys.
- Do not change application behavior; documentation and deployment configuration only.
- Keep `deployment.json` untouched — it is user-owned work.
- Verified values from live RPC: chain ID `11155111`, deploy block `12243616`, contract `0x6f8fcDd390A8c3ba4CE7d5Bc49d7048e51286B73`.

## Review Focus

- A reader might set `ETH_GETLOGS_CHUNK_SIZE` above 10 while still using Alchemy — document that the value depends on the provider.
- A reader might expect automatic failover — state explicitly that there is none.
- A reader might expect MetaMask transactions to use the app RPC — state that it is read-only.

---

### Task 1: Document recommended production RPC configuration

**Files:**
- Modify: `README.md` (section "Konfigurasi Blockchain Community Cloud", after the event-log paragraph)

**Interfaces:**
- Consumes: existing Secrets keys `SEPOLIA_RPC_URL`, `ETH_GETLOGS_CHUNK_SIZE`, `DEPLOY_BLOCK`.
- Produces: documentation of the recommended values; no new code interface.

- [ ] **Step 1: Add the recommended Secrets block to README.md**

Add a short paragraph and TOML snippet with `SEPOLIA_RPC_URL = "https://ethereum-sepolia-rpc.publicnode.com"`, `ETH_GETLOGS_CHUNK_SIZE = "1000"`, and `DEPLOY_BLOCK = "12243616"`. State that publicnode is read-only for the app, that there is no automatic failover, and that the chunk size must stay at 10 if Alchemy free tier is used.

- [ ] **Step 2: Verify the documentation matches the code**

Run: `grep -n "ETH_GETLOGS_CHUNK_SIZE\|DEPLOY_BLOCK\|SEPOLIA_RPC_URL" services/blockchain.py README.md`
Expected: every documented key appears in `services/blockchain.py`.

- [ ] **Step 3: Run the test suite and compile check**

Run: `./blockchain/bin/python -m unittest discover -s tests` and `./blockchain/bin/python -m compileall -q app.py app_pages components config services ui utils tests`
Expected: all tests OK, compile succeeds.

- [ ] **Step 4: Commit and push**

```bash
git add README.md
git commit -m "docs: recommend publicnode as primary Sepolia RPC"
git push origin main
```
