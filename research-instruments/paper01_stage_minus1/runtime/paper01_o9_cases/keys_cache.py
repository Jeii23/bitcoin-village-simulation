"""O9 keys, eligibility, and single-flight cache."""
from concurrent.futures import Future
from copy import deepcopy
from threading import Lock

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_live.core_process import LIVE_SETTINGS
from paper01_runtime import eligibility
from paper01_runtime.records import Registry, outpoint

from .harness import require

SELECTION_DOMAIN = b'paper01_o9_cases14_selection_v1\x00'
CONSTRUCTION_DOMAIN = b'paper01_o9_cases14_construction_v1\x00'
UTXO_FIELDS = ('txid', 'vout', 'value_sats', 'script_hex', 'confirmations', 'coinbase',
			   'origin_height', 'safe', 'spendable', 'solvable', 'locked', 'reserved')
OPTION_FIELDS = ('add_inputs', 'minconf', 'maxconf', 'include_unsafe', 'lockUnspents',
				 'fee_rate', 'changePosition', 'replaceable')


def key_payload(state, wallet, setting, params, amount, recipient):
	options = {field: params['options'][field] for field in OPTION_FIELDS}
	options['change_position'] = options.pop('changePosition')
	return dict(chain_tip=state['tip'],
				mempool_state=dict(size=len(state['entries']),
								   entries=sorted(state['entries'], key=lambda r: r['txid'])),
				wallet=dict(name=wallet, utxos=[
					{field: row[field] for field in UTXO_FIELDS}
					for row in sorted(state['coins'].values(), key=outpoint)
					if row['owner'] == wallet and row['gettxout_present']]),
				effective_settings=LIVE_SETTINGS[setting].copy(), funding_options=options,
				intent=dict(recipient_address=recipient, amount_sats=amount),
				mode='automatic' if options['add_inputs'] else 'exact',
				submitted_set=sorted(outpoint(row) for row in params['inputs']))


def keys(payload, change):
	construction = dict(payload, funding_options=dict(payload['funding_options'],
													   change_address=change))
	return (digest(SELECTION_DOMAIN + canon(payload)),
			digest(CONSTRUCTION_DOMAIN + canon(construction)))


def validate_unconfirmed_c10(registry, wallet, declared, submitted, observation, mempool_entry):
	"""Permit live unconfirmed, non-coinbase prevouts only within a C10 topology."""
	record = deepcopy(registry.record)
	submitted_points = {outpoint(row) for row in submitted}
	for coin in record['outpoints']:
		if outpoint(coin) not in submitted_points:
			continue
		if coin['coinbase'] is not False:
			return eligibility.Eligibility('REFUSED', 'not_coinbase')
		if coin['confirmations'] == 0:
			if (mempool_entry is None or coin['txid'] != mempool_entry['txid']
					or mempool_entry['ancestorcount'] != 1 or mempool_entry['descendantcount'] != 1):
				return eligibility.Eligibility('REFUSED', 'confirmations_range')
			# Run the protected checks over a call-local compatibility view.
			coin['confirmations'] = 1
	return eligibility.validate(Registry(record), wallet, declared, submitted, observation)


class SingleFlight:
	def __init__(self, namespace):
		self.namespace = namespace
		self._lock = Lock()
		self._flights = {}

	def quote(self, key, dispatch, *, leader_ready=None, waiter_registered=None):
		with self._lock:
			leader = key not in self._flights
			if leader:
				self._flights[key] = Future()
			retained = self._flights[key]
			if not leader and not retained.done() and waiter_registered is not None:
				waiter_registered.set()
		if leader:
			try:
				if leader_ready is not None:
					leader_ready.set()
					require(waiter_registered.wait(5), 'FLIGHT_WAITER')
				retained.set_result(dispatch())
			except BaseException as exc:
				retained.set_exception(exc)
		return retained.result(timeout=10)

	def accept(self, original_key, current_key):
		with self._lock:
			retained = self._flights.get(original_key)
			require(original_key == current_key and retained is not None and retained.done(),
					'STALE_ACCEPTANCE')
		return retained.result()
