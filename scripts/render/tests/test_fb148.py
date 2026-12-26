"""FB148: the live run list opens only for the approved rooms, under the cap, with at most two takes (offline)."""
import io
import os
import sys
import unittest
import urllib.request
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fb148_run as F  # noqa: E402
import gemini_run as G  # noqa: E402


def _no_network(*a, **k):
    raise AssertionError('network call in a test')


class FB148(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.J, ids = F.runlist()
        cls.ids = set(ids)
        cls.ok = 'RL-nordic-hall-H0-d-basket'
        cls.cap = F.BASE_USD + F.NEW_USD

    def g(self, jid, cap=None, approval='FB148', spent=None, led=None, retake=False):
        return F.guard(jid, self.cap if cap is None else cap, approval, self.J, self.ids, F.BASE_USD if spent is None else spent, led or {}, retake)

    def test_allows_an_approved_job(self):
        self.assertEqual(self.g(self.ok), 1)

    def test_every_edit_is_in_the_approved_rooms(self):
        self.assertEqual(len(F.ROOMS), 21)      # 13 of the first run and the 8 of the second (2026-12-26)
        for i in self.ids:
            if self.J[i].get('fix'):          # the repair round of the published layers: its own list, one take, its own $5
                self.assertEqual(self.J[i]['max_takes'], 1)
                with self.assertRaises(F.Refused):
                    self.g(i, led={'FB148-x-f-y': dict(state='generated', cost_usd=F.FIX_USD)})
            elif self.J[i]['kind'] != 'still' and not self.J[i].get('fb150'):
                self.assertIn((self.J[i]['style'], self.J[i]['room']), F.ROOMS)

    def test_refuses(self):
        other = next(i for i, j in self.J.items() if i not in self.ids and j['provider'] == 'gemini')
        see = next(i for i in self.ids if self.J[i]['provider'] == 'seedream')
        held = next(i for i in self.ids if (self.J[i]['style'], self.J[i]['room']) in F.HOLD_ROOMS and not self.J[i].get('fix') and not self.J[i].get('next'))
        for kw in (dict(jid=other), dict(jid=see), dict(jid=held), dict(jid='RL-nope'), dict(jid=self.ok, approval=''), dict(jid=self.ok, cap=0),
                   dict(jid=self.ok, cap=self.cap + 1), dict(jid=self.ok, spent=self.cap - 0.05), dict(jid='RL-nordic-hall-H0-d-umbrella-stand')):
            with self.assertRaises(F.Refused, msg=str(kw)):
                self.g(**kw)

    def test_two_takes_only(self):
        one = {F.lid_of(self.ok, 1): dict(state='generated')}
        with self.assertRaises(F.Refused):
            self.g(self.ok, led=one)
        self.assertEqual(self.g(self.ok, led=one, retake=True), 2)
        with self.assertRaises(F.Refused):
            self.g(self.ok, led=dict(one, **{F.lid_of(self.ok, 2): dict(state='failed-billed')}), retake=True)

    def test_cli_refuses_without_approval_or_cap(self):
        for argv in (['--cap-usd', '1'], ['--approval', 'FB148'], ['--approval', 'FB146', '--cap-usd', '1']):
            with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(io.StringIO()):
                self.assertEqual(G.main(['runlist', '--live', '--ids', self.ok] + argv), 2)


if __name__ == '__main__':
    unittest.main()
