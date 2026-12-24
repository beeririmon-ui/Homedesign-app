#!/usr/bin/env python3
"""Tests of the server's port of the pilot (DYR-R2). No network, no key, a few seconds.

    python3 scripts/room-design/test_live_port.py

The server sends what the pilot measured: its words (site/shared/src/room-design/prompt-words.ts) are held equal to
prompt.py and to the designer's document, its question to the reader of the photo to diagnose.py, and its prices and model
names to the pilot's. live_local.py refuses a live run without its approval, and a room that is not ours.
"""
import contextlib
import io
import json
import os
import re
import socket
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import diagnose as D  # noqa: E402
import live_local as LL  # noqa: E402
import pilot as PL  # noqa: E402
import prompt as P  # noqa: E402



def read(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


class Port(unittest.TestCase):
    def test_the_words_are_the_pilots(self):
        ts = read('site', 'shared', 'src', 'room-design', 'prompt-words.ts')
        w = json.loads(re.search(r'/\* words:start \*/\s*(?://[^\n]*\n)?export const WORDS = (.*?) as const;\s*/\* words:end \*/', ts, re.S).group(1))
        self.assertEqual(w['FIXED'], P.document()[0])
        for k in ('PLACE', 'EXTRA', 'NUMBERS', 'LIGHT', 'ROOM', 'FRAME', 'AGAIN', 'OUT_GUIDE', 'TAKE_OUT', 'AGAIN_OUT', 'CLEAN', 'DARK', 'TOO_DARK'):
            self.assertEqual(w[k], getattr(P, k), k)
        self.assertEqual([tuple(x) for x in w['ONE_PASS']], P.ONE_PASS)

    def test_the_question_to_the_reader_is_the_pilots(self):
        see = read('site', 'shared', 'src', 'room-design', 'see.ts')
        # every paragraph of the pilot's prompt is in the server's file, to the letter (the `kind` line is in it twice: d1 and d2)
        for para in D.PROMPT.split('\n\n'):
            for line in para.split('\n'):
                self.assertIn(line, see, line[:60])
        self.assertEqual(sorted(D.KINDS), sorted(re.findall(r"'([a-z-]+)'", re.search(r'OBJECT_KINDS = \[(.*?)\]', read('site', 'shared', 'src', 'room-design', 'types.ts'), re.S).group(1))))

    def test_the_models_and_prices_are_the_pilots(self):
        ts = read('site', 'api', 'src', 'room-design', 'providers.ts')
        for model in list(PL.PROVIDERS.values()) + [m for m, _, _ in PL.SEE.values()]:
            self.assertIn(f"'{model}'", ts)
        for _, i, o in PL.SEE.values():
            self.assertRegex(ts, rf'in: {i:g}, out: {o:g}')
        cfg = PL.C.config()
        self.assertIn(cfg['google']['endpoint'], ts)
        self.assertIn(f"revision: '{cfg['google']['api_revision']}'", ts)
        g = cfg['prices_usd']['gemini-3.1-flash-image']
        self.assertIn(f"out_2k: {g['out']['2K']:g}, in_per_mtok: {g['in_per_mtok']:g}, tokens_per_image: {cfg['prices_usd']['input_tokens_per_image']}", ts)
        import seedream_run as S
        self.assertIn(S.BASE + '/images/generations', ts)
        hi, lo, extra = S.PRICES[PL.PROVIDERS['seedream']]
        self.assertIn(f'hi: {hi:g}, lo: {lo:g}, extra: {extra:g}', ts)
        # the keys are named, never written
        for f in ('providers.ts', 'config.ts', 'wire.ts'):
            self.assertNotRegex(read('site', 'api', 'src', 'room-design', f), r'AIza[0-9A-Za-z_-]{20}|sk-[A-Za-z0-9]{20}')


class Harness(unittest.TestCase):
    def setUp(self):
        self.real = socket.socket
        socket.socket = lambda *a, **k: (_ for _ in ()).throw(AssertionError('a socket was opened'))

    def tearDown(self):
        socket.socket = self.real

    def refused(self, argv):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as e:
            LL.main(argv)
        return str(e.exception)

    def test_the_stripped_room_is_brought_to_the_photo_before_anything_is_pasted(self):
        # k5, 2026-12-24: the first call's picture came back 2752 x 1536 for a photo of 2048 x 1152, the products were pasted onto
        # it at the photo's coordinates, and the server refused the picture (bad_guide) after the first call was paid for
        import cv2
        import numpy as np
        rng = np.random.default_rng(3)
        photo = cv2.GaussianBlur(rng.integers(0, 255, (360, 640, 3), dtype=np.uint8), (0, 0), 2)
        cv2.rectangle(photo, (400, 150), (460, 300), (20, 30, 200), -1)  # the thing that leaves
        gone = photo.copy()
        cv2.rectangle(gone, (400, 150), (460, 300), (128, 128, 128), -1)
        gone[20:40, 20:40] = 0  # and a change the model made where nothing was to change
        raw = cv2.resize(gone, (860, 480), interpolation=cv2.INTER_CUBIC)  # another size and another shape, as a model sends it
        out, how = LL.strip_room(photo, raw, [dict(of='out', box=[385, 135, 90, 180]), dict(of='in', box=[300, 100, 60, 60])])
        self.assertEqual(out.shape, photo.shape)
        self.assertEqual(how['method'], 'sift-affine')
        # the thing left, and everywhere else the photo's own pixels are back, also where the model changed something
        self.assertLess(float(np.abs(out[160:290, 410:450].astype(int) - 128).mean()), 12)
        self.assertTrue((out[:100, :300] == photo[:100, :300]).all())

    def test_a_grown_product_fails_the_gate_and_a_kept_one_passes(self):
        import cv2
        import numpy as np
        rng = np.random.default_rng(5)
        base = cv2.GaussianBlur(rng.integers(90, 160, (400, 400, 3), dtype=np.uint8), (0, 0), 3)

        def with_thing(w, h):
            im = base.copy()
            cv2.rectangle(im, (200 - w // 2, 300 - h), (200 + w // 2, 300), (235, 240, 245), -1)
            cv2.rectangle(im, (200 - w // 4, 300 - h // 3), (200 + w // 4, 300), (40, 70, 120), -1)
            return im
        box = [160, 140, 80, 160]
        same = LL.size_kept(with_thing(80, 160), with_thing(80, 160), base, box)
        self.assertEqual((same['w'], same['h']), (1.0, 1.0))
        tall = LL.size_kept(with_thing(80, 160), with_thing(80, 208), base, box)
        self.assertAlmostEqual(tall['h'], 1.3, delta=0.03)
        self.assertAlmostEqual(tall['w'], 1.0, delta=0.03)
        self.assertLess(abs(tall['foot_px']), 3)
        wide = LL.size_kept(with_thing(80, 160), with_thing(92, 160), base, box)
        self.assertAlmostEqual(wide['w'], 1.15, delta=0.03)

    def test_only_our_own_rooms(self):
        for room in ('r1', 't1', 'x'):
            self.assertIn('our own rooms only', self.refused([room, '--renderer', 'gemini', '--approve', 'FB136', '--cap-usd', '1']))

    def test_a_live_run_needs_its_approval_and_its_cap(self):
        if not os.path.exists(PL.rdir('c1', 'work.jpg')):
            self.skipTest('no case c1 in this scratch (pilot.py case c1)')
        for extra in (['--approve', 'yes', '--cap-usd', '1'], ['--approve', 'FB136'], ['--approve', 'FB136', '--cap-usd', '0'], ['--approve', 'FB136', '--cap-usd', '-1']):
            self.assertIn('nothing was sent', self.refused(['c1', '--renderer', 'gemini'] + extra))
        self.assertIn('the cap of the pilot', self.refused(['c1', '--renderer', 'gemini', '--approve', 'FB136', '--cap-usd', '6']))


if __name__ == '__main__':
    unittest.main(verbosity=1)
