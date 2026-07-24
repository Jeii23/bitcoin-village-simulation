from __future__ import annotations

from bitcoin_village.bitcoin_gateway.keys import (
    SecretBuffer,
    compressed_public_key,
    compressed_testnet_wif,
    derive_private_scalar,
    deterministic_wallet_name,
    domain_roots,
    logical_actor_slots,
    permute_actor_slots,
    split_balance,
    wallet_passphrase,
)
from bitcoin_village.bitcoin_gateway.schemas import CANONICAL_ACTORS


def test_split_policy_uses_exact_integer_remainder_rule() -> None:
    assert split_balance(18_000_000) == (7_200_000, 5_400_000, 3_600_000, 1_800_000)
    assert split_balance(101) == (40, 30, 20, 11)
    assert sum(split_balance(101)) == 101


def test_domain_separation_produces_fifteen_roots_and_four_keys_each() -> None:
    root = bytes(range(32))
    actors = tuple(actor for actor, _balance in CANONICAL_ACTORS)
    technical, government, actor_roots, ordering = domain_roots(
        root,
        "closed_supply_150m_v1",
        actors,
    )
    all_roots = [technical, government, ordering, *actor_roots.values()]
    assert len(actor_roots) == 15
    assert len(set(all_roots)) == 18

    keys = {
        derive_private_scalar(actor_roots[actor], split)
        for actor in actors
        for split in ("split_40", "split_30", "split_20", "split_10")
    }
    assert len(keys) == 60
    assert not keys.intersection(
        {
            derive_private_scalar(technical, "mining"),
            derive_private_scalar(technical, "change"),
            derive_private_scalar(government, "receive"),
        }
    )


def test_secp256k1_public_key_and_testnet_wif_known_scalar_one() -> None:
    scalar = (1).to_bytes(32, "big")
    assert compressed_public_key(scalar) == (
        "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
    )
    expected = "".join(
        ("cMahea7zqjxrtgAbB7LSGbc", "QUr1uX1ojuat9jZodMN87JcbXMTcA")
    )
    assert compressed_testnet_wif(scalar) == expected


def test_actor_output_permutation_is_stable_complete_and_not_grouped() -> None:
    root = bytes(reversed(range(32)))
    allocations = logical_actor_slots(CANONICAL_ACTORS)
    first = permute_actor_slots(root, "closed_supply_150m_v1", allocations)
    second = permute_actor_slots(root, "closed_supply_150m_v1", allocations)
    assert first == second
    assert {slot.logical_slot_index for slot in first} == set(range(60))
    assert [slot.logical_slot_index for slot in first] != list(range(60))
    assert sum(slot.value_sats for slot in first) == 136_000_000


def test_wallet_names_and_passphrases_are_deterministic_and_domain_separated() -> None:
    root = bytes(range(32))
    assert deterministic_wallet_name("closed_supply_150m_v1", "technical_mining_v1") == (
        deterministic_wallet_name("closed_supply_150m_v1", "technical_mining_v1")
    )
    assert deterministic_wallet_name(
        "closed_supply_150m_v1", "technical_mining_v1"
    ) != deterministic_wallet_name(
        "closed_supply_150m_v1", "government_treasury_v1"
    )
    assert wallet_passphrase(root, "technical_mining_v1") != wallet_passphrase(
        root, "government_treasury_v1"
    )


def test_secret_buffer_never_renders_plaintext_and_clears() -> None:
    value = SecretBuffer(bytes(range(32)))
    assert "redacted" in repr(value).casefold()
    assert bytes(range(32)).hex() not in repr(value)
    value.clear()
    assert "redacted" in str(value).casefold()
