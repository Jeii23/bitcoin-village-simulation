"""Build the preparation transaction and freeze the eight quote registries."""
from paper01_durable import Refused, derive
from paper01_durable.common import is_hash, snapshot
from paper01_durable.seals import p2wpkh
from paper01_runtime import psbt, rpc_contract
from paper01_runtime.envelope import parse_response
from paper01_runtime.inventory import QUOTE_CONTEXTS, wallets
from paper01_runtime.records import Refusal, Registry, sats

from .adapter import SigningAdapter, require_ok, sign
from .boundary import SigningRefusal, checked_credentials, checked_settings, identity_gate

PREP = 'preparation'
GENESIS = '0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206'
COINBASE_SATS = 5_000_000_000
WALLET_FLAGS = dict(descriptors=True, private_keys_enabled=True,
                    avoid_reuse=False, external_signer=False)
INTENTS = {
    'S1': (('I1', 'I1', 10000, 0),),
    'S2': (('I2', 'I2', 10000, 1),),
    'S3': (('I3-below', 'I3_BELOW', 12880, 0), ('I3-at', 'I3_AT', 12879, 1),
           ('I3-above', 'I3_ABOVE', 12878, 0)),
    'S4': (('I4', 'I4', 25013, 1),),
}
OUTPUTS = tuple(next(iter(row.items())) for row in rpc_contract.method('createpsbt').template['outputs'])


def address_specs():
    yield 'technical', 'TECH_MINE', 'technical'
    yield 'technical', 'TECHNICAL_CHANGE', 'technical'
    for intents in INTENTS.values():
        for _, label, _, _ in intents:
            yield 'technical', 'RECIP_' + label, 'recipient'
    for wallet, intents in INTENTS.items():
        for label, _ in OUTPUTS:
            if label.startswith(wallet + '_'):
                yield wallet, label, 'state_receipt'
        for _, label, _, _ in intents:
            yield wallet, wallet + '_' + label + '_CHG', 'change'


def require(condition):
    if not condition:
        raise SigningRefusal('STATE')


