"""Deterministic Core-shaped RPC simulation with independent disposable clones."""
import base64
from dataclasses import dataclass, field
from decimal import Decimal
from hashlib import new, sha256
import json
from threading import Barrier, Lock

from paper01_durable import derive
from paper01_durable.common import ATTESTATION_TAG, enc
from paper01_durable.seals import SLOT_REFS, SLOTS
from paper01_runtime import psbt, rpc_contract
from paper01_runtime.catalogue import slot_for
from paper01_runtime.records import btc, sats
from paper01_signing import TransportError

GENESIS = '0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206'
EXE = '96' * 32
ENDPOINT = '127.0.0.1:19443'
TIP_TIME = 1_793_999_400
FLAGS = dict(descriptors=True, private_keys_enabled=True, avoid_reuse=False, external_signer=False)
WALLETS = ('technical', 'S1', 'S2', 'S3', 'S4')

# Public test keys, used only for mock regtest outputs and deterministic BIP143 signatures.
FIELD = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
ORDER = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
G = (0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798,
     0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8)


def add(p, q):
    if p is None or q is None:
        return p if q is None else q
    x, y = p
    u, v = q
    if x == u and y != v:
        return None
    slope = (3 * x * x * pow(2 * y, -1, FIELD) if p == q
             else (v - y) * pow((u - x) % FIELD, -1, FIELD)) % FIELD
    result_x = (slope * slope - x - u) % FIELD
    return result_x, (slope * (x - result_x) - y) % FIELD


def multiply(n):
    result, point = None, G
    while n:
        if n & 1:
            result = add(result, point)
        n >>= 1
        point = add(point, point)
    return result


def hash256(raw):
    return sha256(sha256(raw).digest()).digest()


def le(value, size=4):
    return value.to_bytes(size, 'little')


def sign_digest(digest, key):
    counter = 0
    while True:
        nonce = 1 + int.from_bytes(sha256(digest + le(key) + le(counter)).digest(), 'big') % (ORDER - 1)
        r = multiply(nonce)[0] % ORDER
        s = (int.from_bytes(digest, 'big') + key * r) * pow(nonce, -1, ORDER) % ORDER
        s = min(s, ORDER - s)
        if 2**248 <= r < 2**255 and 2**248 <= s <= ORDER // 2:
            return bytes.fromhex('30440220') + r.to_bytes(32, 'big') + b'\x02\x20' + s.to_bytes(32, 'big') + b'\x01'
        counter += 1


def bech32(program):
    hrp = 'bcrt'
    data = [0] + [(int.from_bytes(program, 'big') >> shift) & 31 for shift in range(155, -1, -5)]
    expanded = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    check = 1
    for value in expanded + data + [0] * 6:
        top, check = check >> 25, ((check & 0x1ffffff) << 5) ^ value
        for i, generator in enumerate((0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3)):
            if (top >> i) & 1:
                check ^= generator
    check ^= 1
    alphabet = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'
    return hrp + '1' + ''.join(alphabet[v] for v in data + [(check >> shift) & 31 for shift in range(25, -1, -5)])


@dataclass(frozen=True)
class Address:
    wallet: str
    label: str
    key: int
    pubkey: bytes
    script: str

    @classmethod
    def issue(cls, wallet, label, key):
        x, y = multiply(key)
        pubkey = bytes([2 + y % 2]) + x.to_bytes(32, 'big')
        program = new('ripemd160', sha256(pubkey).digest()).digest()
        return bech32(program), cls(wallet, label, key, pubkey, '0014' + program.hex())


def psbt_text(tx, maps=None):
    if maps is None:
        maps = [()] * len(tx.inputs)
    entries = [((b'\x00', psbt.encode_tx(tx)),), *maps, *[()] * len(tx.outputs)]
    return base64.b64encode(b'psbt\xff' + b''.join(psbt.encode_map(m) for m in entries)).decode()


def json_number(satoshis):
    return Decimal(btc(satoshis))


def rpc(seq, value=None, *, error=None):
    # Decimal amounts must be numeric JSON tokens with the exact eight-place spelling.
    numbers = {}

    def replace(amount):
        assert isinstance(amount, Decimal) and amount.as_tuple().exponent == -8
        token = f'__decimal_{len(numbers)}__'
        numbers[json.dumps(token)] = str(amount.quantize(Decimal('0.00000001')))
        return token

    body = dict(jsonrpc='2.0', id=seq, result=value)
    if error is not None:
        body['error'] = error
    text = json.dumps(body, separators=(',', ':'), default=replace)
    for token, amount in numbers.items():
        text = text.replace(token, amount)
    return text.encode()


