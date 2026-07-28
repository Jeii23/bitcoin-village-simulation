"""Closed, typed Bitcoin Core 30.3 JSON-RPC transport."""

from __future__ import annotations

import base64
import http.client
import json
import re
import socket
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path
from typing import Final
from urllib.parse import quote

from bitcoin_village.bitcoin_gateway.errors import GatewayError
from bitcoin_village.bitcoin_gateway.keys import deterministic_wallet_name
from bitcoin_village.bitcoin_gateway.wallet_schemas import ActorWalletRecordV1
from bitcoin_village.security import load_bitcoin_gateway_credentials

CORE_HOST: Final = "bitcoin-core"
CORE_PORT: Final = 18443
MAX_RESPONSE_BYTES: Final = 8 * 1024 * 1024
RPC_TIMEOUT_SECONDS: Final = 10.0
_WALLET_NAME_RE = re.compile(r"^w_[0-9a-f]{24}$")
_ACTOR_WALLET_NAME_RE = re.compile(r"^p4w_[0-9a-f]{32}$")


class CoreOperation(StrEnum):
    GET_NETWORK_INFO = "getnetworkinfo"
    GET_BLOCKCHAIN_INFO = "getblockchaininfo"
    GET_INDEX_INFO = "getindexinfo"
    GET_MEMPOOL_INFO = "getmempoolinfo"
    GET_BLOCK_COUNT = "getblockcount"
    GET_BLOCK_HASH = "getblockhash"
    GET_BLOCK_HEADER = "getblockheader"
    GET_BLOCK = "getblock"
    GET_RAW_TRANSACTION = "getrawtransaction"
    GET_TX_OUT = "gettxout"
    GET_MEMPOOL_ENTRY = "getmempoolentry"
    GET_BLOCK_TEMPLATE = "getblocktemplate"
    LIST_WALLETS = "listwallets"
    LIST_WALLET_DIR = "listwalletdir"
    CREATE_WALLET = "createwallet"
    LOAD_WALLET = "loadwallet"
    GET_WALLET_INFO = "getwalletinfo"
    IMPORT_DESCRIPTORS = "importdescriptors"
    LIST_DESCRIPTORS = "listdescriptors"
    GET_ADDRESS_INFO = "getaddressinfo"
    GET_BALANCES = "getbalances"
    LIST_UNSPENT = "listunspent"
    LIST_TRANSACTIONS = "listtransactions"
    GET_TRANSACTION = "gettransaction"
    RESCAN_BLOCKCHAIN = "rescanblockchain"
    LOCK_UNSPENT = "lockunspent"
    LIST_LOCK_UNSPENT = "listlockunspent"
    WALLET_PASSPHRASE = "walletpassphrase"
    WALLET_LOCK = "walletlock"
    GET_DESCRIPTOR_INFO = "getdescriptorinfo"
    DERIVE_ADDRESSES = "deriveaddresses"
    VALIDATE_ADDRESS = "validateaddress"
    SET_MOCK_TIME = "setmocktime"
    GENERATE_TO_ADDRESS = "generatetoaddress"
    CREATE_PSBT = "createpsbt"
    DECODE_PSBT = "decodepsbt"
    WALLET_PROCESS_PSBT = "walletprocesspsbt"
    FINALIZE_PSBT = "finalizepsbt"
    DECODE_RAW_TRANSACTION = "decoderawtransaction"
    TEST_MEMPOOL_ACCEPT = "testmempoolaccept"
    SEND_RAW_TRANSACTION = "sendrawtransaction"
    SYNC_WITH_VALIDATION_INTERFACE_QUEUE = "syncwithvalidationinterfacequeue"
    GET_RAW_MEMPOOL = "getrawmempool"


