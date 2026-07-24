from __future__ import annotations

import hashlib
from pathlib import Path

from bitcoin_village.bitcoin_gateway.bootstrap import (
    _wait_for_txindex,
    derive_provisioning_material,
)
from bitcoin_village.bitcoin_gateway.config import load_bootstrap_config
from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.schemas import CoreReadinessV1

ROOT = Path(__file__).resolve().parents[2]
BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


class DescriptorClient:
    def get_descriptor_info(self, descriptor: str) -> dict[str, object]:
        if len(descriptor) == 73 and descriptor.startswith("wpkh(c"):
            return {
                "descriptor": "wpkh(02" + "1" * 64 + ")#public00",
                "checksum": hashlib.sha256(descriptor.encode()).hexdigest()[:8],
                "hasprivatekeys": True,
            }
        return {
            "descriptor": descriptor + "#pub00000",
            "checksum": "pub00000",
            "hasprivatekeys": False,
        }

    def derive_addresses(self, descriptor: str) -> list[str]:
        digest = hashlib.sha256(descriptor.encode()).digest()
        payload = "".join(BECH32[value % 32] for value in digest)
        return ["bcrt1q" + (payload * 2)[:38]]

    def validate_address(self, address: str) -> dict[str, object]:
        script = "0014" + hashlib.sha256(address.encode()).hexdigest()[:40]
        return {
            "isvalid": True,
            "iswitness": True,
            "witness_version": 0,
            "address": address,
            "scriptPubKey": script,
        }


class CatchingUpTxIndexClient:
    def __init__(self) -> None:
        self.readiness_calls = 0

    def get_block_count(self) -> int:
        return 101

    def get_network_info(self) -> dict[str, object]:
        return {"version": 300300, "subversion": "/Satoshi:30.3.0/"}

    def get_blockchain_info(self) -> dict[str, object]:
        return {"chain": "regtest", "blocks": 101, "bestblockhash": "ab" * 32}

    def get_index_info(self) -> dict[str, object]:
        self.readiness_calls += 1
        return {
            "txindex": {
                "synced": self.readiness_calls > 1,
                "best_block_height": 101 if self.readiness_calls > 1 else 100,
            }
        }

    def get_mempool_info(self) -> dict[str, object]:
        return {"size": 0}


def test_txindex_wait_accepts_only_the_exact_expected_tip() -> None:
    client = CatchingUpTxIndexClient()
    readiness = _wait_for_txindex(
        client,
        expected_height=101,
        height_error="maturity_sequence_mismatch",
        timeout_seconds=1,
        poll_interval_seconds=0,
    )

    assert readiness == CoreReadinessV1(
        version=300300,
        subversion="/Satoshi:30.3.0/",
        chain="regtest",
        height=101,
        best_block_hash="ab" * 32,
        txindex_synced=True,
        mempool_size=0,
    )
    assert client.readiness_calls == 2


def test_txindex_wait_rejects_an_unexpected_chain_height_immediately() -> None:
    client = CatchingUpTxIndexClient()

    try:
        _wait_for_txindex(
            client,
            expected_height=102,
            height_error="confirmation_mismatch",
            timeout_seconds=1,
            poll_interval_seconds=0,
        )
    except GatewayError as error:
        assert error.code == "confirmation_mismatch"
    else:
        raise AssertionError("unexpected height was accepted")


def test_provisioning_derives_two_admin_identities_and_sixty_direct_outputs() -> None:
    config = load_bootstrap_config(
        ROOT / "scenarios/bootstrap/closed_supply_150m_v1.yaml"
    )
    first = derive_provisioning_material(DescriptorClient(), config, bytes(range(32)))
    second = derive_provisioning_material(DescriptorClient(), config, bytes(range(32)))
    try:
        assert first.technical_mining.address_ref == second.technical_mining.address_ref
        assert first.government_receive.address_ref == second.government_receive.address_ref
        assert first.actor_outputs == second.actor_outputs
        assert len(first.actor_outputs) == 60
        assert len({output.address for output in first.actor_outputs}) == 60
        assert {output.physical_vout for output in first.actor_outputs} == set(
            range(1, 61)
        )
        assert {output.logical_slot_index for output in first.actor_outputs} == set(
            range(60)
        )
        assert sum(output.value_sats for output in first.actor_outputs) == 136_000_000
        assert all(output.address.startswith("bcrt1q") for output in first.actor_outputs)
        assert all(
            output.script_pub_key.startswith("0014")
            for output in first.actor_outputs
        )
        rendered = repr(first)
        assert "wpkh(" not in rendered
        assert "cMa" not in rendered
    finally:
        first.clear()
        second.clear()


def test_distinct_roots_change_actor_destinations_and_physical_order() -> None:
    config = load_bootstrap_config(
        ROOT / "scenarios/bootstrap/closed_supply_150m_v1.yaml"
    )
    first = derive_provisioning_material(DescriptorClient(), config, b"\x11" * 32)
    second = derive_provisioning_material(DescriptorClient(), config, b"\x22" * 32)
    try:
        assert {
            output.address for output in first.actor_outputs
        } != {output.address for output in second.actor_outputs}
        assert [
            output.logical_slot_index
            for output in sorted(first.actor_outputs, key=lambda item: item.physical_vout)
        ] != [
            output.logical_slot_index
            for output in sorted(second.actor_outputs, key=lambda item: item.physical_vout)
        ]
        assert sum(output.value_sats for output in first.actor_outputs) == sum(
            output.value_sats for output in second.actor_outputs
        )
    finally:
        first.clear()
        second.clear()
