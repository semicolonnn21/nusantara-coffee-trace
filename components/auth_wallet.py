import streamlit as st


_AUTH_HTML = """
<div class="auth-wallet">
  <button id="auth-connect" type="button">Hubungkan MetaMask</button>
  <code id="auth-account"></code>
  <button id="auth-sign" type="button" hidden>Tandatangani challenge</button>
  <div id="auth-message" role="status"></div>
</div>
"""

_AUTH_CSS = """
:host { font-family: var(--font-primary, sans-serif); color: var(--color-text-primary, #2B1D16); }
.auth-wallet { display: grid; gap: .65rem; }
button { border: 1px solid #315C43; border-radius: 8px; padding: .65rem .9rem; background: #315C43; color: #FFFEFA; font: inherit; font-weight: 600; cursor: pointer; }
button:disabled { opacity: .55; cursor: wait; }
code { overflow-wrap: anywhere; }
#auth-message { min-height: 1.2rem; font-size: .82rem; }
"""

_AUTH_JS = r"""
export default function (component) {
  const { data, parentElement, setTriggerValue } = component
  const connect = parentElement.querySelector('#auth-connect')
  const sign = parentElement.querySelector('#auth-sign')
  const accountText = parentElement.querySelector('#auth-account')
  const message = parentElement.querySelector('#auth-message')
  let account = ''

  function emit(name, value) { setTriggerValue(name, value || '') }
  function setMessage(value) { message.textContent = value || '' }
  function hasProvider() { return window.ethereum !== undefined }

  if (!connect) {
    restoreSession()
    applySessionCommand()
    return
  }

  connect.onclick = async () => {
    if (!hasProvider()) { setMessage('MetaMask belum terpasang.'); emit('error', 'MetaMask belum terpasang.'); return }
    try {
      connect.disabled = true
      const accounts = await window.ethereum.request({ method: 'eth_requestAccounts' })
      account = accounts?.[0] || ''
      accountText.textContent = account
      sign.hidden = !account || !data?.message
      setMessage(account ? 'Wallet terhubung.' : 'Wallet belum dipilih.')
      emit('account', account)
    } catch (error) {
      setMessage(error?.message || String(error)); emit('error', error?.message || String(error))
    } finally { connect.disabled = false }
  }

  sign.onclick = async () => {
    if (!account || !data?.message) return
    try {
      sign.disabled = true
      const signature = await window.ethereum.request({ method: 'personal_sign', params: [data.message, account] })
      emit('signature', signature); setMessage('Signature diterima.');
    } catch (error) {
      setMessage(error?.message || String(error)); emit('error', error?.message || String(error))
    } finally { sign.disabled = false }
  }

  async function restoreAccount() {
    if (!hasProvider()) return
    try {
      const accounts = await window.ethereum.request({ method: 'eth_accounts' })
      account = accounts?.[0] || ''
      accountText.textContent = account
      sign.hidden = !account || !data?.message
      if (account) emit('account', account)
    } catch (error) { setMessage(error?.message || String(error)) }
  }

  function restoreSession() {
    emit('session_token', window.sessionStorage.getItem('nusantara_auth_session') || '')
  }

  function applySessionCommand() {
    const command = data?.session_command || ''
    if (command.startsWith('set:')) {
      window.sessionStorage.setItem('nusantara_auth_session', command.slice(4))
    } else if (command === 'clear') {
      window.sessionStorage.removeItem('nusantara_auth_session')
    }
  }

  restoreAccount()
  restoreSession()
  applySessionCommand()
}
"""

_AUTH_COMPONENT = st.components.v2.component(
    "nusantara_coffee_auth_wallet",
    html=_AUTH_HTML,
    css=_AUTH_CSS,
    js=_AUTH_JS,
)

_SESSION_BRIDGE = st.components.v2.component(
    "nusantara_coffee_session_bridge",
    html="<div hidden></div>",
    js=_AUTH_JS,
)


def render_auth_wallet(*, key: str, message: str = ""):
    return _AUTH_COMPONENT(
        key=key,
        data={"message": message},
        on_account_change=lambda: None,
        on_signature_change=lambda: None,
        on_error_change=lambda: None,
        on_session_token=lambda: None,
)


def render_session_bridge(*, key: str, command: str = ""):
    return _SESSION_BRIDGE(
        key=key,
        data={"message": "", "session_command": command},
        on_account_change=lambda: None,
        on_signature_change=lambda: None,
        on_error_change=lambda: None,
        on_session_token=lambda: None,
    )
