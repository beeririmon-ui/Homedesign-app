#!/usr/bin/env python3
"""Tests of the verdicts on candidate cut-outs (candidates.py approve). No network, a second; writes only in a temporary folder.

    python3 scripts/room-design/test_candidates.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import candidates as C  # noqa: E402

PL, CU = C.PL, C.CU


class Approve(unittest.TestCase):
    """one product 'a' (and 'b'), a mask that is any bytes, and the registry's still answered by `self.still`"""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = t.name
        self.still = {'a': 'a.webp', 'b': 'b.webp'}
        cand = os.path.join(self.dir, 'cutouts', 'candidates')
        os.makedirs(cand)
        new = [(C, 'DIR', cand), (C, 'INDEX', os.path.join(cand, 'index.json')), (C, 'LIST', os.path.join(self.dir, 'list.json')), (C, 'HERE', self.dir),
               (CU, 'DIR', os.path.join(self.dir, 'cutouts')), (CU, 'INDEX', os.path.join(self.dir, 'cutouts', 'index.json')),
               (PL, 'names', lambda: self.load('names.json')), (PL, 'still_of', lambda p: (self.still[p], None) if self.still[p] else (None, 'not registered'))]
        for o, k, v in new:
            self.addCleanup(setattr, o, k, getattr(o, k))
            setattr(o, k, v)
        self.dump('names.json', {})
        self.dump('cutouts/index.json', dict(version=1, products={}))
        self.dump('list.json', dict(products=[]))
        C.save({p: dict(card='card-' + p, still=p + '.webp', still_sha='s', words=dict(name=p), eye=None, why=None, **{'from': 'x'}) for p in 'ab'})
        self.mask('a', b'first')
        self.mask('b', b'other')

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def load(self, p):
        with open(self.path(p), encoding='utf-8') as f:
            return json.load(f)

    def dump(self, p, o):
        with open(self.path(p), 'w', encoding='utf-8') as f:
            json.dump(o, f)

    def mask(self, pid, b):
        C.write(os.path.join(C.DIR, pid + '.png'), b)
        return PL.sha(b)

    def qa(self, name, *rows):
        self.dump(name, [dict(id=p, verdict=v, reason=why, **({'mask_sha': s} if s else {})) for p, v, why, s in rows])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            C.approve(self.path(name))
        return out.getvalue()

    def inside(self):
        return sorted(self.load('cutouts/index.json')['products'])

    def test_a_pass_of_this_mask_goes_in(self):
        self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', PL.sha(b'first')))
        self.assertEqual(self.inside(), ['a'])
        self.assertTrue(os.path.exists(self.path('cutouts', 'a.png')))
        self.assertEqual(self.load('names.json'), {'card-a': {'name': 'a'}})
        self.assertEqual(sorted(PL.load(C.INDEX)['products']), ['b'])

    def test_a_verdict_of_another_mask_or_of_none_says_nothing(self):
        out = self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', PL.sha(b'the one before')), ('b', 'pass', 'clean', None))
        self.assertEqual(self.inside(), [])
        self.assertEqual(out.count('not of this mask'), 2)
        self.assertIsNone(PL.load(C.INDEX)['products']['a']['eye'])

    def test_a_fail_does_not_stop_the_repaired_mask(self):
        self.qa('q-2026-01-01.json', ('a', 'fail', 'a notch', PL.sha(b'first')))
        self.assertEqual(PL.load(C.INDEX)['products']['a']['eye'], 'fails')
        new = self.mask('a', b'repaired')
        self.qa('q-2026-01-01.json', ('a', 'fail', 'a notch', PL.sha(b'first')))
        self.assertEqual(self.inside(), [])
        self.qa('q2-2026-01-01.json', ('a', 'pass', 'repaired', new))
        self.assertEqual(self.inside(), ['a'])
        self.assertEqual(self.load('cutouts/index.json')['products']['a']['why'], 'repaired')

    def test_a_pass_does_not_hold_for_a_mask_cut_again(self):
        self.still['a'] = None
        self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', PL.sha(b'first')))
        self.mask('a', b'cut again')
        self.still['a'] = 'a.webp'
        self.qa('empty-2026-01-02.json')
        self.assertEqual(self.inside(), [])

    def test_the_latest_reading_of_one_mask_holds(self):
        s = PL.sha(b'first')
        self.qa('q-2026-01-02.json', ('a', 'fail', 'a scrap', s))
        self.assertIn('an older reading', self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', s)))
        self.assertEqual(self.inside(), [])
        self.qa('q-2026-01-03.json', ('a', 'fail', 'a scrap', s), ('a', 'pass', 'looked again', s))
        self.assertEqual(self.inside(), ['a'])

    def test_it_waits_for_the_registry_and_is_taken_later(self):
        self.still['a'] = None
        self.assertIn('waits  a', self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', PL.sha(b'first'))))
        self.assertEqual(self.inside(), [])
        self.still['a'] = 'a.webp'
        self.qa('empty-2026-01-02.json')
        self.assertEqual(self.inside(), ['a'])

    def test_a_held_one_stays(self):
        self.dump('list.json', dict(products=[dict(id='a', hold='two are drawn')]))
        self.assertIn('two are drawn', self.qa('q-2026-01-01.json', ('a', 'pass', 'clean', PL.sha(b'first'))))
        self.assertEqual(self.inside(), [])

    def test_a_write_leaves_a_hard_link_as_it_was(self):
        os.link(os.path.join(C.DIR, 'a.png'), self.path('link.png'))
        self.mask('a', b'repaired')
        with open(self.path('link.png'), 'rb') as f:
            self.assertEqual(f.read(), b'first')


if __name__ == '__main__':
    unittest.main()
