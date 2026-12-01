"""User-facing names and hints for the chain the app is connected to."""


def network_label(chain_id: int | None) -> str:
    if chain_id is None:
        return "Jaringan tidak diketahui"
    if int(chain_id) == 11155111:
        return "Sepolia"
    if int(chain_id) == 31337:
        return "Hardhat Local"
    return f"Chain {int(chain_id)}"


def offline_hint(production: bool) -> str:
    if production:
        return "Periksa koneksi ke RPC Sepolia lalu muat ulang halaman."
    return "Jalankan hardhat node lalu muat ulang halaman."