class PreparationRunner:
    def __init__(self, ledger, transport, credentials, settings, attest):
        self.ledger = ledger
        self.settings = checked_settings(settings)
        if not callable(attest) or not callable(getattr(transport, 'send', None)):
            raise SigningRefusal('CONFIG')
        self.attest = attest
        self.registry = dict(context=PREP, outpoints=[], addresses=[], history=[],
                             tip=dict(height=0, hash=GENESIS), mining_counts=[101, 1])
        self.adapter = SigningAdapter(ledger, transport, checked_credentials(credentials),
                                      Registry(self.registry))
        self.prep_ready_seq = None
        self.accounted_preparation_reads = []

    def recheck(self, gate_key=PREP):
        if gate_key != PREP:
            raise SigningRefusal('CONFIG')
        return identity_gate(self.ledger.recheck, self.attest, PREP, 0)

    def _request(self, kind, method, wallet=None, **slots):
        seq, raw = self.adapter.request(kind, method, wallet, **slots)
        require_ok(self.ledger, seq)
        return seq, raw

    def _mutate(self, method, wallet=None, **slots):
        seq, raw = self._request('mutation', method, wallet, **slots)
        return seq, parse_response(raw, seq)['result']

    def _inspect(self, method, wallet=None, **slots):
        seq, raw = self._request('read', method, wallet, **slots)
        if method == 'getblock':
            value = parse_response(raw, seq)['result']
        else:
            value = derive.projection(method, raw, seq)
        self.accounted_preparation_reads.append(seq)
        return value

    def _ready(self):
        reads = []
        for method in derive.READY_METHODS[:6]:
            slots = {'height': 0} if method == 'getblockhash' else {}
            seq, raw = self._request('read', method, **slots)
            value = derive.projection(method, raw, seq)
            if method == 'getblockchaininfo':
                value['initialblockdownload'] = False  # Fresh regtest may be in IBD.
            if method == 'listwallets':
                require(value == [])
            else:
                identity = {'expected_identity': {'genesis_hash': GENESIS}}
                require(derive.readiness_one(method, value, self.registry, identity, PREP, slots) is None)
            reads.append(seq)
        self.prep_ready_seq = self.ledger.gate_ready(PREP, reads, None)

    def _issue_addresses(self):
        addresses = {}
        seen_addresses, seen_scripts = set(), set()
        for wallet, label, purpose in address_specs():
            row = dict(issuance_id=label)
            self.registry['addresses'].append(row)
            _, addr = self._mutate('getnewaddress', wallet, label=label)
            require(addr not in seen_addresses)
            row.update(address=addr, owner=wallet, purpose=purpose)
            info = self._inspect('getaddressinfo', wallet, address=addr)
            script = info['scriptPubKey']
            require(info['address'] == addr and info['ismine'] and info['solvable']
                    and not info['iswatchonly'] and p2wpkh(script) and script not in seen_scripts)
            row['script_hex'] = script
            addresses[label] = row
            seen_addresses.add(addr)
            seen_scripts.add(script)
        return addresses

    def _mine(self, blocks, address):
        _, hashes = self._mutate('generatetoaddress', 'technical', nblocks=blocks, address=address)
        require(len(hashes) == blocks and len(set(hashes)) == blocks)
        return hashes[0]

    def _block(self, height, blockhash):
        self.registry['tip'] = dict(height=height, hash=blockhash)
        require(self._inspect('getblockhash', height=height) == blockhash)
        return self._inspect('getblock', blockhash=blockhash)

    def _prepare_transaction(self, addresses, coinbase):
        ledger = self.ledger
        self.registry['outpoints'].append(dict(txid=coinbase, vout=0, coinbase=True))
        txout = self._inspect('gettxout', txid=coinbase, n=0)
        require(txout is not None and txout['confirmations'] >= 100
                and txout['value'] == COINBASE_SATS
                and txout['script_hex'] == addresses['TECH_MINE']['script_hex'])
        seq, result = self._mutate('createpsbt')
        norm = psbt.normalize(result)
        ledger.seal('preparation_psbt', PREP, dict(normalized_psbt_sha256=norm.normalized_psbt_sha256))
        ledger.seal('preparation_manifest', PREP, dict(
            coinbase_txid=coinbase, coinbase_vout=0, coinbase_value_sats=COINBASE_SATS,
            expected_fee_sats=1000, output_scripts=[addresses[label]['script_hex'] for label, _ in OUTPUTS],
            createpsbt_attempt=seq, normalized_psbt_b64=norm.psbt_b64,
            normalized_psbt_sha256=norm.normalized_psbt_sha256))
        calls = sign(ledger, self.adapter, PREP, norm.normalized_psbt_sha256, 'technical')
        require_ok(ledger, calls[-1])
        require(ledger.slot_state(PREP)['status'] == 'SIGNED')
        rawtx = ledger.signing_params_of(calls[2])['hexstring']
        _, txid = self._mutate('sendrawtransaction', rawtx=rawtx)
        return txid

    def _run(self):
        ledger = self.ledger
        ledger.seal('preparation_config', PREP, dict(effective_settings=self.settings[PREP]))
        identity_gate(ledger.gate_restore, self.attest, PREP, 0)
        self._ready()
        for wallet in wallets(PREP):
            _, result = self._mutate('createwallet', wallet_name=wallet)
            require(result['name'] == wallet)
        addresses = self._issue_addresses()
        mine_to = addresses['TECH_MINE']['address']
        first = self._block(1, self._mine(101, mine_to))
        transactions = derive.fields(first, {'tx': list})['tx']
        require(transactions)
        coinbase = derive.fields(transactions[0], {'txid': str})['txid']
        require(is_hash(coinbase))
        txid = self._prepare_transaction(addresses, coinbase)
        tip_hash = self._mine(1, mine_to)
        history = dict(txid=txid, blockhash=tip_hash, height=102)
        self.registry['history'] = [history]
        block = derive.fields(self._block(102, tip_hash), {'tx': list, 'time': int})
        tip_time = block['time']
        positions = [index for index, row in enumerate(block['tx'])
                     if derive.fields(row, {'txid': str})['txid'] == txid]
        require(tip_time >= 1 and len(positions) == 1 and positions[0] > 0)
        history['position'] = positions[0]
        confirmed = self._inspect('getrawtransaction', txid=txid, blockhash=tip_hash)
        require(confirmed['txid'] == txid and confirmed['blockhash'] == tip_hash
                and confirmed['confirmations'] >= 1)
        registries = self._freeze(addresses, history, tip_time)
        for wallet in wallets(PREP):
            self._mutate('unloadwallet', wallet_name=wallet)
        ledger.gate_done(PREP, None)
        return dict(context_registries=registries,
                    accounted_preparation_reads=list(self.accounted_preparation_reads))

    def run(self):
        try:
            return self._run()
        except (Refusal, Refused) as error:
            if isinstance(error, Refused) and error.code != 'PROJECTION':
                raise
            raise SigningRefusal('STATE') from None

    def _freeze(self, addresses, history, tip_time):
        registries = {}
        for context in QUOTE_CONTEXTS:
            wallet, setting = context.split('-')
            scoped = [row for row in addresses.values() if row['owner'] == wallet]
            intents = []
            for intent, label, amount, position in INTENTS[wallet]:
                recipient = dict(addresses['RECIP_' + label], owner='external')
                scoped.append(recipient)
                change = addresses[wallet + '_' + label + '_CHG']['address']
                intents.append(dict(intent_id=intent, recipient_address=recipient['address'],
                                    amount_sats=amount, change_address=change, change_position=position))
            coins = [
                dict(logical='u' + label.split('_A')[1], txid=history['txid'], vout=index,
                     value_sats=sats(amount), script_hex=addresses[label]['script_hex'],
                     confirmations=1, coinbase=False, origin_height=102,
                     locked=False, reserved=False, safe=True, solvable=True)
                for index, (label, amount) in enumerate(OUTPUTS) if label.startswith(wallet + '_')
            ]
            registry = dict(context=context, addresses=scoped, outpoints=coins, intents=intents,
                            tip=self.registry['tip'], history=[history], wallet_flags=WALLET_FLAGS,
                            mempool_size=0, effective_settings=self.settings[setting])
            registries[context] = snapshot(dict(registry=registry, tip_time=tip_time))
        return registries
