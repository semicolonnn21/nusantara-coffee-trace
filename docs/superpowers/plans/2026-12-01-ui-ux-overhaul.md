# UI/UX Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the interface network-aware, consistentlyworded in Indonesian, and visually aligned with the approved A-dominant dashboard direction across all pages.

**Architecture:** Keep the Streamlit app structure and existing CSS tokens. Add one small `ui/network.py` helper for chain labels and offline hints, restyle shared `ui/components.py` helpers, update copy in pages/forms/wallet, and add a compact batch table to the dashboard. Verify each slice with focused tests and a real browser pass.

**Tech Stack:** Python 3.14, Streamlit 1.66/1.67, `ui/styles.css`, Streamlit v2 components, unittest.

**Spec:** `docs/superpowers/specs/2026-12-01-ui-ux-overhaul-design.md`

## Global Constraints

- No blockchain, auth, or data-model changes; no new dependencies.
- Keep coffee palette, dark sidebar, serif display font, dark-mode CSS, `:focus-visible`, reduced-motion, and `overflow-wrap: anywhere`.
- Network labels must be derived from chain ID: `11155111 → "Sepolia"`, `31337 → "Hardhat Local"`, otherwise `"Chain <id>"`.
- Production offline/network-unavailable copy must not mention Hardhat; local copy may.
- Buttons: Indonesian sentence-style; one primary action per view; no English labels.
- `deployment.json` is user-owned — never stage it.
- Full unittest suite and compile check must pass before each commit.

## Review Focus

- Unknown chain ID renders a sensible label rather than "Hardhat Local": pinned in Task 1 test.
- Production network failure shows no Hardhat instruction: pinned in Task 1 test.
- English button labels do not survive in admin/form/detail pages: pinned in Task 2 test.
- Dashboard table still renders when there are zero batches: pinned in Task 3 test.
- Narrow screens keep step labels and visible form field labels: pinned in Task 4 test.

---

### Task 1: Network-aware labels and production-aware hints

**Files:**
- Create: `ui/network.py`
- Modify: `ui/components.py`, `ui/feedback.py`, `services/blockchain.py`, `app_pages/dashboard.py`, `app_pages/detail_kopi.py`, `app_pages/transaksi.py`, `components/wallet.py`
- Test: `tests/test_ui_copy.py`, `tests/test_dashboard_ui.py`

**Interfaces:**
- Consumes: `services.blockchain.get_runtime_config()["production"]`, chain IDs from `get_network_info()`.
- Produces: `network_label(chain_id: int | None) -> str`, `offline_hint(production: bool) -> str` consumed by all UI callers.

- [ ] **Step 1: Write failing tests for network labels and hints**

In `tests/test_ui_copy.py`, assert `network_label(11155111) == "Sepolia"`, `network_label(31337) == "Hardhat Local"`, `network_label(8453) == "Chain 8453"`, `network_label(None) == "Jaringan tidak diketahui"`, `offline_hint(True)` contains "Sepolia" and not "Hardhat", `offline_hint(False)` contains "hardhat node".

- [ ] **Step 2: Run tests to verify they fail**

Run: `./blockchain/bin/python -m unittest tests.test_ui_copy -v`
Expected: FAIL on missing `ui.network`.

- [ ] **Step 3: Implement `ui/network.py`**

Define `network_label(chain_id)` and `offline_hint(production)` with the exact strings from Step 1; no other helpers.

- [ ] **Step 4: Replace hardcoded text in callers, including tests**

Use the helper in `network_card`, `network_unavailable`, `friendly_error`, `services/blockchain.py` connection errors, dashboard hero/chip/network panel, detail and transaction pages, and wallet footer/labels. Update `tests/test_dashboard_ui.py::test_hero_and_kpi_render_readable_content` to assert the new dynamic chip. In `components/wallet.py`, pass a `manual_chain_selection` flag derived from production config: in production show "Pilih network Sepolia di MetaMask" and do not include the RPC URL in component `data`; local Hardhat add-network behavior stays.

- [ ] **Step 5: Run focused and full tests**

Run: `./blockchain/bin/python -m unittest tests.test_ui_copy tests.test_dashboard_ui -v` then full `unittest discover -s tests`.
Expected: all PASS.

- [ ] **Step 6: Commit**

`git commit -m "fix: make network labels and offline hints chain-aware"`

---

### Task 2: Consistent Indonesian copy and button taxonomy

**Files:**
- Modify: `app.py`, `app_pages/admin_users.py`, `app_pages/tambah_batch.py`, `app_pages/detail_kopi.py`, `app_pages/shipping.py`, `app_pages/update_status.py`, `app_pages/landing.py`, `app_pages/login.py`, `app_pages/register.py`, `components/forms.py`, `components/batch_card.py`, `ui/feedback.py`
- Test: `tests/test_ui_copy.py`

**Interfaces:**
- Consumes: `network_label` from Task 1.
- Produces: no new Python API; copy strings only.

