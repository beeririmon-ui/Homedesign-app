"""Small tests of the FB101 render runner, no network: python3 -m unittest discover -s scripts/render/tests -v"""
import base64
import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.request
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import common as C  # noqa: E402
import gemini_run as G  # noqa: E402

JOBS = C.rp(C.config()['jobs_file'])


def _no_network(*a, **k):
    raise AssertionError('network call in a dry run')


class DryRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.ledger = os.path.join(cls.tmp, 'ledger.json')
        cls.doc = C.load(JOBS)

    def _run(self, *args):
        buf = io.StringIO()
        with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
            rc = G.main(['run', '--jobs', JOBS, '--ledger', self.ledger] + list(args))
        return rc, buf.getvalue()

    def test_registry_ids(self):
        ids = [j['id'] for j in self.doc['jobs']]
        self.assertEqual(len(ids), len(set(ids)))
        pat = re.compile(r'^R-[a-z-]+-[A-Za-z0-9-]+-(studio|[A-Za-z0-9-]+)-(clay|still|plate|hero|edit|sample|split|wheel|q)-[A-Za-z0-9-]+-[A-Za-z0-9]+$')
        for i in ids:
            self.assertRegex(i, pat)
        J = {j['id']: j for j in self.doc['jobs']}
        for j in self.doc['jobs']:
            for d in j['depends_on']:
                self.assertIn(d, J, f'{j["id"]} depends on a missing job {d}')
            if str(j['status']).startswith('blocked: product'):
                self.assertTrue(j['blocked']['slot'])

    def test_dry_run_is_offline_and_writes_nothing(self):
        rc, out = self._run()
        self.assertIn('DRY-RUN', out)
        self.assertEqual(rc, 3)  # stop point: the batches are not granted
        self.assertFalse(os.path.exists(self.ledger))

    def test_simulate_all_plans_the_batches(self):
        rc, out = self._run('--simulate-all', '--batch', 'AP2')
        self.assertEqual(rc, 0)
        n = int(re.search(r'would run (\d+)', out).group(1))
        self.assertGreater(n, 100)
        self.assertNotIn('wheel', re.search(r'by stage: (.*)', out).group(1))
        self.assertFalse(os.path.exists(self.ledger))

    def test_live_needs_a_cap(self):
        rc, out = self._run('--live', '--max-jobs', '1')
        self.assertEqual(rc, 2)
        self.assertIn('cap-usd', out)

    def test_live_waits_on_the_owner(self):
        appr = os.path.join(self.tmp, 'appr.json')
        with open(appr, 'w') as f:
            json.dump({'batches': {'AP2-BATCH': {'granted': False}, 'AP3-BATCH': {'granted': False}}}, f)
        with mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-not-a-key'}):
            rc, out = self._run('--live', '--cap-usd', '1', '--max-jobs', '1', '--approvals', appr)
        self.assertEqual(rc, 3)
        self.assertIn('would run 0', out.replace('ran 0', 'would run 0'))
        self.assertNotIn('test-not-a-key', out)

    def test_smoke_dry_run_is_one_still(self):
        sid = next(x['id'] for x in self.doc['jobs'] if x['stage'] == 'still' and x['status'] == 'planned')
        rc, out = self._run('--smoke', '--ids', sid)
        self.assertEqual(rc, 0)
        self.assertIn('would run 1', out)
        self.assertFalse(os.path.exists(self.ledger))

    def test_parse_interactions_response(self):
        png = b'\x89PNG fake'
        resp = {'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': 'ok'}, {'type': 'image', 'data': base64.b64encode(png).decode()}]}]}
        self.assertEqual(G.parse(resp), png)
        leg = {'candidates': [{'content': {'parts': [{'inlineData': {'data': base64.b64encode(png).decode()}}]}}]}
        self.assertEqual(G.parse(leg, legacy=True), png)

    def test_preview_has_no_key_and_no_image_bytes(self):
        j = next(x for x in self.doc['jobs'] if x['stage'] == 'wheel' and x['status'] == 'planned')
        buf = io.StringIO()
        with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
            G.main(['preview', j['id'], '--jobs', JOBS, '--ledger', self.ledger])
        out = json.loads(buf.getvalue())
        self.assertEqual(out['model'], C.config()['models']['nano-banana-2']['id'])
        self.assertEqual(out['body']['response_format']['image_size'], '2K')
        self.assertNotIn('x-goog-api-key', buf.getvalue())

    def test_masks_selftest(self):
        import masks
        with redirect_stdout(io.StringIO()):
            self.assertTrue(masks.selftest())

    def test_still_ids_match_the_card_rendered(self):  # FB122: stills-jobmap pins
        jm = C.rp('status', 'stills-jobmap.json')
        if not os.path.exists(jm):
            self.skipTest('no jobmap')
        J = {j['id']: j for j in self.doc['jobs']}
        for jid, e in C.load(jm)['jobs'].items():
            self.assertIn(jid, J)
            self.assertEqual(J[jid].get('variant'), e['variant'], jid)

    def test_option_hex_is_not_the_base_hex(self):  # FB122: 'Rust Orange (#9EB09E)'
        from prompts import fill as P
        card = {'id': 'x', 'name': 'Cover, Silt Green 50x50', 'colors': {'dominant_hex': '#9EB09E'},
                'options': {'axes': [{'id': 'other', 'values': [{'id': 'rust-orange', 'label_src': 'Rust Orange'}, {'id': 'silt-green', 'label_src': 'Silt Green'}]}], 'skus': []}}
        f = P.facts(card, {'color': 'Rust Orange'})
        self.assertEqual(f['option_value'], 'rust-orange')
        self.assertNotEqual(f['hex'], '#9EB09E')
        self.assertNotIn('Silt Green', f['name'])
        self.assertEqual(P.facts(card, {'color': 'Silt Green'})['hex'], '#9EB09E')

    def test_de00(self):
        self.assertAlmostEqual(G.de00((50, 2.6772, -79.7751), (50, 0, -82.7485)), 2.0425, places=3)  # Sharma et al. pair 1


if __name__ == '__main__':
    unittest.main()


class RunListDryRun(unittest.TestCase):
    """FB132: the run list dry run is offline, writes nothing and finds no unfilled prompt in the $10 and $25 packages."""
    RL = C.rp('status', 'run-list-2026-12-23.json')

    def test_runlist_offline_and_filled(self):
        if not os.path.exists(self.RL):
            self.skipTest('no run list')
        before = os.path.getmtime(C.rp(C.config()['ledger_file']))
        for pk in ('10', '25'):
            buf = io.StringIO()
            with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
                rc = G.main(['runlist', '--file', self.RL, '--package', pk])
            self.assertEqual(rc, 0, buf.getvalue()[-800:])
            self.assertIn('0 fail', buf.getvalue())
        self.assertEqual(before, os.path.getmtime(C.rp(C.config()['ledger_file'])))

    def test_runlist_refuses_live(self):
        buf = io.StringIO()
        with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
            rc = G.main(['runlist', '--live', '--cap-usd', '1'])
        self.assertEqual(rc, 2)
