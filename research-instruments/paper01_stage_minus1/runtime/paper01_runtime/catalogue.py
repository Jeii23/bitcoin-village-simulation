"""C8: finite prospective identities and exact retained-D bindings."""
from dataclasses import dataclass
from .inventory import QUOTE_CONTEXTS
from .records import Refusal, outpoint, required

ALL_S4 = ('u01', 'u02', 'u03', 'u04', 'u05', 'u06', 'u07', 'u08', 'u09', 'u10', 'u11', 'u12', 'u13', 'u14', 'u15', 'u16')


@dataclass(frozen=True)
class Template:
    state: str
    setting: str
    intent: str
    mode: str
    submitted_set: object

    @property
    def context(self):
        return self.state + '-' + self.setting

    @property
    def selection_identity(self):
        return self.context, self.intent


def templates():
    result = []
    for context in QUOTE_CONTEXTS:
        state, setting = context.split('-')
        intents = {'S1': ('I1',), 'S2': ('I2',), 'S3': ('I3-below', 'I3-at', 'I3-above'), 'S4': ('I4',)}[state]
        for identity in intents:
            result.append(Template(state, setting, identity, 'automatic', None))
            if state == 'S4':
                result.append(Template(state, setting, identity, 'exact', ALL_S4))
            result.append(Template(state, setting, identity, 'exact', 'X_D'))
            if state == 'S4':
                result.append(Template(state, setting, identity, 'exact', ('u01',)))
    return tuple(result)


def exact_d(context, identity):
    found = [t for t in templates() if t.context == context and t.intent == identity and t.submitted_set == 'X_D']
    if len(found) != 1:
        raise Refusal('catalogue')
    return found[0]


@dataclass(frozen=True)
class DOutcome:
    selection_key: str
    mode: str
    validated: bool
    selected_set: object


@dataclass(frozen=True)
class Binding:
    status: str
    template: object = None


def bind_exact_d(template, d_outcome, registry):
    from .keys import selection_key as derive_selection_key
    selection_key = derive_selection_key(registry, template)
    if template not in templates() or template.submitted_set != 'X_D':
        raise Refusal('catalogue')
    if d_outcome.mode != 'automatic' or not d_outcome.validated or d_outcome.selected_set is None or d_outcome.selection_key != selection_key:
        return Binding('INCOMPLETE')
    selected = logical_set(d_outcome.selected_set)
    known = {'S1': ('u1', 'u2', 'u3', 'u4'), 'S2': ('u1',), 'S3': ('u1',), 'S4': ALL_S4}[template.state]
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= set(known):
        raise Refusal('catalogue')
    registered = {required(c, 'logical'): outpoint(c) for c in required(registry.record, 'outpoints')}
    if any(name not in registered for name in selected):
        raise Refusal('catalogue')
    bound = Template(template.state, template.setting, template.intent, 'exact', selected)
    if template.state == 'S4' and selected == ALL_S4:
        return Binding('BOUND_SAME_AS_X_ALL', bound)
    return Binding('BOUND', bound)


def materialized(bound_pairs):
    """Replace resolved references, coalescing equal exact identities."""
    result = []
    for template in templates():
        replacements = [b.template for t, b in bound_pairs if t == template and b.template is not None]
        item = replacements[0] if replacements else template
        if item not in result:
            result.append(item)
    return tuple(result)


def check_set(context, identity, submitted, bound_pairs=()):
    selected = logical_set(submitted)
    for template in materialized(bound_pairs):
        if template.context == context and template.intent == identity and template.mode == 'exact' and template.submitted_set == selected:
            return template
    raise Refusal('catalogue')


@dataclass(frozen=True)
class Slot:
    name: str
    wallet: str


def slot_for(proposal_ref):
    if proposal_ref == {'kind': 'preparation'}:
        return Slot('preparation', 'technical')
    if proposal_ref == {'context': 'S1-c1', 'intent': 'I1', 'mode': 'automatic'}:
        return Slot('S1-c1 D no-change', 'S1')
    if proposal_ref == {'context': 'S3-c10', 'intent': 'I3-at', 'mode': 'automatic'}:
        return Slot('S3-c10 I3-at D', 'S3')
    if proposal_ref == {'context': 'S4-c1', 'intent': 'I4', 'mode': 'exact', 'set': list(ALL_S4)}:
        return Slot('S4-c1 X_all', 'S4')
    raise Refusal('signing_slot')


def logical_set(submitted):
    if type(submitted) not in (tuple, list) or any(type(name) is not str for name in submitted):
        raise Refusal('catalogue')
    return tuple(sorted(submitted))


def check_identity(template):
    if template in templates():
        return template
    if type(template) is not Template or template.mode != 'exact':
        raise Refusal('catalogue')
    reference = exact_d(template.context, template.intent)
    selected = logical_set(template.submitted_set)
    known = {'S1': ('u1', 'u2', 'u3', 'u4'), 'S2': ('u1',), 'S3': ('u1',), 'S4': ALL_S4}[reference.state]
    if selected != template.submitted_set or not selected or len(set(selected)) != len(selected) or not set(selected) <= set(known):
        raise Refusal('catalogue')
    return template