@dataclass(frozen=True, slots=True)
class _WalletEndpoint:
    identity_id: str
    internal_name: str

    def __post_init__(self) -> None:
        administrative = self.identity_id in {
            "technical_mining_v1",
            "government_treasury_v1",
        } and _WALLET_NAME_RE.fullmatch(self.internal_name)
        actor = (
            re.fullmatch(r"actor:[a-z0-9][a-z0-9_-]*:wallet:[0-3]", self.identity_id)
            is not None
            and _ACTOR_WALLET_NAME_RE.fullmatch(self.internal_name) is not None
        )
        if not (administrative or actor):
            raise GatewayError("authorization_denied")


def wallet_endpoint(scenario_id: str, identity_id: str) -> _WalletEndpoint:
    return _WalletEndpoint(
        identity_id=identity_id,
        internal_name=deterministic_wallet_name(scenario_id, identity_id),
    )


def _actor_wallet_endpoint_from_record(
    record: ActorWalletRecordV1,
) -> _WalletEndpoint:
    if not isinstance(record, ActorWalletRecordV1):
        raise GatewayError("authorization_denied")
    return _WalletEndpoint(
        identity_id=(
            f"actor:{record.actor_identifier}:wallet:{record.wallet_ordinal}"
        ),
        internal_name=record.core_wallet_name,
    )


def sats_to_btc_string(satoshis: int) -> str:
    if (
        not isinstance(satoshis, int)
        or isinstance(satoshis, bool)
        or satoshis < 0
        or satoshis > 21_000_000 * 100_000_000
    ):
        raise GatewayError("core_protocol_invalid")
    return f"{satoshis // 100_000_000}.{satoshis % 100_000_000:08d}"