def hint(label):
    return sha256(label.encode()).hexdigest()


@dataclass
class Clone:
    height: int
    tip_hash: str
    loaded: list
    wallets: tuple
    signed_psbts: dict = field(default_factory=dict)
    witnesses: dict = field(default_factory=dict)


@dataclass
class Witness:
    tx: psbt.Transaction
    stacks: list
    fee: int

    def __post_init__(self):
        stripped = psbt.encode_tx(self.tx)
        stack_bytes = b''.join(b'\x02' + psbt.blob(sig) + psbt.blob(key) for sig, key in self.stacks)
        self.raw = stripped[:4] + b'\x00\x01' + stripped[4:-4] + stack_bytes + stripped[-4:]
        self.txid = hash256(stripped)[::-1].hex()
        self.wtxid = hash256(self.raw)[::-1].hex()
        self.weight = 3 * len(stripped) + len(self.raw)
        self.vsize = (self.weight + 3) // 4

    def decoded(self):
        tx = self.tx
        inputs = [dict(txid=row.txid, vout=row.vout, sequence=row.sequence,
                       txinwitness=[part.hex() for part in stack])
                  for row, stack in zip(tx.inputs, self.stacks)]
        outputs = [dict(n=index, value=json_number(row.value_sats), scriptPubKey=dict(hex=row.script_hex))
                   for index, row in enumerate(tx.outputs)]
        return dict(txid=self.txid, hash=self.wtxid, weight=self.weight, vsize=self.vsize,
                    size=len(self.raw), version=tx.version, locktime=tx.locktime, vin=inputs, vout=outputs)

    def policy(self, allowed=True):
        return [dict(txid=self.txid, wtxid=self.wtxid, vsize=self.vsize,
                     allowed=allowed, fees=dict(base=json_number(self.fee)))]


