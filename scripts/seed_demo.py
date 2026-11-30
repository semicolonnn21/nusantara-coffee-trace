#!/usr/bin/env python3
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from web3 import Web3

from config.constants import DEFAULT_RPC_URL, PROJECT_DIR
from services.blockchain import get_deployment


def get_web3():
    w3 = Web3(Web3.HTTPProvider(DEFAULT_RPC_URL, request_kwargs={"timeout": 10}))
    if not w3.is_connected():
        raise RuntimeError("Hardhat node tidak terhubung.")
    return w3


def wait_tx(w3, tx_hash):
    return w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)


def create_batch(contract, account, coffee_name, origin, quantity, metadata_uri):
    fn = contract.functions.createBatch(
        coffee_name, origin, quantity, metadata_uri
    )
    tx = fn.transact({"from": account.address})
    receipt = wait_tx(w3, tx)
    for log in receipt.logs:
        try:
            parsed = contract.events.BatchCreated().process_log(log)
            token_id = int(parsed.args.tokenId)
            print(f"  Batch #{token_id}: {coffee_name} ({origin})")
            return token_id
        except Exception:
            pass
    raise RuntimeError("BatchCreated event not found")


def update_status(contract, account, token_id, new_status):
    fn = contract.functions.updateStatus(token_id, new_status)
    tx = fn.transact({"from": account.address})
    wait_tx(w3, tx)
    print(f"  Status batch #{token_id} -> {new_status}")


def ship(contract, account, token_id, receiver):
    fn = contract.functions.shipCoffee(token_id, receiver)
    tx = fn.transact({"from": account.address})
    wait_tx(w3, tx)
    print(f"  Ship batch #{token_id} -> {receiver}")


def receive(contract, account, token_id):
    fn = contract.functions.receiveCoffee(token_id)
    tx = fn.transact({"from": account.address})
    wait_tx(w3, tx)
    print(f"  Receive batch #{token_id}")


def transfer_custody(contract, account, token_id, new_owner):
    fn = contract.functions.transferCustody(token_id, new_owner)
    tx = fn.transact({"from": account.address})
    wait_tx(w3, tx)
    print(f"  Transfer custody batch #{token_id} -> {new_owner}")


def main():
    global w3
    print("🌱 Memulai seed demo...")

    w3 = get_web3()
    print(f"  Node: {DEFAULT_RPC_URL}")
    print(f"  Chain ID: {w3.eth.chain_id}")

    deployment = get_deployment()
    contract_address = Web3.to_checksum_address(deployment["address"])
    print(f"  Kontrak: {contract_address}")

    with open(
        Path(__file__).parent.parent
        / "artifacts"
        / "contracts"
        / "CoffeeTraceability.sol"
        / "CoffeeTraceability.json",
        "r",
    ) as f:
        artifact = json.load(f)

    contract = w3.eth.contract(address=contract_address, abi=artifact["abi"])

    creator_pk = (
        "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
    )
    creator = w3.eth.account.from_key(creator_pk)
    print(f"  Creator: {creator.address}")

    receiver1_pk = (
        "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
    )
    receiver1 = w3.eth.account.from_key(receiver1_pk)
    print(f"  Receiver1 (warehouse): {receiver1.address}")

    receiver2_pk = (
        "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"
    )
    receiver2 = w3.eth.account.from_key(receiver2_pk)
    print(f"  Receiver2 (retail): {receiver2.address}")

    batches = [
        ("Arabika Gayo", "Takengon, Aceh", 120),
        ("Robusta Temanggung", "Temanggung, Jawa Tengah", 200),
        ("Luwak Bali", "Kintamani, Bali", 50),
        ("Toraja Kalosi", "Enrekang, Sulawesi Selatan", 180),
        ("Flores Bajawa", "Bajawa, NTT", 90),
        ("Java Preanger", "Ciwidey, Jawa Barat", 150),
        ("Sumatra Mandheling", "Lintong, Sumatera Utara", 110),
    ]

    print("\n1. Membuat 7 batch (CREATED)...")
    token_ids = []
    for name, origin, qty in batches:
        token_id = create_batch(contract, creator, name, origin, qty, "ipfs://demo")
        token_ids.append(token_id)

    print("\n2. Update 1-6 ke HARVESTED (1)...")
    for tid in token_ids[:6]:
        update_status(contract, creator, tid, 1)

    print("\n3. Update 1-5 ke PROCESSED (2)...")
    for tid in token_ids[:5]:
        update_status(contract, creator, tid, 2)

    print("\n4. Ship batch 1-4 ke warehouse (IN_TRANSIT)...")
    for tid in token_ids[:4]:
        ship(contract, creator, tid, receiver1.address)

    print("\n5. Receive batch 1-4 oleh warehouse (WAREHOUSED)...")
    for tid in token_ids[:4]:
        receive(contract, receiver1, tid)

    print("\n6. Update batch 1-3 ke RETAIL (5)...")
    for tid in token_ids[:3]:
        update_status(contract, receiver1, tid, 5)

    print("\n7. Update batch 1 ke SOLD (6)...")
    update_status(contract, receiver1, token_ids[0], 6)

    print("\n8. Transfer custody batch 4 (WAREHOUSED) receiver1 -> receiver2...")
    transfer_custody(contract, receiver1, token_ids[3], receiver2.address)

    print("\n9. Update batch 4 (owner receiver2) ke RETAIL (5)...")
    update_status(contract, receiver2, token_ids[3], 5)

    print("\n✅ Seed demo selesai!")
    print(f"   Batch IDs: {token_ids}")
    print("   Status akhir:")
    print(f"     #{token_ids[0]}: SOLD")
    print(f"     #{token_ids[1]}: RETAIL")
    print(f"     #{token_ids[2]}: RETAIL")
    print(f"     #{token_ids[3]}: RETAIL (custody transferred)")
    print(f"     #{token_ids[4]}: RETAIL")
    print(f"     #{token_ids[5]}: PROCESSED")
    print(f"     #{token_ids[6]}: CREATED")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)