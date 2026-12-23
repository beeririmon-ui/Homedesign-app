"""REG1 gate of the run-list dry runs (2026-12-23), no network: python3 -m unittest discover -s scripts/render/tests -v
A picture whose registry status is superseded or rejected fails the dry run of both runners."""
import io
import json
import os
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
import registry_gate as RG  # noqa: E402
import seedream_run as SD  # noqa: E402

LIVE = 'assets/renders/fb122-post-fade-2026-12-19/R-nordic-boy-studio-still-bedspread-3.webp'
OLD = 'assets/renders/fb122-post-retakes-2026-12-19/R-nordic-boy-studio-still-bedspread-3.webp'
BAD = 'assets/renders/wheel-studio/warm-modern/bath/bin/bin-cj-bent-walnut-round-swing-lid.png'
PLATE = 'assets/renders/fb119-rooms-2026-12-18/bath-gemini/plate-japandi-bath-B1-t0.jpg'


def _no_network(*a, **k):
    raise AssertionError('network call in a dry run')


def job(jid, provider, still, kind='option'):
    return dict(id=jid, provider=provider, kind=kind, option_n=2, package_usd=10, tier='a', depends_on=[],
                prompt='Image 1 is the photograph to edit. Add one product, the product in image 2.',
                inputs=[dict(role='image1 crop of the approved plate', path=PLATE), dict(role='image2 our QA-passed studio still of the option', path=still)])


class Unit(unittest.TestCase):
    ST = {LIVE: ('live', None), OLD: ('superseded', LIVE), BAD: ('rejected', None), PLATE: ('source', None)}

    def test_superseded_and_rejected_fail(self):
        g = RG.Gate(self.ST)
        self.assertEqual(g.why(job('a', 'gemini', LIVE)), [])
        w = g.why(job('b', 'gemini', OLD))
        self.assertEqual(len(w), 1)
        self.assertIn('superseded', w[0])
        self.assertIn(LIVE, w[0])
        self.assertIn('rejected', g.why(job('c', 'gemini', BAD))[0])

    def test_not_in_registry_fails_and_scratch_is_skipped(self):
        g = RG.Gate(self.ST)
        self.assertIn('not in the registry', g.why(job('d', 'gemini', 'assets/renders/nowhere/x.png'))[0])
        j = job('e', 'gemini', LIVE)
        j['inputs'].append(dict(role='image1', produced_by='x', path='$HD_SCRATCH/fb132/stills/assets/renders/a.png'))
        self.assertEqual(g.why(j), [])

    def test_registry_on_disk_knows_the_cases(self):
        st = RG.statuses()
        self.assertEqual(st[OLD][0], 'superseded')
        self.assertEqual(st[BAD][0], 'rejected')
        self.assertIn(st[LIVE][0], ('live', 'ready', 'source'))

    def test_the_run_list_feeds_nothing_out(self):
        g = RG.Gate()
        doc = C.load(C.rp('status', 'run-list-2026-12-23.json'))
        bad = {j['id']: g.why(j) for j in doc['jobs'] if j['provider'] != 'code' and g.why(j)}
        self.assertEqual(bad, {})


class DryRuns(unittest.TestCase):
    def _file(self, jobs):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'rl.json')
        with open(p, 'w') as f:
            json.dump(dict(jobs=jobs, refresh=dict(done=[])), f)
        return p

    def test_gemini_runlist_fails_on_a_superseded_input(self):
        p = self._file([job('RL-ok', 'gemini', LIVE), job('RL-old', 'gemini', OLD), job('RL-bad', 'gemini', BAD)])
        buf = io.StringIO()
        with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
            rc = G.main(['runlist', '--file', p, '--package', '10'])
        out = buf.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn('3 jobs checked, 1 pass, 2 fail', out)
        self.assertIn('FAIL RL-old', out)
        self.assertIn('FAIL RL-bad', out)
        self.assertNotIn('FAIL RL-ok', out)

    def test_seedream_runlist_fails_on_a_rejected_input(self):
        p = self._file([job('RL-s-ok', 'seedream', LIVE), job('RL-s-bad', 'seedream', BAD)])
        buf = io.StringIO()
        with mock.patch.object(urllib.request, 'urlopen', _no_network), redirect_stdout(buf):
            rc = SD.cmd_runlist(mock.Mock(file=p, package='10'))
        out = buf.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn('2 jobs checked, 1 pass, 1 fail', out)
        self.assertIn('FAIL RL-s-bad', out)


if __name__ == '__main__':
    unittest.main()