class CoreMock:
    def __init__(self, credentials, settings):
        self.credentials = credentials
        self.settings = settings
        self.prep = Clone(0, GENESIS, [], WALLETS)
        self.quotes = {}
        self.validations = {}
        self.quote_pairs = {}
        self.active_slot = None
        self.issued = {}
        self.output_addresses = {}
        self.coinbase_txid = hint('block-one-coinbase')
        self.blocks = [GENESIS]
        self.broadcast = None
        self.utxos = {}
        self.calls = {}
        self.error = None
        self.sabotage = None
        self._lock = Lock()

    def prepare_quote(self, context):
        assert self.prep.height == 102 and self.prep.loaded == [] and context not in self.quotes
        wallet = context.split('-')[0]
        self.quotes[context] = Clone(102, self.blocks[102], [wallet], (wallet,))
        if wallet == 'S4':
            self.quote_pairs[context] = Barrier(2)

    def prepare_clone(self, slot):
        assert self.prep.height == 102 and not self.prep.loaded and slot not in self.validations
        wallet = slot_for(SLOT_REFS[SLOTS.index(slot)]).wallet
        self.validations[slot] = Clone(102, self.blocks[102], [], (wallet,))
        self.active_slot = slot

    def attest(self, gate, generation, pid=None):
        context, setting = gate, gate.split('-')[-1]
        if gate in SLOTS[1:]:
            context = 'validation'
            setting = SLOT_REFS[SLOTS.index(gate)]['context'].split('-')[-1]
        return enc(ATTESTATION_TAG, dict(context=context, generation=generation,
            executable_sha256=EXE, pid=pid if pid is not None else 20 + generation,
            pid_start_ticks=2, pid_ns_inode=3, net_ns_inode=4, endpoint=ENDPOINT,
            socket_owner_uid=1000, datadir_lock_inode=4, settings_sha256=derive.settings_digest(
                dict(effective_settings=self.settings[setting])), startup_ns=10, client_count=1))

    def send(self, context, role, route, body, credential_ref):
        request = json.loads(body)
        seq, method, params = (request[k] for k in ('id', 'method', 'params'))
        meta = rpc_contract.method(method)
        assert role in meta.roles and credential_ref == self.credentials[context]
        assert body == derive.canon(request) and request['jsonrpc'] == '2.0'
        if (context in self.quote_pairs and method == 'walletcreatefundedpsbt'
                and (params['options']['add_inputs'] or len(params['inputs']) == 16)):
            self.quote_pairs[context].wait(timeout=5)
        with self._lock:
            assert seq not in self.calls
            self.calls[seq] = (context, role, route, method, params)
            if role == 'PREP':
                assert context == 'preparation'
                clone = self.prep
            elif role == 'QUOTE':
                clone = self.quotes[context]
            else:
                assert role == 'VALID' and context == 'validation'
                clone = self.validations[self.active_slot]
            wallet = None
            if meta.route_kind == 'wallet':
                assert route.startswith('/wallet/')
                wallet = route.split('/')[-1]
                assert wallet in clone.loaded
            else:
                assert route == '/'
            if self.error and self.error(context, method):
                raise TransportError('timeout')
            if method == 'walletcreatefundedpsbt':
                result = self._fund(context, wallet, params)
                if result is None:
                    return rpc(seq, error=dict(code=-4, message='Insufficient funds'))
            else:
                result = self._answer(clone, wallet, method, params)
            if self.sabotage:
                result = self.sabotage(context, method, result)
            return rpc(seq, result)

    def _answer(self, clone, wallet, method, p):
        tip = dict(hash=clone.tip_hash, height=clone.height)
        if method == 'getnetworkinfo':
            return dict(version=300300, networkactive=False, connections=0)
        if method == 'getblockchaininfo':
            return dict(chain='regtest', blocks=clone.height, headers=clone.height,
                        bestblockhash=clone.tip_hash, initialblockdownload=clone.height == 0)
        if method == 'getblockhash':
            assert 0 <= p['height'] <= clone.height
            return self.blocks[p['height']]
        if method == 'getindexinfo':
            return dict(txindex=dict(synced=True, best_block_height=clone.height))
        if method == 'getmempoolinfo':
            return dict(loaded=True, size=0)
        if method == 'listwallets':
            return clone.loaded
        if method in ('createwallet', 'loadwallet'):
            name = p.get('wallet_name', p.get('filename'))
            assert name in clone.wallets and name not in clone.loaded
            clone.loaded.append(name)
            return dict(name=name)
        if method == 'unloadwallet':
            clone.loaded.remove(p['wallet_name'])
            return None
        if method == 'getwalletinfo':
            return dict(FLAGS, lastprocessedblock=tip)
        if method == 'getnewaddress':
            address, record = Address.issue(wallet, p['label'], len(self.issued) + 1)
            assert address not in self.issued
            self.issued[address] = record
            return address
        if method == 'getaddressinfo':
            address = p['address']
            record = self.issued[address]
            assert record.wallet == wallet
            return dict(address=address, scriptPubKey=record.script, ismine=True,
                        solvable=True, iswatchonly=False)
        if method == 'generatetoaddress':
            return self._mine(p)
        if method == 'getblock':
            assert p['verbosity'] == 2
            height = self.blocks.index(p['blockhash'])
            assert height <= clone.height
            txids = [self.coinbase_txid] if height == 1 else [hint('block-102-coinbase'), self.broadcast.txid]
            return dict(time=TIP_TIME - (102 - height) * 60, tx=[dict(txid=t) for t in txids])
        if method == 'getrawtransaction':
            assert p == dict(txid=self.broadcast.txid, blockhash=self.blocks[102], verbosity=2)
            return dict(txid=self.broadcast.txid, blockhash=self.blocks[102], confirmations=1)
        if method == 'gettxout':
            record, value = self.utxos[p['txid'], p['n']]
            return dict(confirmations=101 if p['txid'] == self.coinbase_txid else 1,
                        value=json_number(value), scriptPubKey=dict(hex=record.script))
        if method == 'listlockunspent':
            return []
        if method == 'listunspent':
            return [dict(txid=txid, vout=vout, scriptPubKey=record.script, confirmations=1,
                         amount=json_number(value), safe=True, solvable=True)
                    for (txid, vout), (record, value) in self._coins(wallet)]
        if method == 'createpsbt':
            assert p['inputs'] == [dict(txid=self.coinbase_txid, vout=0, sequence=4294967294)]
            outputs = tuple(next(iter(row.items())) for row in p['outputs'])
            self.output_addresses = {self.issued[addr].script: self.issued[addr] for addr, _ in outputs}
            return psbt_text(self._tx([(self.coinbase_txid, 0)], outputs))
        if method == 'walletprocesspsbt':
            return self._sign(clone, wallet, p['psbt'])
        if method == 'finalizepsbt':
            witness = clone.signed_psbts[p['psbt']]
            return dict(hex=witness.raw.hex(), complete=True)
        if method == 'decoderawtransaction':
            return clone.witnesses[p['hexstring']].decoded()
        if method == 'testmempoolaccept':
            return clone.witnesses[p['rawtxs'][0]].policy()
        if method == 'sendrawtransaction':
            assert clone is self.prep and self.broadcast is None
            self.broadcast = clone.witnesses[p['hexstring']]
            return self.broadcast.txid
        raise AssertionError(method)

    def _mine(self, p):
        count = p['nblocks']
        assert self.issued[p['address']].label == 'TECH_MINE'
        if self.prep.height == 0:
            assert count == 101 and self.broadcast is None
            self.utxos[self.coinbase_txid, 0] = (self.issued[p['address']], 5_000_000_000)
        else:
            assert self.prep.height == 101 and count == 1 and self.broadcast is not None
            del self.utxos[self.coinbase_txid, 0]
            for i, output in enumerate(self.broadcast.tx.outputs):
                self.utxos[self.broadcast.txid, i] = (self.output_addresses[output.script_hex], output.value_sats)
        hashes = [hint(f'block-{self.prep.height + i}') for i in range(1, count + 1)]
        self.blocks.extend(hashes)
        self.prep.height += count
        self.prep.tip_hash = hashes[-1]
        return hashes

    def _coins(self, wallet):
        return [(key, coin) for key, coin in sorted(self.utxos.items()) if coin[0].wallet == wallet]

    def _tx(self, inputs, outputs):
        return psbt.Transaction(2, tuple(psbt.Input(txid, vout, 4294967294) for txid, vout in inputs),
                                tuple(psbt.Output(sats(value), self.issued[addr].script)
                                      for addr, value in outputs), 0)

    def _fund(self, context, wallet, p):
        recipient, amount = next(iter(p['outputs'][0].items()))
        label = self.issued[recipient].label
        options = p['options']
        coins = self._coins(wallet)
        if options['add_inputs']:
            if wallet == 'S1':
                coins = coins[:1] if context.endswith('-c1') else coins[1:]
            selected = [key for key, _ in coins]
        else:
            selected = [(row['txid'], row['vout']) for row in p['inputs']]
            assert set(selected) <= {key for key, _ in coins}
        value = sum(self.utxos[k][1] for k in selected)
        if value < sats(amount):
            assert wallet == 'S4' and len(selected) == 1 and not options['add_inputs']
            return None
        fee, change = {
            'RECIP_I1': (110 if context.endswith('-c1') else 350, None),
            'RECIP_I2': (150, None), 'RECIP_I3_BELOW': (1120, None),
            'RECIP_I3_AT': (141, 980), 'RECIP_I3_ABOVE': (141, 981),
            'RECIP_I4': (1157, 5830),
        }[label]
        outputs, pos = [(recipient, amount)], -1
        if change is not None:
            pos = options['changePosition']
            outputs.insert(pos, (options['changeAddress'], btc(change)))
        assert value == sum(sats(amount) for _, amount in outputs) + fee
        return dict(psbt=psbt_text(self._tx(selected, outputs)), fee=json_number(fee), changepos=pos)

    def _sign(self, clone, wallet, encoded):
        tx = psbt.normalize(encoded).parsed.tx
        prevouts = [bytes.fromhex(row.txid)[::-1] + le(row.vout) for row in tx.inputs]
        sequences = [le(row.sequence) for row in tx.inputs]
        serialized_outputs = [le(row.value_sats, 8) + psbt.blob(bytes.fromhex(row.script_hex))
                              for row in tx.outputs]
        head = le(tx.version) + hash256(b''.join(prevouts)) + hash256(b''.join(sequences))
        tail = hash256(b''.join(serialized_outputs)) + le(tx.locktime) + le(1)
        total, maps, stacks = 0, [], []
        for i, row in enumerate(tx.inputs):
            address, value = self.utxos[row.txid, row.vout]
            assert address.wallet == wallet
            script_code = bytes.fromhex('76a914' + address.script[4:] + '88ac')
            preimage = head + prevouts[i] + psbt.blob(script_code) + le(value, 8) + sequences[i] + tail
            sig = sign_digest(hash256(preimage), address.key)
            spent = le(value, 8) + psbt.blob(bytes.fromhex(address.script))
            maps.append(((b'\x01', spent), (b'\x02' + address.pubkey, sig)))
            stacks.append((sig, address.pubkey))
            total += value
        signed = psbt_text(tx, maps)
        witness = Witness(tx, stacks, total - sum(row.value_sats for row in tx.outputs))
        clone.signed_psbts[signed] = witness
        clone.witnesses[witness.raw.hex()] = witness
        return dict(psbt=signed, complete=False)