def btc_to_sats(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise GatewayError("core_protocol_invalid")
    try:
        decimal = Decimal(str(value))
        scaled = decimal * Decimal(100_000_000)
    except (InvalidOperation, ValueError):
        raise GatewayError("core_protocol_invalid") from None
    if (
        not decimal.is_finite()
        or decimal < 0
        or scaled != scaled.to_integral_value()
        or scaled > Decimal(21_000_000 * 100_000_000)
    ):
        raise GatewayError("core_protocol_invalid")
    return int(scaled)


class CoreRpcClient:
    """Fixed-destination client with no caller-selected RPC method surface."""

    __slots__ = ("_basic_header", "_counter")

    def __init__(self, basic_header: str) -> None:
        if not basic_header.startswith("Basic ") or len(basic_header) > 4096:
            raise GatewayError("authorization_denied")
        self._basic_header = basic_header
        self._counter = 0

    @classmethod
    def from_credentials_file(cls, path: Path) -> "CoreRpcClient":
        try:
            credentials = load_bitcoin_gateway_credentials(path)
            username = credentials.BITCOIN_CORE_RPC_USER.get_secret_value()
            password = credentials.BITCOIN_CORE_RPC_PASSWORD.get_secret_value()
            token = base64.b64encode(
                f"{username}:{password}".encode("utf-8", errors="strict")
            ).decode("ascii")
        except Exception:
            raise GatewayError("authorization_denied") from None
        return cls(f"Basic {token}")

    def __repr__(self) -> str:
        return "CoreRpcClient(<private-transport>)"

    @staticmethod
    def _validate_result(operation: CoreOperation, result: object) -> object:
        integer_operations = {CoreOperation.GET_BLOCK_COUNT}
        string_operations = {
            CoreOperation.GET_BLOCK_HASH,
            CoreOperation.CREATE_PSBT,
            CoreOperation.SEND_RAW_TRANSACTION,
        }
        list_operations = {
            CoreOperation.LIST_WALLETS,
            CoreOperation.IMPORT_DESCRIPTORS,
            CoreOperation.DERIVE_ADDRESSES,
            CoreOperation.LIST_UNSPENT,
            CoreOperation.TEST_MEMPOOL_ACCEPT,
            CoreOperation.GENERATE_TO_ADDRESS,
            CoreOperation.LIST_TRANSACTIONS,
            CoreOperation.LIST_LOCK_UNSPENT,
        }
        boolean_operations = {CoreOperation.LOCK_UNSPENT}
        null_operations = {
            CoreOperation.SET_MOCK_TIME,
            CoreOperation.WALLET_PASSPHRASE,
            CoreOperation.WALLET_LOCK,
            CoreOperation.SYNC_WITH_VALIDATION_INTERFACE_QUEUE,
        }
        if operation is CoreOperation.GET_TX_OUT and result is None:
            return None
        if operation in integer_operations and (
            not isinstance(result, int) or isinstance(result, bool)
        ):
            raise GatewayError("core_protocol_invalid")
        if operation in string_operations and not isinstance(result, str):
            raise GatewayError("core_protocol_invalid")
        if operation in list_operations and not isinstance(result, list):
            raise GatewayError("core_protocol_invalid")
        if operation in boolean_operations and not isinstance(result, bool):
            raise GatewayError("core_protocol_invalid")
        if operation in null_operations and result is not None:
            raise GatewayError("core_protocol_invalid")
        if operation not in (
            integer_operations
            | string_operations
            | list_operations
            | boolean_operations
            | null_operations
        ):
            if not isinstance(result, dict):
                raise GatewayError("core_protocol_invalid")
        return result

    def _execute(
        self,
        operation: CoreOperation,
        parameters: list[object] | dict[str, object],
        *,
        wallet: _WalletEndpoint | None = None,
    ) -> object:
        if not isinstance(operation, CoreOperation):
            raise GatewayError("authorization_denied")
        if wallet is not None and not isinstance(wallet, _WalletEndpoint):
            raise GatewayError("authorization_denied")
        self._counter += 1
        request_id = f"bvs-{self._counter}"
        payload = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": operation.value,
                "params": parameters,
            },
            ensure_ascii=True,
            separators=(",", ":"),
        ).encode("ascii")
        path = "/" if wallet is None else f"/wallet/{quote(wallet.internal_name, safe='')}"
        headers = {
            "Authorization": self._basic_header,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Connection": "close",
        }
        connection = http.client.HTTPConnection(
            CORE_HOST,
            CORE_PORT,
            timeout=RPC_TIMEOUT_SECONDS,
        )
        try:
            connection.request("POST", path, body=payload, headers=headers)
            response = connection.getresponse()
            if response.status != 200:
                response.read(min(MAX_RESPONSE_BYTES, 4096))
                raise GatewayError("core_unavailable", retryable=response.status >= 500)
            length = response.getheader("Content-Length")
            if length is not None:
                try:
                    if int(length) < 0 or int(length) > MAX_RESPONSE_BYTES:
                        raise GatewayError("core_protocol_invalid")
                except ValueError:
                    raise GatewayError("core_protocol_invalid") from None
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise GatewayError("core_protocol_invalid")
        except GatewayError:
            raise
        except (TimeoutError, socket.timeout):
            raise GatewayError("core_timeout", retryable=True) from None
        except (OSError, http.client.HTTPException):
            raise GatewayError("core_unavailable", retryable=True) from None
        finally:
            connection.close()
        try:
            decoded = json.loads(raw, parse_float=Decimal)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise GatewayError("core_protocol_invalid") from None
        if not isinstance(decoded, dict):
            raise GatewayError("core_protocol_invalid")
        has_result = "result" in decoded
        has_error = "error" in decoded
        if (
            decoded.get("jsonrpc") not in {None, "2.0"}
            or decoded.get("id") != request_id
            or set(decoded) - {"jsonrpc", "id", "result", "error"}
            or has_result == has_error
        ):
            raise GatewayError("core_protocol_invalid")
        error = decoded.get("error")
        if (
            operation is CoreOperation.GET_MEMPOOL_ENTRY
            and isinstance(error, dict)
            and error.get("code") == -5
        ):
            return None
        if has_error:
            raise GatewayError("core_protocol_invalid")
        return self._validate_result(operation, decoded["result"])

    def get_network_info(self) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_NETWORK_INFO, []))

    def get_blockchain_info(self) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_BLOCKCHAIN_INFO, []))

    def get_index_info(self) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_INDEX_INFO, ["txindex"]))

    def get_mempool_info(self) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_MEMPOOL_INFO, []))

    def get_block_count(self) -> int:
        return int(self._execute(CoreOperation.GET_BLOCK_COUNT, []))

    def get_block_hash(self, height: int) -> str:
        if not isinstance(height, int) or isinstance(height, bool) or height < 0:
            raise GatewayError("core_protocol_invalid")
        return str(self._execute(CoreOperation.GET_BLOCK_HASH, [height]))

    def get_block_header(self, block_hash: str) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_BLOCK_HEADER, [block_hash, True]))

    def get_block(self, block_hash: str, verbosity: int = 2) -> dict[str, object]:
        if verbosity not in {1, 2}:
            raise GatewayError("core_protocol_invalid")
        return dict(self._execute(CoreOperation.GET_BLOCK, [block_hash, verbosity]))

    def get_raw_transaction(
        self, txid: str, verbose: bool = True, block_hash: str | None = None
    ) -> dict[str, object]:
        parameters: list[object] = [txid, verbose]
        if block_hash is not None:
            parameters.append(block_hash)
        return dict(self._execute(CoreOperation.GET_RAW_TRANSACTION, parameters))

    def get_tx_out(self, txid: str, vout: int) -> dict[str, object] | None:
        result = self._execute(CoreOperation.GET_TX_OUT, [txid, vout, True])
        if result is None:
            return None
        if not isinstance(result, dict):
            raise GatewayError("core_protocol_invalid")
        return dict(result)

    def get_mempool_entry(self, txid: str) -> dict[str, object] | None:
        result = self._execute(CoreOperation.GET_MEMPOOL_ENTRY, [txid])
        if result is None:
            return None
        if not isinstance(result, dict):
            raise GatewayError("core_protocol_invalid")
        return dict(result)

    def get_block_template(self) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.GET_BLOCK_TEMPLATE,
                [{"rules": ["segwit"]}],
            )
        )

    def list_wallets(self) -> list[str]:
        result = self._execute(CoreOperation.LIST_WALLETS, [])
        if not all(isinstance(item, str) for item in result):
            raise GatewayError("core_protocol_invalid")
        return list(result)

    def list_wallet_dir(self) -> list[str]:
        result = dict(self._execute(CoreOperation.LIST_WALLET_DIR, []))
        wallets = result.get("wallets")
        if not isinstance(wallets, list):
            raise GatewayError("core_protocol_invalid")
        names = [
            item.get("name")
            for item in wallets
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ]
        if len(names) != len(wallets):
            raise GatewayError("core_protocol_invalid")
        return names

    def create_wallet(self, wallet: _WalletEndpoint, passphrase: str) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.CREATE_WALLET,
                {
                    "wallet_name": wallet.internal_name,
                    "disable_private_keys": False,
                    "blank": True,
                    "passphrase": passphrase,
                    "avoid_reuse": False,
                    "descriptors": True,
                    "load_on_startup": True,
                    "external_signer": False,
                },
            )
        )

    def load_wallet(self, wallet: _WalletEndpoint) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.LOAD_WALLET,
                {"filename": wallet.internal_name, "load_on_startup": True},
            )
        )

    def get_wallet_info(self, wallet: _WalletEndpoint) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_WALLET_INFO, [], wallet=wallet))

    def import_descriptors(
        self, wallet: _WalletEndpoint, requests: list[dict[str, object]]
    ) -> list[dict[str, object]]:
        result = self._execute(
            CoreOperation.IMPORT_DESCRIPTORS,
            [requests],
            wallet=wallet,
        )
        if not all(isinstance(item, dict) for item in result):
            raise GatewayError("core_protocol_invalid")
        return [dict(item) for item in result]

    def list_descriptors(self, wallet: _WalletEndpoint) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.LIST_DESCRIPTORS,
                [False],
                wallet=wallet,
            )
        )

    def get_address_info(
        self, wallet: _WalletEndpoint, address: str
    ) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.GET_ADDRESS_INFO,
                [address],
                wallet=wallet,
            )
        )

    def get_balances(self, wallet: _WalletEndpoint) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_BALANCES, [], wallet=wallet))

    def list_unspent(
        self,
        wallet: _WalletEndpoint,
        *,
        minimum_confirmations: int = 1,
        addresses: list[str] | None = None,
        include_unsafe: bool = False,
    ) -> list[dict[str, object]]:
        if (
            not isinstance(minimum_confirmations, int)
            or isinstance(minimum_confirmations, bool)
            or not 0 <= minimum_confirmations <= 9_999_999
            or not isinstance(include_unsafe, bool)
        ):
            raise GatewayError("core_protocol_invalid")
        result = self._execute(
            CoreOperation.LIST_UNSPENT,
            [
                minimum_confirmations,
                9_999_999,
                addresses or [],
                include_unsafe,
            ],
            wallet=wallet,
        )
        if not all(isinstance(item, dict) for item in result):
            raise GatewayError("core_protocol_invalid")
        return [dict(item) for item in result]

    def get_transaction(self, wallet: _WalletEndpoint, txid: str) -> dict[str, object]:
        return dict(
            self._execute(CoreOperation.GET_TRANSACTION, [txid, True], wallet=wallet)
        )

    def get_actor_transaction(
        self, wallet: _WalletEndpoint, txid: str
    ) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.GET_TRANSACTION,
                [txid, False, False],
                wallet=wallet,
            )
        )

    def list_transactions(self, wallet: _WalletEndpoint) -> list[dict[str, object]]:
        result = self._execute(
            CoreOperation.LIST_TRANSACTIONS,
            ["*", 1024, 0, False],
            wallet=wallet,
        )
        if not all(isinstance(item, dict) for item in result):
            raise GatewayError("core_protocol_invalid")
        return [dict(item) for item in result]

    def rescan_blockchain(self, wallet: _WalletEndpoint) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.RESCAN_BLOCKCHAIN,
                [0, 102],
                wallet=wallet,
            )
        )

    def lock_unspent(
        self,
        wallet: _WalletEndpoint,
        *,
        unlock: bool,
        outpoints: list[dict[str, object]],
    ) -> None:
        if (
            not isinstance(unlock, bool)
            or not 1 <= len(outpoints) <= 64
            or any(set(item) != {"txid", "vout"} for item in outpoints)
        ):
            raise GatewayError("core_protocol_invalid")
        parameters: list[object] = [unlock, outpoints]
        if not unlock:
            parameters.append(True)
        if self._execute(
            CoreOperation.LOCK_UNSPENT,
            parameters,
            wallet=wallet,
        ) is not True:
            raise GatewayError("core_protocol_invalid")

    def list_lock_unspent(
        self, wallet: _WalletEndpoint
    ) -> list[dict[str, object]]:
        result = self._execute(
            CoreOperation.LIST_LOCK_UNSPENT,
            [],
            wallet=wallet,
        )
        if not all(
            isinstance(item, dict) and set(item) == {"txid", "vout"}
            for item in result
        ):
            raise GatewayError("core_protocol_invalid")
        return [dict(item) for item in result]

    def sync_with_validation_interface_queue(self) -> None:
        self._execute(
            CoreOperation.SYNC_WITH_VALIDATION_INTERFACE_QUEUE,
            [],
        )

    def get_mempool_sequence(self) -> int:
        result = self._execute(CoreOperation.GET_RAW_MEMPOOL, [False, True])
        if not isinstance(result, dict) or set(result) != {
            "txids",
            "mempool_sequence",
        }:
            raise GatewayError("core_protocol_invalid")
        txids = result.get("txids")
        sequence = result.get("mempool_sequence")
        if (
            not isinstance(txids, list)
            or any(
                not isinstance(txid, str)
                or len(txid) != 64
                or any(character not in "0123456789abcdef" for character in txid)
                for txid in txids
            )
            or not isinstance(sequence, int)
            or isinstance(sequence, bool)
            or not 0 <= sequence <= 0xFFFFFFFFFFFFFFFF
        ):
            raise GatewayError("core_protocol_invalid")
        return sequence

    def unlock_wallet(
        self, wallet: _WalletEndpoint, passphrase: str, seconds: int = 5
    ) -> None:
        if seconds != 5:
            raise GatewayError("authorization_denied")
        self._execute(
            CoreOperation.WALLET_PASSPHRASE,
            [passphrase, seconds],
            wallet=wallet,
        )

    def lock_wallet(self, wallet: _WalletEndpoint) -> None:
        self._execute(CoreOperation.WALLET_LOCK, [], wallet=wallet)

    def get_descriptor_info(self, descriptor: str) -> dict[str, object]:
        return dict(self._execute(CoreOperation.GET_DESCRIPTOR_INFO, [descriptor]))

    def derive_addresses(self, descriptor: str) -> list[str]:
        result = self._execute(CoreOperation.DERIVE_ADDRESSES, [descriptor])
        if not all(isinstance(item, str) for item in result):
            raise GatewayError("core_protocol_invalid")
        return list(result)

    def validate_address(self, address: str) -> dict[str, object]:
        return dict(self._execute(CoreOperation.VALIDATE_ADDRESS, [address]))

    def set_mock_time(self, epoch: int) -> None:
        if not isinstance(epoch, int) or isinstance(epoch, bool) or not 0 < epoch <= 4_102_444_800:
            raise GatewayError("core_protocol_invalid")
        self._execute(CoreOperation.SET_MOCK_TIME, [epoch])

    def generate_to_address(self, address: str) -> str:
        result = self._execute(CoreOperation.GENERATE_TO_ADDRESS, [1, address, 1_000_000])
        if len(result) != 1 or not isinstance(result[0], str):
            raise GatewayError("core_protocol_invalid")
        return result[0]

    def create_psbt(
        self,
        txid: str,
        vout: int,
        ordered_outputs: list[tuple[str, int]],
    ) -> str:
        outputs = [{address: sats_to_btc_string(value)} for address, value in ordered_outputs]
        result = self._execute(
            CoreOperation.CREATE_PSBT,
            [
                [{"txid": txid, "vout": vout, "sequence": 4_294_967_295}],
                outputs,
                0,
                False,
            ],
        )
        if not isinstance(result, str) or not result:
            raise GatewayError("core_protocol_invalid")
        return result

    def decode_psbt(self, psbt: str) -> dict[str, object]:
        return dict(self._execute(CoreOperation.DECODE_PSBT, [psbt]))

    def wallet_process_psbt(self, wallet: _WalletEndpoint, psbt: str) -> dict[str, object]:
        return dict(
            self._execute(
                CoreOperation.WALLET_PROCESS_PSBT,
                [psbt, True, "ALL", True, True],
                wallet=wallet,
            )
        )

    def finalize_psbt(self, psbt: str) -> dict[str, object]:
        return dict(self._execute(CoreOperation.FINALIZE_PSBT, [psbt, True]))

    def decode_raw_transaction(self, raw_transaction: str) -> dict[str, object]:
        return dict(
            self._execute(CoreOperation.DECODE_RAW_TRANSACTION, [raw_transaction])
        )

    def test_mempool_accept(self, raw_transaction: str) -> dict[str, object]:
        result = self._execute(
            CoreOperation.TEST_MEMPOOL_ACCEPT,
            [[raw_transaction], "0.00010000"],
        )
        if len(result) != 1 or not isinstance(result[0], dict):
            raise GatewayError("core_protocol_invalid")
        return dict(result[0])

    def send_raw_transaction(self, raw_transaction: str) -> str:
        return str(
            self._execute(
                CoreOperation.SEND_RAW_TRANSACTION,
                [raw_transaction, "0.00010000", "0.00000000"],
            )
        )


__all__ = [
    "CORE_HOST",
    "CORE_PORT",
    "CoreOperation",
    "CoreRpcClient",
    "btc_to_sats",
    "sats_to_btc_string",
    "wallet_endpoint",
]
