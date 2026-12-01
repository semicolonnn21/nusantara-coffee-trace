# UI/UX Overhaul Design — Nusantara Coffee Trace

> Status: written for approval. Approved direction from the 2026-12-01 brainstorming session: **A-dominant** (warm coffee premium base with a compact operational table), applied across the app.

## Intent and why

The app now runs against Sepolia, but its interface still speaks local Hardhat in labels, instructions, and error messages. Buttons mix English and Indonesian, primary actions are not visually distinguished, and errors expose raw RPC detail. The user asked for a full visual/UX overhaul, not a copy-only patch, and chose the A-dominant direction after seeing mockups of the dashboard, form, detail page, and admin page.

## Goals

- Every network label and instruction reflects the actual chain (Sepolia in production, Hardhat Local in local development).
- One clear primary action per view; secondary and tertiary actions are visibly subordinate.
- Consistent Indonesian UX writing for buttons, helpers, empty states, and errors.
- Errors tell the user what happened and what to do next, without RPC URLs or stack text.
- Responsive and accessible: readable on narrow screens, visible focus, adequate tap targets, reduced-motion support.
- Preserve all current behavior: auth flow, MetaMask transactions, blockchain reads, and routing.

## Non-goals

- No blockchain, auth, or data-model behavior changes (user-visible error strings may be reworded).
- No new dependencies or framework migration; remain a Streamlit app with `st.html`/CSS and v2 components.
- No change to how MetaMask transactions are built or signed.
- No new external design system or icon library.
- No new public batch-list page.

## Decisions settled after review

- Scope is every user-facing surface: all pages, the sidebar navigation titles in `app.py`, and landing/login/register copy — copy and labels only, no auth behavior change.
- The Altair "Distribusi status" chart and "Akses cepat" row stay on the dashboard, moved below the compact table. Existing chart/structural tests are kept.
- The green "Konfirmasi via MetaMask" wallet button remains primary because it is a deliberate transaction action; the dashboard's single operational primary is "+ Tambah batch".
- In production, the app never sends its RPC URL to the browser. On a chain mismatch it asks the user to select Sepolia manually in MetaMask. Local development may still offer adding Hardhat with the localhost URL.
- User-visible strings in `services/blockchain.py` that mention Hardhat may be reworded; this is copy, not behavior. Unmapped errors become a generic sentence plus a next step; mapped revert reasons stay readable.
- Empty state has no link to a nonexistent public list. Users who cannot create batches see "Belum ada batch yang bisa dilihat".

## Anti-goals

- Do not turn the dashboard into a dense ops console — the warm hero and larger KPI cards stay the focal point.
- Do not discard the coffee palette or serif display font.
- Do not hardcode "Sepolia" everywhere; local Hardhat must still render correctly when production secrets are absent.

## Constraints

- Python/Streamlit project; styles live in `ui/styles.css`, shared markup helpers in `ui/components.py`, feedback in `ui/feedback.py`, wallet UI in `components/wallet.py`.
- Existing CSS custom properties (`--color-*`, `--radius-*`, `--motion-*`) and dark-mode/media-query structure must remain valid.
- `tests/test_dashboard_ui.py` checks structural strings (e.g. `"Ringkasan operasional"`, `"Akses cepat"`, `:focus-visible`, `prefers-reduced-motion`) and currently asserts the old `"Hardhat Local"` hero chip; tests must be updated with the copy, not deleted.
- No new dependencies. Full test suite and compile check must pass after each slice.

## Approaches considered

1. **In-place CSS/token and copy refactor (chosen).** Restyle existing helpers, add a network-label helper, introduce a compact batch table, rewrite copy, update tests. Lowest risk; keeps Streamlit widgets and their behavior intact. Trades off some fidelity versus a custom component rewrite.
2. **Replace widgets with custom components v2.** Higher visual control, but large rewrite of forms/buttons with risk to auth, reruns, and tests. Rejected: the problems are hierarchy and copy, not widget capability.
3. **New page-template framework.** Centralized layouts, but a large refactor with little user-visible gain for this project size. Rejected as overkill.

## Decided design

### A-dominant visual language

- Keep dark coffee sidebar, warm cream surface, serif display headline, green primary action.
- Hero: compact band with headline "Setiap biji punya cerita." and subtitle "Ringkasan operasional · <network>".
- KPI: larger numbers, one accent bar per card (forest/gold/info), consistent `coffee-kpi` class.
- Batch overview: compact table under the KPI row — dark header row, status badges, row action "Buka"; header link "Lihat semua →" instead of a third big button.
- Activity: one line of recent event text beneath the table, not a second long list.
- Actions: primary "+ Tambah batch" (green), secondary "Lihat semua batch" (outline), tertiary text links for history/export.

### Network-aware labels

- Add one helper that maps chain ID to display name: `11155111 → "Sepolia"`, `31337 → "Hardhat Local"`, otherwise `"Chain <id>"`.
- `ui/components.py::network_card`, dashboard hero/chip/network panel, detail page, transaction page, and wallet panel all consume that helper instead of hardcoded text.
- Offline/unavailable hints depend on runtime config: production says "Periksa koneksi ke RPC Sepolia" (or the configured provider), development says "Jalankan hardhat node".
- Wallet chain-switch messaging: in production, show "Pilih network Sepolia di MetaMask" and never pass the RPC URL into browser code; in local development, adding Hardhat with `127.0.0.1:8545` remains allowed.
- Remove "demo lokal"/simulasi copy from form helper text and gas notes.

### Button and copy taxonomy

- Primary verbs: "Tambah batch", "Buat batch", "Ubah status", "Kirim batch", "Terima batch", "Setujui", "Muat ulang".
- Secondary: "Lihat semua batch", "Batal", "Ekspor CSV", "Tolak", "Lihat riwayat", "Cabut akses".
- No English UI labels ("Approve", "Reject", "Revoke", "Mint Batch NFT", "Transfer Custody", "Lihat Detail"). Sentence-style casing, not Title Case.
- Feedback after actions: short success/error flash that names the object and the next step; refresh button confirms with a flash instead of silently rerunning.

### Errors and empty states

- `ui/feedback.py` keeps technical mappings but produces short human sentences plus a next step; never returns URLs or raw HTTP/RPC text.
- Empty batch state: if the user can create batches, "Belum ada batch — mulai dengan menambah batch pertama"; otherwise "Belum ada batch yang bisa dilihat" with a link to the public batch list.
- Network-unavailable message is production-aware; no instruction to start Hardhat when running on Sepolia.

### Responsive and accessibility

- Preserve `:focus-visible`, reduced-motion support, `overflow-wrap: anywhere`, and visible step labels on mobile.
- Ensure tap targets and table scrolling work on narrow screens; no information hidden behind `label_visibility="collapsed"`.

## What is left to the builder

- Exact allocation of helpers between `config/constants.py`, `ui/components.py`, and `ui/helpers.py` (or a new small module).
- Which existing CSS classes are reused versus renamed; keep `coffee-*` naming consistent.
- Decomposition into verifiable slices and the corresponding test updates in `tests/test_dashboard_ui.py` and any new UI copy tests.
- Visual verification in a real browser after each slice, plus the full test suite and compile check.
