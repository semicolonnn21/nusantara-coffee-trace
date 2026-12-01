import streamlit as st

from config.constants import GAS_LIMIT
from services.blockchain import get_runtime_config
from ui.network import network_label
from utils.state import SessionState

_WALLET_HTML = """
<div class="wallet-shell">
  <div class="wallet-top">
    <div class="wallet-identity">
      <span class="wallet-dot" id="wallet-dot"></span>
      <div>
        <strong id="wallet-state">Memeriksa wallet…</strong>
        <span id="wallet-network">Jaringan belum diketahui</span>
      </div>
    </div>
    <button id="wallet-connect" class="wallet-button wallet-button-ghost" type="button">Hubungkan</button>
  </div>

  <div id="wallet-account-row" class="wallet-account-row" hidden>
    <span class="wallet-label">Akun aktif</span>
    <code id="wallet-address">-</code>
    <button id="wallet-copy" class="wallet-copy" type="button">Salin</button>
  </div>

  <div id="wallet-tx-section" class="wallet-tx-section" hidden>
    <div class="wallet-tx-meta">
      <span class="wallet-label" id="wallet-expected-label">Pihak yang berhak</span>
      <code id="wallet-expected-value">-</code>
    </div>
    <button id="wallet-send" class="wallet-button wallet-button-primary" type="button">Konfirmasi via MetaMask</button>
  </div>

  <div id="wallet-message" class="wallet-message" role="status"></div>
  <div class="wallet-foot" id="wallet-foot">MetaMask mengonfirmasi setiap transaksi</div>
</div>
"""

_WALLET_CSS = """
:host {
  color: var(--color-text-primary, #2B1D16);
  font-family: var(--font-primary, sans-serif);
}
.wallet-shell {
  background: var(--color-white, #FFFEFA);
  border: 1px solid var(--color-sand, #E8DDCC);
  border-radius: var(--radius-md, 8px);
  padding: 1rem 1.05rem;
  box-shadow: 0 1px 0 rgba(0, 0, 0, 0.03);
}
.wallet-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
.wallet-identity {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
}
.wallet-identity strong {
  display: block;
  font-size: 0.92rem;
  line-height: 1.3;
}
.wallet-identity span:not(.wallet-dot) {
  display: block;
  color: var(--color-text-primary);
  opacity: 0.68;
  font-size: 0.78rem;
  margin-top: 0.12rem;
}
.wallet-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--color-text-secondary, #8B8178);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-text-secondary, #8B8178) 14%, transparent);
  flex: 0 0 auto;
}
.wallet-dot.is-online {
  background: var(--color-forest, #315C43);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-forest, #315C43) 16%, transparent);
}
.wallet-dot.is-warning {
  background: var(--color-warning, #C58B36);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-warning, #C58B36) 16%, transparent);
}
.wallet-dot.is-error {
  background: var(--color-danger, #B94B43);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--color-danger, #B94B43) 16%, transparent);
}
.wallet-button {
  border: 1px solid transparent;
  border-radius: calc(var(--radius-md) * 0.75);
  padding: 0.48rem 0.8rem;
  font: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 120ms ease, border-color 120ms ease, opacity 120ms ease;
  white-space: nowrap;
}
.wallet-button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}
.wallet-button-ghost {
  background: transparent;
  color: var(--color-text-primary, #2B1D16);
  border-color: var(--color-sand, #E8DDCC);
}
.wallet-button-ghost:hover:not(:disabled) {
  border-color: var(--color-forest, #315C43);
}
.wallet-button-primary {
  width: 100%;
  background: var(--color-forest, #315C43);
  color: var(--color-white, #FFFEFA);
  padding: 0.62rem 0.9rem;
}
.wallet-button-primary:hover:not(:disabled) {
  filter: brightness(1.06);
}
.wallet-account-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
  margin-top: 0.85rem;
  padding-top: 0.8rem;
  border-top: 1px solid var(--color-sand);
}
.wallet-label {
  color: var(--color-text-primary);
  opacity: 0.66;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  font-weight: 600;
}
.wallet-account-row code,
.wallet-tx-meta code {
  font-family: var(--font-code, monospace);
  font-size: 0.76rem;
  color: var(--color-text-primary, #2B1D16);
  background: color-mix(in srgb, var(--color-cream, #F7F3EA) 55%, transparent);
  border-radius: 6px;
  padding: 0.18rem 0.4rem;
}
.wallet-copy {
  border: 0;
  background: transparent;
  color: var(--color-forest, #315C43);
  font: inherit;
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
  padding: 0.15rem 0.25rem;
}
.wallet-tx-section {
  margin-top: 0.85rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--color-sand);
}
.wallet-tx-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  flex-wrap: wrap;
  margin-bottom: 0.65rem;
}
.wallet-message {
  min-height: 1.1rem;
  margin-top: 0.6rem;
  font-size: 0.78rem;
  line-height: 1.45;
  opacity: 0.8;
  overflow-wrap: anywhere;
}
.wallet-message.is-error {
  color: var(--color-danger, #B94B43);
  opacity: 1;
}
.wallet-message.is-success {
  color: var(--color-forest, #32805A);
  opacity: 1;
}
.wallet-foot {
  margin-top: 0.55rem;
  color: var(--color-text-primary, #2B1D16);
  opacity: 0.48;
  font-size: 0.7rem;
}
@media (max-width: 520px) {
  .wallet-top {
    align-items: flex-start;
  }
  .wallet-button-ghost {
    margin-left: 1.6rem;
  }
}
"""

