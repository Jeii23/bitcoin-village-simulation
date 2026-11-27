"""Prospective logical recipes, independent of Core draws and evaluator ownership."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Recipe:
    amount: int
    seen: bool
    live: tuple
    cospends: tuple
    prior: tuple
    own_change: tuple | None
    cohort: tuple
    h_components: tuple
    p_components: tuple
    prospective: tuple
    split: str = 'development'

    def receipts(self):
        """(coin label, address, sats, provisional tag, height); own change excluded."""
        spent = {label for group in self.cospends for label in group}
        if self.own_change:
            spent.add(self.own_change[0])
        return tuple((f'old_{a}', a, v, None, 103) for a, v in self.prior) + tuple(
            (f'live_{i}', a, v, tag, 105 if a in spent else 103)
            for i, (a, v, tag) in enumerate(self.live)
            if not self.own_change or a != self.own_change[1]
        )


def recipe(amount, seen, live, h, *, prior=(), own_change=None, p=None,
           prospective=(1, 1, 'positive_feasible'), cospends=None):
    tags = tuple((a, v, f'rcpt_{tag}' if tag else None) for a, v, tag in live)
    if cospends is None:
        cospends = tuple(group for group in h if len(group) > 1)
    return Recipe(amount, seen, tags, cospends, prior, own_change,
                  tuple(sorted({a for group in h for a in group})),
                  h, p or h, prospective)


DEVELOPMENT_BANK_SPEC = {
    'DEV-01': recipe(10000, False, (('a1', 10110, 1),), (('a1',),),
                     prospective=(1, 1, 'no_opportunity_feasible')),
    'DEV-02': recipe(10000, False, (('a1', 15000, 1), ('a2', 6500, 2), ('a3', 6200, 2)),
                     (('a1',), ('a2', 'a3')), prior=(('a2', 10000), ('a3', 10000))),
    'DEV-03': recipe(10000, True, (('a1', 14000, 1), ('a2', 3450, 2),
                                  ('a3', 3450, 3), ('a4', 3450, 4)),
                     (('a1',), ('a2',), ('a3',), ('a4',))),
    'DEV-04': recipe(12000, True, (('a1', 7000, 1), ('a_chg', 6800, None),
                                  ('b1', 7000, 2), ('b2', 6800, 2), ('u1', 6500, None)),
                     (('a1',), ('a_chg',), ('b1', 'b2'), ('u1',)),
                     prior=(('a1', 10000), ('b1', 10000), ('b2', 10000)),
                     own_change=('a1', 'a_chg', 3000),
                     p=(('a1', 'a_chg'), ('b1', 'b2'), ('u1',))),
    'DEV-05': recipe(12000, False, (('a1', 6100, 1), ('a1', 6100, 1), ('b1', 12110, 2),
                                   ('b2', 5000, 2), ('c1', 8000, 3), ('c2', 7000, 3)),
                     (('a1',), ('b1', 'b2'), ('c1', 'c2')),
                     prior=(('b1', 10000), ('b2', 10000), ('c1', 10000), ('c2', 10000))),
    'DEV-06': recipe(16500, True, (('a1', 18000, 1), ('a2', 4000, 1), ('b1', 7000, 2),
                                  ('b2', 7000, 2), ('c1', 6000, 3), ('c2', 6000, 3),
                                  ('d1', 5000, 4), ('d2', 5000, 4)),
                     (('a1', 'a2'), ('b1', 'b2'), ('c1', 'c2'), ('d1', 'd2')),
                     prior=(('a1', 10000), ('a2', 10000), ('b1', 10000), ('b2', 10000),
                            ('c1', 10000), ('c2', 10000), ('d1', 10000), ('d2', 10000))),
    'DEV-07': recipe(20000, True, (('a1', 6000, 1), ('a2', 5000, 1), ('b1', 5800, 2),
                                  ('b2', 5200, 2), ('c1', 5500, 3), ('c2', 4500, 3),
                                  ('d1', 5000, 4), ('d2', 4000, 4), ('e1', 4500, 5),
                                  ('e2', 3500, 5)),
                     (('a1', 'a2'), ('b1', 'b2'), ('c1', 'c2'), ('d1', 'd2'), ('e1', 'e2')),
                     prior=(('a1', 10000), ('a2', 10000), ('b1', 10000), ('b2', 10000),
                            ('c1', 10000), ('c2', 10000), ('d1', 10000), ('d2', 10000),
                            ('e1', 10000), ('e2', 10000)),
                     prospective=(2, 2, 'stressed_multi_component')),
    # The contract's explicit three-address co-spend alternative preserves the L4 tie test.
    'DEV-08': recipe(21500, False, (('a1', 9000, 1), ('a2', 9000, 1), ('a3', 8000, 1),
                                   ('b1', 11000, 2), ('b2', 7000, 2), ('b3', 6000, 2),
                                   ('c1', 6500, 3), ('c2', 6000, 3), ('c3', 5500, 3),
                                   ('d1', 5000, 4), ('d2', 4500, 4), ('d3', 4000, 4)),
                     (('a1', 'a2', 'a3'), ('b1', 'b2', 'b3'), ('c1', 'c2', 'c3'),
                      ('d1', 'd2', 'd3')),
                     prior=(('a1', 10000), ('a2', 10000), ('a3', 10000), ('b1', 10000),
                            ('b2', 10000), ('b3', 10000), ('c1', 10000), ('c2', 10000),
                            ('c3', 10000), ('d1', 10000), ('d2', 10000), ('d3', 10000))),
    'DEV-09': recipe(24000, True, (('a1', 8500, 1), ('a2', 8500, 1), ('a3', 7000, 1),
                                  ('a4', 6000, 1), ('b1', 9000, 2), ('b2', 8000, 2),
                                  ('b3', 7500, 3), ('b4', 5500, 3), ('c1', 6500, 4),
                                  ('c2', 6500, 4), ('c3', 6500, 4), ('c4', 6500, 4),
                                  ('d1', 5000, 5), ('d2', 5000, 5), ('d3', 5000, 5),
                                  ('d4', 5000, 5)),
                     (('a1', 'a2', 'a3', 'a4'), ('b1', 'b2', 'b3', 'b4'),
                      ('c1', 'c2', 'c3', 'c4'), ('d1', 'd2', 'd3', 'd4')),
                     prior=(('a1', 10000), ('a2', 10000), ('a3', 10000), ('a4', 10000),
                            ('b1', 10000), ('b2', 10000), ('b3', 10000), ('b4', 10000),
                            ('c1', 10000), ('c2', 10000), ('c3', 10000), ('c4', 10000),
                            ('d1', 10000), ('d2', 10000), ('d3', 10000), ('d4', 10000))),
    'DEV-10': recipe(15000, False, (('a1', 2000, 1), ('a2', 2000, 1),
                                   ('b1', 2000, 2), ('b2', 2000, 2)),
                     (('a1', 'a2'), ('b1', 'b2')),
                     prior=(('a1', 10000), ('a2', 10000), ('b1', 10000), ('b2', 10000)),
                     prospective=(None, None, 'prospective_infeasible')),
}

TARGET = recipe(10000, False, (('t_a1', 14000, 1), ('t_a2', 6500, 2), ('t_a3', 6200, 2)),
                (('t_a1',), ('t_a2', 't_a3')), prior=(('t_a2', 10000), ('t_a3', 10000)))
UNRELATED = ('S3', 'u_fund', 10200, 'u_pay', 10000)
PREP_FEE = 200


def change_position(state_id):
    from hashlib import sha256

    return sha256(b'paper01_bank_changepos_v1\x00' + state_id.encode()).digest()[0] & 1