- [ ] **Step 1: Write failing copy tests**

In `tests/test_ui_copy.py`, assert that the sources of `admin_users.py`, `forms.py`, `detail_kopi.py`, and `batch_card.py` contain no `"Approve"`, `"Reject"`, `"Revoke"`, `"Mint Batch NFT"`, `"Transfer Custody"`, `"Lihat Detail"`, and that `forms.py` has no "demo lokal".

- [ ] **Step 2: Run tests to verify they fail**

Run: `./blockchain/bin/python -m unittest tests.test_ui_copy -v`
Expected: FAIL listing the old strings.

- [ ] **Step 3: Rewrite copy**

Apply the taxonomy in the spec across all those files, including sidebar navigation titles and landing/login/register copy: Setujui/Tolak/Cabut akses, Buat batch, Alihkan kepemilikan, Lihat detail, Tambah batch, Muat ulang. Remove "demo lokal"/simulasi text. Make `friendly_error` end with a next-step sentence and never include URLs. Rewrite empty states by role without linking to a nonexistent public list.

- [ ] **Step 4: Add action feedback**

Give `Muat ulang data` and admin actions a short flash naming the result; keep existing session flash helpers.

- [ ] **Step 5: Run full tests and compile**

Expected: all PASS.

- [ ] **Step 6: Commit**

`git commit -m "refactor: standardize Indonesian UI copy and action feedback"`

---

### Task 3: A-dominant dashboard with compact batch table

**Files:**
- Modify: `app_pages/dashboard.py`, `ui/components.py`, `ui/styles.css`
- Test: `tests/test_dashboard_ui.py`

**Interfaces:**
- Consumes: `BatchService.get_all_batches()`, `get_recent_activity()`, `get_stats()`; `network_label` from Task 1.
- Produces: `batch_table(rows)` in `ui/components.py` taking the existing batch row dicts.

- [ ] **Step 1: Write failing structural tests**

In `tests/test_dashboard_ui.py`, assert `batch_table` exists and that `dashboard.py` contains `"Lihat semua →"`, `"Batch terbaru"`, and `batch_table(`. Keep the existing structural assertions for `Ringkasan operasional`, `Akses cepat`, `render_wallet`, and empty state.

- [ ] **Step 2: Run tests to verify they fail**

Expected: FAIL on missing `batch_table` and strings.

- [ ] **Step 3: Implement `batch_table(rows)` and restructure dashboard**

Render a dark-header table with columns Batch/Status/Aksi, status badges, "Buka" row links, and a "Lihat semua →" header link. Keep the warm hero, 4 accent-bar KPI cards, one-line activity, and a single primary "+ Tambah batch" button. Move the existing Altair status chart and "Akses cepat" row below the table, keeping `st.altair_chart` and its test intact. Handle `rows == []` by rendering the existing empty state, not a broken table.

- [ ] **Step 4: Add CSS for the table, accent bars, and narrow-screen scrolling**

Extend `ui/styles.css` under the existing `coffee-*` naming; keep dark-mode variables and reduced-motion block intact.

- [ ] **Step 5: Run tests and compile; verify in browser at desktop and ~390px widths**

Expected: PASS; table readable, no horizontal page overflow.

- [ ] **Step 6: Commit**

`git commit -m "feat: add A-dominant dashboard with compact batch table"`

---

### Task 4: Detail, form, admin, and accessibility polish

**Files:**
- Modify: `app_pages/detail_kopi.py`, `components/forms.py`, `app_pages/admin_users.py`, `ui/styles.css`
- Test: `tests/test_dashboard_ui.py`

**Interfaces:**
- Consumes: `batch_table` styling tokens from Task 3.
- Produces: no new Python API.

- [ ] **Step 1: Write failing CSS/structure tests**

Assert `ui/styles.css` contains a `coffee-stepper`, `coffee-badge`, and `coffee-form-grid` rule plus a media query at `max-width: 640px`, and that step labels are not `display:none`.

- [ ] **Step 2: Run tests to verify they fail**

- [ ] **Step 3: Implement the styles and markup**

Apply the mockup layout: stepper with completed/current/upcoming states, status badges, roomier form grid, one primary action per page, admin action buttons with clear primary/secondary hierarchy. Keep visible field labels.

- [ ] **Step 4: Run full tests, compile, and browser pass at desktop and mobile widths**

- [ ] **Step 5: Commit**

`git commit -m "feat: polish detail, form, and admin layouts"`

---

### Task 5: Final verification and handoff

**Files:**
- Modify: none (verification only)

- [ ] **Step 1: Run full suite and compile**

Run: `./blockchain/bin/python -m unittest discover -s tests` and `./blockchain/bin/python -m compileall -q app.py app_pages components config services ui utils tests`
Expected: all PASS.

- [ ] **Step 2: Browser smoke test of all pages with a signed-in session**

Expected: no Hardhat wording in production, no English buttons, no console errors, readable at 390px.

- [ ] **Step 3: Report changes and ask before pushing**