_WALLET_JS = r"""
export default function (component) {
  const { data, parentElement, setStateValue, setTriggerValue } = component

  const stateText = parentElement.querySelector("#wallet-state")
  const networkText = parentElement.querySelector("#wallet-network")
  const dot = parentElement.querySelector("#wallet-dot")
  const connectButton = parentElement.querySelector("#wallet-connect")
  const accountRow = parentElement.querySelector("#wallet-account-row")
  const addressText = parentElement.querySelector("#wallet-address")
  const copyButton = parentElement.querySelector("#wallet-copy")
  const txSection = parentElement.querySelector("#wallet-tx-section")
  const expectedLabel = parentElement.querySelector("#wallet-expected-label")
  const expectedValue = parentElement.querySelector("#wallet-expected-value")
  const sendButton = parentElement.querySelector("#wallet-send")
  const message = parentElement.querySelector("#wallet-message")

  if (!stateText || !connectButton || !sendButton) return

  const expectedChain = String(data?.chain_id_hex || "").toLowerCase()
  const expectedAccount = String(data?.expected_account || "").toLowerCase()
  const actionLabel = data?.action_label || "Konfirmasi via MetaMask"
  const chainLabel = data?.chain_label || "Jaringan blockchain"
  const manualChain = Boolean(data?.manual_chain_selection)
  const foot = parentElement.querySelector("#wallet-foot")
  if (foot) foot.textContent = `${chainLabel} · MetaMask mengonfirmasi setiap transaksi`

  let currentAccount = ""
  let currentChain = ""

  const shorten = (value, head = 6, tail = 4) =>
    value ? `${value.slice(0, head)}…${value.slice(-tail)}` : "-"

  function setMessage(text, kind = "") {
    message.textContent = text || ""
    message.className = "wallet-message" + (kind ? ` is-${kind}` : "")
  }

  function setDot(kind) {
    dot.className = "wallet-dot" + (kind ? ` is-${kind}` : "")
  }

  function hasProvider() {
    return typeof window.ethereum !== "undefined" && window.ethereum !== null
  }

  function updateButtons() {
    const connected = Boolean(currentAccount)
    const correctChain = !expectedChain || currentChain.toLowerCase() === expectedChain
    const correctAccount = !expectedAccount || currentAccount.toLowerCase() === expectedAccount
    const hasTx = Boolean(data?.tx_data)

    accountRow.hidden = !connected
    addressText.textContent = connected ? currentAccount : "-"
    connectButton.textContent = connected ? "Ganti Akun" : "Hubungkan"
    txSection.hidden = !hasTx

    if (hasTx) {
      expectedLabel.textContent = data?.expected_label || "Pihak yang berhak"
      expectedValue.textContent = data?.expected_account
        ? shorten(data.expected_account)
        : "Akun terhubung"
      sendButton.textContent = actionLabel
      sendButton.disabled = !connected || !correctChain || !correctAccount
    }
  }

  async function ensureHardhatNetwork() {
    if (!expectedChain) return true
    if (currentChain.toLowerCase() === expectedChain) return true

    if (manualChain) {
      setMessage(`Pilih network ${chainLabel} di MetaMask.`, "error")
      return false
    }

    try {
      await window.ethereum.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: expectedChain }],
      })
    } catch (error) {
      if (error && (error.code === 4902 || error.code === -32603)) {
        await window.ethereum.request({
          method: "wallet_addEthereumChain",
          params: [{
            chainId: expectedChain,
            chainName: data?.chain_name || "Hardhat Local",
            nativeCurrency: { name: "Ether", symbol: "ETH", decimals: 18 },
            rpcUrls: [data?.rpc_url || "http://127.0.0.1:8545"],
            blockExplorerUrls: [],
          }],
        })
      } else {
        throw error
      }
    }

    currentChain = await window.ethereum.request({ method: "eth_chainId" })
    setStateValue("chain_id", currentChain)
    return currentChain.toLowerCase() === expectedChain
  }

  async function refreshWallet(showMessage = false) {
    if (!hasProvider()) {
      setDot("error")
      stateText.textContent = "MetaMask tidak terdeteksi"
      networkText.textContent = "Pasang ekstensi MetaMask untuk melanjutkan"
      connectButton.disabled = true
      updateButtons()
      if (showMessage) {
        setMessage("MetaMask belum terpasang di browser ini.", "error")
      }
      return
    }

    try {
      const accounts = await window.ethereum.request({ method: "eth_accounts" })
      currentChain = await window.ethereum.request({ method: "eth_chainId" })
      currentAccount = accounts && accounts.length ? accounts[0] : ""
      setStateValue("account", currentAccount)
      setStateValue("chain_id", currentChain)


      if (!currentAccount) {
        setDot("")
        stateText.textContent = "Wallet belum terhubung"
        networkText.textContent = `Chain ${parseInt(currentChain, 16)}`
      } else {
        const correctChain = !expectedChain || currentChain.toLowerCase() === expectedChain
        const correctAccount = !expectedAccount || currentAccount.toLowerCase() === expectedAccount
        if (!correctChain) {
          setDot("warning")
          stateText.textContent = "Jaringan tidak sesuai"
          networkText.textContent = `Chain ${parseInt(currentChain, 16)} · diperlukan ${chainLabel}`
        } else if (!correctAccount && data?.tx_data) {
          setDot("warning")
          stateText.textContent = "Akun belum sesuai"
          networkText.textContent = chainLabel
        } else {
          setDot("online")
          stateText.textContent = "Wallet siap"
          networkText.textContent = chainLabel
        }
      }

      updateButtons()
      if (showMessage && currentAccount) {
        setMessage("Wallet terhubung. Tinjau transaksi lalu konfirmasi di MetaMask.")
      }
    } catch (error) {
      setDot("error")
      stateText.textContent = "Gagal membaca wallet"
      setMessage(error?.message || String(error), "error")
      updateButtons()
    }
  }

  async function connectWallet() {
    if (!hasProvider()) {
      setMessage("MetaMask belum terpasang. Buka metamask.io untuk memasang ekstensi.", "error")
      return
    }

    try {
      connectButton.disabled = true
      setMessage("Menunggu izin akun dari MetaMask…")
      const accounts = await window.ethereum.request({ method: "eth_requestAccounts" })
      currentAccount = accounts && accounts.length ? accounts[0] : ""
      await ensureHardhatNetwork()
      await refreshWallet(true)

      if (currentAccount && expectedAccount && currentAccount.toLowerCase() !== expectedAccount) {
        setDot("warning")
        stateText.textContent = "Akun belum sesuai"
        setMessage(
          `Akun aktif tidak sesuai. Pilih akun ${shorten(data.expected_account)} pada MetaMask.`,
          "error",
        )
      }
    } catch (error) {
      setMessage(error?.message || String(error), "error")
      setDot("error")
    } finally {
      connectButton.disabled = false
    }
  }

  async function sendTransaction() {
    if (!hasProvider()) return

    if (!currentAccount) {
      await connectWallet()
      if (!currentAccount) return
    }

    if (!data?.tx_data) {
      setMessage("Data transaksi belum tersedia.", "error")
      return
    }

    if (expectedAccount && currentAccount.toLowerCase() !== expectedAccount) {
      setMessage("Akun aktif bukan pihak yang berhak mengonfirmasi transaksi ini.", "error")
      return
    }

    sendButton.disabled = true
    setMessage("Menyiapkan transaksi…")

    try {
      const correctChain = await ensureHardhatNetwork()
      if (!correctChain) {
        throw new Error(
          `Jaringan MetaMask belum sesuai. Pilih ${chainLabel} di MetaMask.`,
        )
      }

      await refreshWallet(false)

      setMessage("Menunggu persetujuan transaksi di MetaMask…")
      const txHash = await window.ethereum.request({
        method: "eth_sendTransaction",
        params: [{
          from: currentAccount,
          to: data.contract_address,
          data: data.tx_data,
          gas: data.gas_limit || "0xC3500",
          value: "0x0",
        }],
      })

      setStateValue("tx_hash", txHash)
      setStateValue("tx_request_id", String(data.request_id || ""))
      setStateValue("tx_account", currentAccount)
      setTriggerValue("submitted", txHash)
      setMessage(`Transaksi dikirim: ${shorten(txHash, 10, 8)}`, "success")
    } catch (error) {
      const messageText = error?.message || String(error)
      setMessage(messageText, "error")
      setDot("warning")
      sendButton.disabled = false
      setTriggerValue("error", messageText)
    }
  }

  connectButton.onclick = connectWallet
  copyButton.onclick = async () => {
    if (!currentAccount) return
    try {
      await navigator.clipboard.writeText(currentAccount)
      setMessage("Alamat wallet disalin.")
    } catch (error) {
      setMessage(currentAccount)
    }
  }
  sendButton.onclick = sendTransaction

  if (hasProvider()) {
    const accountsHandler = () => refreshWallet(false)
    const chainHandler = () => refreshWallet(false)
    const previousHandlers = parentElement.__coffeeWalletHandlers
    if (previousHandlers && window.ethereum.removeListener) {
      window.ethereum.removeListener("accountsChanged", previousHandlers.accounts)
      window.ethereum.removeListener("chainChanged", previousHandlers.chain)
    }
    parentElement.__coffeeWalletHandlers = {
      accounts: accountsHandler,
      chain: chainHandler,
    }
    window.ethereum.on("accountsChanged", accountsHandler)
    window.ethereum.on("chainChanged", chainHandler)

    refreshWallet(false)

    return () => {
      if (window.ethereum.removeListener) {
        window.ethereum.removeListener("accountsChanged", accountsHandler)
        window.ethereum.removeListener("chainChanged", chainHandler)
      }
    }
  }

  refreshWallet(false)
}
"""

