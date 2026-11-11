"""C1: closed contexts, roles and wallets."""
from .records import Refusal

QUOTE_CONTEXTS = ('S1-c10', 'S1-c1', 'S2-c10', 'S2-c1', 'S3-c10', 'S3-c1', 'S4-c10', 'S4-c1')
CONTEXTS = ('preparation',) + QUOTE_CONTEXTS + ('validation',)


def roles(context):
    if context not in CONTEXTS:
        raise Refusal('context')
    return ('PREP', 'LIFE') if context == 'preparation' else (('VALID', 'LIFE') if context == 'validation' else ('QUOTE', 'LIFE'))


def wallets(context, proposal_ref=None):
    roles(context)
    if context == 'preparation':
        return ('technical', 'S1', 'S2', 'S3', 'S4')
    if context == 'validation':
        from .catalogue import slot_for
        return (slot_for(proposal_ref).wallet,)
    return (context.split('-')[0],)


def check_wallet(context, wallet, proposal_ref=None):
    if wallet not in wallets(context, proposal_ref):
        raise Refusal('wallet')
    return wallet