_WALLET_COMPONENT = st.components.v2.component(
    "nusantara_coffee_wallet",
    html=_WALLET_HTML,
    css=_WALLET_CSS,
    js=_WALLET_JS,
)


def render_wallet_panel(
    *,
    key: str,
    chain_id: int,
    contract_address: str = "",
    tx_data: str = "",
    request_id: str = "",
    expected_account: str = "",
    expected_label: str = "Pihak yang berhak",
    action_label: str = "Konfirmasi via MetaMask",
    rpc_url: str = "http://127.0.0.1:8545",
):
    try:
        production = bool(get_runtime_config()["production"])
    except Exception:
        production = False
    chain_name = network_label(chain_id)
    result = _WALLET_COMPONENT(
        key=key,
        data={
            "chain_id_hex": hex(chain_id),
            "chain_name": chain_name,
            "chain_label": chain_name,
            "manual_chain_selection": production,
            "rpc_url": "" if production else rpc_url,
            "contract_address": contract_address,
            "tx_data": tx_data or "",
            "request_id": str(request_id or ""),
            "expected_account": expected_account or "",
            "expected_label": expected_label,
            "action_label": action_label,
            "gas_limit": hex(GAS_LIMIT),
        },
        on_account_change=lambda: None,
        on_chain_id_change=lambda: None,
        on_tx_hash_change=lambda: None,
        on_tx_request_id_change=lambda: None,
        on_tx_account_change=lambda: None,
        on_submitted_change=lambda: None,
        on_error_change=lambda: None,
    )

    account = getattr(result, "account", "") or ""
    chain_id_value = getattr(result, "chain_id", "") or ""
    if account:
        SessionState.set_wallet_info(account, chain_id_value)
    else:
        SessionState.clear_wallet_info()

    return result


def get_tx_hash(result, request_id: str) -> str:
    tx_hash = getattr(result, "tx_hash", "") or ""
    result_request_id = getattr(result, "tx_request_id", "") or ""
    if not tx_hash or str(result_request_id) != str(request_id):
        return ""
    return str(tx_hash)


def wait_for_receipt(w3, tx_hash: str, timeout: int = 120):
    return w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
