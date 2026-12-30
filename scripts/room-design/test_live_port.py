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
        # its colours: the room's light may darken it, but a part that comes back in another hue was drawn again
        dark = (with_thing(80, 160).astype(np.float32) * 0.92).astype(np.uint8)
        kept = LL.tone_kept(with_thing(80, 160), dark, base, box)
        self.assertTrue(all(t['dab'] <= LL.TONE['dab'] and abs(t['dL']) <= LL.TONE['dL'] for t in kept), kept)
        other = with_thing(80, 160)
        cv2.rectangle(other, (180, 247), (220, 300), (40, 120, 70), -1)
        self.assertTrue(any(t['dab'] > LL.TONE['dab'] for t in LL.tone_kept(with_thing(80, 160), other, base, box)))
        # the designer's: a thing that comes back 17 darker (the basket of k7) does not pass
        darker = (with_thing(80, 160).astype(np.float32) * 0.78).astype(np.uint8)
        self.assertTrue(any(abs(t['dL']) > LL.TONE['dL'] for t in LL.tone_kept(with_thing(80, 160), darker, base, box)))

    def test_in_the_pages_picture_a_hard_product_keeps_its_hue_and_its_lightness_is_held(self):
        # k9b (2026-12-24): the basket came back greyer by 5.8 and darker on one side; the page's picture is what is judged
        import tempfile
        import cv2
        import numpy as np
        rng = np.random.default_rng(11)
        base = cv2.GaussianBlur(rng.integers(60, 200, (480, 640, 3), dtype=np.uint8), (0, 0), 2)
        box = [280, 200, 100, 140]
        x, y, w, h = box
        sent = base.copy()
        tex = (((np.mgrid[0:h, 0:w][0] // 5) % 2) * 14).astype(np.float32)[..., None]
        sent[y:y + h, x:x + w] = np.clip(np.float32([120, 170, 205]) + tex, 0, 255)          # a honey thing with a weave
        came = sent.astype(np.float32)
        came[y:y + h, x:x + w] = np.clip(np.float32([150, 160, 170]) + tex, 0, 255)           # greyer
        came[y:y + h, x + w // 2:x + w] *= 0.62                                                # and its right half much darker
        came = came.clip(0, 255).astype(np.uint8)
        label = np.zeros(base.shape[:2], np.uint8)
        label[y:y + h, x:x + w] = 1
        with tempfile.TemporaryDirectory() as d:
            for name, im in (('cleaned.png', base), ('result.png', came), ('pasted-mask.png', label)):
                cv2.imwrite(os.path.join(d, name), im)
            with open(os.path.join(d, 'composed-input.jpg'), 'wb') as f:
                f.write(PL.jpeg_bytes(sent, 97))
            PL.save(os.path.join(d, 'pasted.json'), [dict(n=1, kind='basket', box=box)])
            regions = [dict(of='in', box=[x - 20, y - 20, w + 40, h + 40], own=box, keep=[])]
            shown = cv2.imread(LL.page_picture(d, os.path.join(d, 'cleaned.png'), os.path.join(d, 'result.png'), regions))
        raw, page = LL.tone_kept(sent, came, base, box), LL.tone_kept(sent, shown, base, box)
        self.assertFalse(LL.tone_ok('basket', raw)[0], raw)
        self.assertTrue(LL.tone_ok('basket', page)[0], page)
        self.assertTrue(all(t['dab'] < 2 for t in page), page)
        # the model's shading is still there (its right half is the darker one), only held to the limit
        lab = cv2.cvtColor(shown[y + 10:y + h - 10, x + 10:x + w - 10].astype(np.float32) / 255, cv2.COLOR_BGR2Lab)[..., 0]
        self.assertGreater(float(lab[:, :30].mean() - lab[:, -30:].mean()), 4)
        # and outside the product's region the room is the room, px for px (PNG in, JPEG out: within a few levels)
        self.assertLess(float(np.abs(shown[:150].astype(int) - base[:150].astype(int)).mean()), 3)

    def test_a_drawn_cushion_is_brought_to_its_pasted_width_by_one_scale(self):
        # FB144: the model draws the cushion anew, a little wider; the page scales it about its base, and the room comes back around it
        import tempfile
        import cv2
        import numpy as np
        rng = np.random.default_rng(3)
        base = cv2.GaussianBlur(rng.integers(120, 215, (480, 640, 3), dtype=np.uint8), (0, 0), 2)
        box = [270, 190, 100, 100]
        x, y, w, h = box
        green = np.float32([125, 165, 130])

        def room_with(wide, tall, shadow=True):
            im = base.astype(np.float32)
            x0, y0 = x + w // 2 - wide // 2, y + h - tall
            if shadow:
                im[y0 + 10:y + h, x0 + wide:x0 + wide + 14] *= 0.8      # the shadow it throws on the backrest, away from the light
            im[y0:y + h, x0:x0 + wide] = green + rng.normal(0, 3, (tall, wide, 3))
            return im.clip(0, 255).astype(np.uint8)
        label = np.zeros(base.shape[:2], np.uint8)
        label[y:y + h, x:x + w] = 1
        regions = [dict(of='in', box=[x - 30, y - 30, w + 60, h + 50], own=box, keep=[])]

        def page(wide, tall):
            with tempfile.TemporaryDirectory() as d:
                for name, im in (('cleaned.png', base), ('result.png', room_with(wide, tall)), ('pasted-mask.png', label)):
                    cv2.imwrite(os.path.join(d, name), im)
                with open(os.path.join(d, 'composed-input.jpg'), 'wb') as f:
                    f.write(PL.jpeg_bytes(room_with(w, h, False), 97))
                PL.save(os.path.join(d, 'pasted.json'), [dict(n=2, kind='cushions', box=box)])
                shown = cv2.imread(LL.page_picture(d, os.path.join(d, 'cleaned.png'), os.path.join(d, 'result.png'), regions))
                return shown, PL.load(os.path.join(d, 'soft.json'))[0]

        def width(im):
            lab = cv2.cvtColor(im[y - 30:y + h + 5, x - 40:x + w + 40].astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
            return int((lab[60:100, :, 1] < -8).mean(0).__gt__(0.5).sum())
        shown, how = page(112, 108)
        self.assertEqual((how['by'], how['did']), ('outline', 'scaled'))
        self.assertAlmostEqual(how['w'], 1.12, delta=0.03)
        self.assertAlmostEqual(width(shown), 100, delta=3)                       # its pasted width again
        self.assertTrue(0.9 <= how['h_after'] <= 1.03, how)
        # no ring is left where the wider cushion was: left of the smaller one the room is the room again
        ring = shown[y + 20:y + 80, x - 6:x - 2].astype(int) - base[y + 20:y + 80, x - 6:x - 2].astype(int)
        self.assertLess(float(np.abs(ring).mean()), 6)
        # a width within 0.95 to 1.03 of the pasted one is not touched; one past 1.25 is to be asked for again
        self.assertEqual(page(102, 101)[1]['did'], 'kept')
        self.assertEqual(page(134, 120)[1]['did'], 'again')
        # the page's own limits are the server's (check.ts SOFT_FIX)
        self.assertEqual(LL.SOFT_FIX['cushions'], dict(keep=(0.95, 1.03), fix=(0.85, 1.25), h_after=(0.90, 1.03)))

    def test_a_second_try_never_replaces_what_passed_and_a_foreign_thing_fails_its_region(self):
        # n1 (2026-12-24): the second try, asked for the cushions, drew a second basket in front of a lamp that had passed
        import tempfile
        import cv2
        import numpy as np
        rng = np.random.default_rng(21)
        base = cv2.GaussianBlur(rng.integers(90, 200, (480, 640, 3), dtype=np.uint8), (0, 0), 2)
        boxes = {1: [120, 200, 80, 120], 2: [420, 220, 90, 100]}
        colour = {1: np.float32([200, 215, 230]), 2: np.float32([110, 150, 190])}

        def room(things, stranger=False):
            im = base.astype(np.float32)
            for n, c in things.items():
                x, y, w, h = boxes[n]
                im[y:y + h, x:x + w] = c + rng.normal(0, 2, (h, w, 3))
            if stranger:                                                 # another woven thing, right beside product 1
                yy, xx = np.mgrid[250:330, 205:240]
                im[250:330, 205:240] = np.float32([120, 170, 210]) + (((xx + yy) // 3 % 2) * 40 - 20)[..., None]
            return im.clip(0, 255).astype(np.uint8)
        label = np.zeros(base.shape[:2], np.uint8)
        for k, n in enumerate(boxes):
            x, y, w, h = boxes[n]
            label[y:y + h, x:x + w] = k + 1
        regions = [dict(of='in', box=[b[0] - 50, b[1] - 30, b[2] + 100, b[3] + 60], own=b, keep=[]) for b in boxes.values()]
        first = room(colour)
        second = room({1: np.float32([90, 90, 200]), 2: colour[2] + np.float32([0, 20, -10])}, stranger=True)   # product 1 drawn wrong, 2 changed
        with tempfile.TemporaryDirectory() as d:
            for name, im in (('cleaned.png', base), ('first.png', first), ('second.png', second), ('pasted-mask.png', label)):
                cv2.imwrite(os.path.join(d, name), im)
            with open(os.path.join(d, 'composed-input.jpg'), 'wb') as f:
                f.write(PL.jpeg_bytes(room(colour), 97))
            PL.save(os.path.join(d, 'pasted.json'), [dict(n=1, kind='vase', box=boxes[1]), dict(n=2, kind='bowl', box=boxes[2])])
            args = (os.path.join(d, 'cleaned.png'), os.path.join(d, 'second.png'), regions)
            alone = cv2.imread(LL.page_picture(d, *args))
            found = PL.load(os.path.join(d, 'strangers.json'))
            both = cv2.imread(LL.page_picture(d, *args, take={1: os.path.join(d, 'first.png')}, name='both.jpg'))
        mid = lambda im, n: im[boxes[n][1] + 30:boxes[n][1] + 60, boxes[n][0] + 30:boxes[n][0] + 50].reshape(-1, 3).mean(0)
        # the foreign thing is found in product 1's region, and none in product 2's
        self.assertGreater(found['1'], LL.STRANGER * 80 * 120)
        self.assertEqual(found['2'], 0)
        # product 1 is shown from the try in which it passed, product 2 from the second; the foreign thing beside 1 is gone
        self.assertLess(float(np.abs(mid(both, 1) - mid(first, 1)).max()), 8)
        self.assertLess(float(np.abs(mid(both, 2) - mid(alone, 2)).max()), 4)
        self.assertLess(float(np.abs(both[260:320, 210:235].astype(int) - first[260:320, 210:235].astype(int)).mean()), 8)
        self.assertGreater(float(np.abs(alone[260:320, 210:235].astype(int) - first[260:320, 210:235].astype(int)).mean()), 25)
        # light alone is no foreign thing: the same room a fifth lighter in a patch
        lit = base.astype(np.float32)
        lit[200:330, 200:300] *= 1.25
        as_lab = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
        area = np.zeros(base.shape[:2], bool)
        area[170:350, 70:320] = True
        self.assertEqual(LL.strangers(as_lab(lit), as_lab(base), area, label == 1), 0)

    def test_a_cushion_is_measured_between_its_upper_corner_tips_without_loose_threads(self):
        import numpy as np
        m = np.zeros((300, 300), np.uint8)
        m[60:240, 70:230] = 1                       # the body, 160 wide
        m[60:100, 46:70] = m[60:100, 230:254] = 1   # pinched corners: two ears, 24 px out on each side at the top
        m[40:60, 46:49] = m[120:123, 20:70] = 1     # loose threads of a fringe
        w, h, box = LL.soft_width(m)
        self.assertAlmostEqual(w, 208, delta=8)     # tip to tip, not the body and not the threads
        self.assertAlmostEqual(h, 180, delta=4)

    def test_a_cushions_placeholder_has_a_clean_rim(self):
        import numpy as np
        m = np.zeros((300, 300), np.float32)
        m[40:260, 40:260] = 1
        for i in range(40, 260, 7):                                            # a fringe: thin threads all around
            m[i:i + 2, 28:40] = m[i:i + 2, 260:272] = m[28:40, i:i + 2] = 1
        t = LL.tidy_soft(m)
        self.assertEqual(float(t[30:38, :].sum() + t[:, 30:38].sum() + t[:, 262:270].sum()), 0.0)   # the fringe is gone
        self.assertEqual(float((t > m).sum()), 0.0)                             # nothing was added
        self.assertGreater(float(t[60:240, 60:240].mean()), 0.999)             # the cloth is whole
        self.assertLess(float(t[40:46, 100:200].mean()), 0.2)                   # and its rim is drawn in

    def test_a_lit_shade_may_glow_warmer_and_nothing_else_may(self):
        # k8 (2026-12-24), as tone_kept reads it: the shade went 8.9 warmer and is 11 lighter than the wall beside it
        shade = dict(part='shade', was=[90.5, 1.9, 11.5], dL=-2.0, dab=8.9, da=3.2, db=8.3, now=90.6, wall=79.6)
        legs = dict(part='rest', was=[34.4, 10.7, 16.9], dL=-4.6, dab=2.0, da=1.2, db=-1.7)
        self.assertTrue(LL.tone_ok('lamp', [shade, legs])[0])
        plain = lambda t: {k: v for k, v in t.items() if k not in ('part', 'now', 'wall')}
        # the same change on a thing that is not a lit shade (a basket; a lamp that is not marked lit) is a colour drawn again
        self.assertFalse(LL.tone_ok('basket', [plain(shade), plain(legs)])[0])
        self.assertFalse(LL.tone_ok('lamp', [plain(shade), plain(legs)])[0])
        # the legs and the base are held like any thing
        self.assertFalse(LL.tone_ok('lamp', [shade, dict(legs, dab=6.0)])[0])
        self.assertFalse(LL.tone_ok('lamp', [shade, dict(legs, dL=-13.0)])[0])
        # the designer's corrections: toward warm only (b* up; a* between -2 and +6), by 14 in all
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, da=-1.0, db=-8.8), legs])[0])
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, dab=15.0, db=14.8), legs])[0])
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, dab=9.0, da=-3.0, db=8.5), legs])[0])   # greenish
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, dab=10.6, da=7.0, db=8.0), legs])[0])   # orange
        self.assertTrue(LL.tone_ok('lamp', [dict(shade, dab=1.8, da=0.5, db=-1.7), legs])[0])    # a fall of up to 2 is noise
        # lightness: up by 12, down by 8 only (a shade that darkened more looks switched off)
        self.assertTrue(LL.tone_ok('lamp', [dict(shade, dL=11.0, now=98.0), legs])[0])
        self.assertTrue(LL.tone_ok('lamp', [dict(shade, dL=-8.0, now=84.0, wall=70.0), legs])[0])
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, dL=-9.0, now=83.0, wall=70.0), legs])[0])
        # the lightest: by 10 at least than its legs, and by 5 at least than the wall beside it
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, was=[76.0, 1.9, 11.5], dL=-7.0, dab=1.0, da=0.2, db=1.0, now=69.0, wall=50.0), dict(legs, was=[60.0, 10.8, 17.0], dL=8.0)])[0])
        self.assertFalse(LL.tone_ok('lamp', [dict(shade, now=83.0, wall=79.6), legs])[0])
        # and 17 darker (the basket of k7) is past the limit
        self.assertFalse(LL.tone_ok('basket', [dict(was=[64.5, 4.7, 18.5], dL=-17.3, dab=2.3, da=1.0, db=-2.0)])[0])

    def test_the_shade_is_the_largest_light_part_of_a_lamp_that_is_marked_lit(self):
        import numpy as np
        base = np.full((300, 300, 3), (150, 150, 150), np.uint8)
        sent = base.copy()
        sent[40:200, 120:180] = (225, 240, 245)      # a pale shade
        sent[200:260, 140:160] = (60, 80, 110)       # dark legs
        sent[262:270, 130:170] = (225, 240, 245)     # a pale base: light, but not the shade
        came = sent.copy()
        came[40:200, 120:180] = (205, 236, 250)      # the shade glows warmer
        parts = LL.tone_kept(sent, came, base, [100, 20, 100, 270], lit=True)
        self.assertEqual([t.get('part') for t in parts], ['shade', 'rest'])
        self.assertGreater(parts[0]['db'], 3)
        self.assertGreater(parts[0]['now'] - parts[0]['wall'], 20)
        self.assertLess(abs(parts[1]['dab']), 1.0)
        # a lamp that is not marked lit is parted like any thing: no part is a shade
        self.assertFalse(any(t.get('part') for t in LL.tone_kept(sent, came, base, [100, 20, 100, 270])))

    def test_a_cushion_is_the_pages_own_pixels_with_a_soft_edge(self):
        import numpy as np
        # a jagged outline (a step of 3 px every 6): smoothed, drawn in, soft; the corner region stays filled
        m = np.zeros((120, 120), bool)
        m[20:100, 20:100] = True
        for y in range(20, 100, 6):
            m[y:y + 3, 100:103] = True
        a = LL.soft_edge(m)
        self.assertGreater(float(a[60, 60]), 0.99)
        self.assertLess(float(a[60, 104]), 0.02)
        col = a[30:90, 101]
        self.assertLess(float(col.max() - col.min()), 0.2)        # the steps are gone
        self.assertGreater(float(a[25, 25]), 0.9)                 # the corner is still the cushion's
        self.assertLess(float(a[20, 60]), 0.6)                    # drawn in by a px, and soft
        # the studio's backdrop goes from the rim: a pale ring around a dark thing is drawn again from inside it
        piece = np.full((120, 120, 3), 235, np.uint8)
        piece[23:97, 23:97] = (40, 90, 60)
        clean = LL.clean_rim(piece, m)
        self.assertLess(int(clean[21, 60].max()), 120)
        self.assertEqual(clean[60, 60].tolist(), [40, 90, 60])

    def test_a_region_never_cuts_a_thing_that_stays(self):
        # the design check of 2026-12-24: the old lamp's region took the lower half of a wall light, which came back half lit
        import numpy as np
        region = dict(of='out', box=[100, 50, 120, 300], own=[110, 90, 100, 250], keep=[[90, 30, 40, 50]])
        m = LL.region_mask((400, 400), [region], 'out')
        self.assertLess(float(m[40:70, 100:120].max()), 0.02)      # the light itself (its box keeps 10 px around it): the photo's own
        self.assertGreater(float(m[200, 160]), 0.99)               # the old thing itself: all of it leaves
        self.assertGreater(float(m[70, 190]), 0.9)                 # the rest of the rim of its region
        # a product that was pasted a little lower than its outline is whole in its region, whatever stays beside it
        inn = dict(of='in', box=[100, 50, 120, 300], own=[110, 90, 100, 230], keep=[[90, 310, 150, 60]])
        self.assertLess(float(LL.region_mask((400, 400), [inn], 'in')[335, 160]), 0.05)
        self.assertGreater(float(LL.region_mask((400, 400), [inn], 'in', [[120, 100, 80, 245]])[335, 160]), 0.9)
        # after the picture came, inside a thing that stays only the product's own px are the result's (k8: the edge of the
        # visitor's throw behind the new lamp's legs came back from the stripped room, and the legs from the result)
        legs = np.zeros((400, 400), np.float32)
        legs[100:345, 155:165] = 1
        m = LL.region_mask((400, 400), [inn], 'in', [[120, 100, 80, 245]], legs)
        self.assertGreater(float(m[335, 160]), 0.99)               # a leg, in front of the thing that stays
        self.assertLess(float(m[335, 185]), 0.02)                  # the thing that stays, beside the leg
        self.assertGreater(float(m[200, 185]), 0.99)               # the free wall of the region

    def test_a_white_woven_thing_is_cut_whole_and_a_hued_thing_loses_its_shadow(self):
        # the studio's paper (FB29): L* 92 a* 1 b* 7; its contact shadow is the paper made darker and warmer, to the right and down
        import cv2
        import numpy as np
        import cutouts as CU
        rng = np.random.default_rng(7)
        paper = np.full((512, 512, 3), (219, 231, 241), np.float32)
        yy, xx = np.mgrid[0:512, 0:512]

        def still(thing, colour, weave):
            im = paper.copy()
            shadow = cv2.GaussianBlur(((xx > 250) & (xx < 420) & (yy > 330) & (yy < 372)).astype(np.float32), (0, 0), 8)[..., None]
            im = im * (1 - 0.3 * shadow) - shadow * np.float32([14, 4, 0])
            tex = (((xx // 6 + yy // 6) % 2) * 2 - 1) * weave
            im[thing] = np.float32(colour) + tex[thing][:, None]
            return (cv2.GaussianBlur(im, (0, 0), 0.7) + rng.normal(0, 0.4, im.shape)).clip(0, 255).astype(np.uint8)
        square = (xx > 150) & (xx < 350) & (yy > 150) & (yy < 350)
        white = CU.whole(still(square, (236, 240, 244), 5.0))
        self.assertIsNotNone(white)
        # whole: the lit weave has the paper's colour and is in it all the same (a scrap of the shadow may still come along)
        self.assertGreater((white & square).sum() / square.sum(), 0.97)
        self.assertLess((white & ~square).sum() / square.sum(), 0.2)
        # a thing of rope: with its shadow in the mask, the shadow leaves and the thing stays whole
        im = still(square, (130, 175, 205), 6.0)
        with_shadow = square | ((xx > 250) & (xx < 410) & (yy >= 350) & (yy < 366))
        m, took = CU.no_shadow(im, with_shadow)
        self.assertTrue(took)
        self.assertGreater((m & square).sum() / square.sum(), 0.97)
        self.assertLess((m & ~square).sum() / (with_shadow & ~square).sum(), 0.2)

    def test_only_our_rooms_and_the_pilots_photos(self):
        for room in ('t1', 'x'):
            self.assertIn("never a visitor's", self.refused([room, '--renderer', 'gemini', '--approve', 'FB136', '--cap-usd', '1']))

    def test_a_photo_of_the_owner_needs_an_eye_and_goes_only_to_google(self):
        import numpy as np
        import tempfile
        was = os.environ.get('DYR_WORK')
        self.addCleanup(lambda: os.environ.pop('DYR_WORK', None) if was is None else os.environ.update(DYR_WORK=was))
        with tempfile.TemporaryDirectory() as d:
            os.environ['DYR_WORK'] = d
            os.makedirs(PL.rdir('r1'))
            with open(PL.rdir('r1', 'work.jpg'), 'wb') as f:
                f.write(PL.jpeg_bytes(np.zeros((30, 40, 3), np.uint8)))
            PL.save(PL.rdir('r1', 'meta.json'), dict(w=40, h=30, focal35=None, L=50))
            PL.save(PL.rdir('r1', 'room.json'), dict(id='r1', objects=[], seen=dict(no_people=False)))
            paid = ['--approve', 'FB136', '--cap-usd', '1']
            self.assertIn('no people', self.refused(['r1', '--renderer', 'gemini'] + paid))
            PL.save(PL.rdir('r1', 'room.json'), dict(id='r1', objects=[], seen=dict(no_people=True)))
            self.assertIn('only to Google', self.refused(['r1', '--renderer', 'seedream'] + paid))
            self.assertIn('only to Google', self.refused(['r1', '--renderer', 'gemini', '--cleaner', 'seedream'] + paid))

    def test_a_room_corrected_by_eye(self):
        import numpy as np
        o = lambda i, kind, action, box, **k: dict(id=i, kind=kind, action=action, name=f'thing {i}', box=box, **k)
        line = [[0.2, 0.2], [0.4, 0.2], [0.4, 0.4]]
        room = dict(room='living', light='left', reference=dict(kind='sofa', a=[0.1, 0.9], b=[0.6, 0.9]), wall=None,
                    objects=[o(1, 'sofa', 'keep', [0.1, 0.5, 0.5, 0.4]), o(2, 'throw', 'replace', [0.2, 0.2, 0.2, 0.2], outline=line), o(3, 'small', 'remove', [0.5, 0.5, 0.1, 0.2], outline=line)])
        ans, also = LL.eye_answer(room, 200, 100)
        self.assertEqual([x['kind'] for x in ans['objects']], ['sofa', 'throw'])       # what only leaves is not the server's to plan
        self.assertEqual((also[0]['name'], also[0]['box']), ('thing 3', [100, 50, 20, 20]))
        self.assertEqual(ans['objects'][0]['box'], [500, 100, 900, 600])
        # only inside the outline may the picture change, not in the whole box
        plan = dict(regions=[dict(of='out', own=[40, 20, 40, 20], box=[36, 18, 48, 25], keep=[])])
        LL.eye_regions(plan, room, 200, 100)
        m = LL.region_mask((100, 200), plan['regions'], 'out')
        self.assertGreater(m[24:34, 73:77].mean(), 0.75)
        self.assertLess(float(m[42, 38]), 0.1)

    def test_a_piece_moved_by_hand_takes_its_region_along(self):
        plan = dict(lines=[dict(n=2, pieces=[[100, 10, 20, 20], [10, 10, 20, 20]])], geometry=[dict(n=2, box=[100, 10, 20, 20])],
                    regions=[dict(of='in', own=[100, 10, 20, 20], box=[98, 8, 24, 25], keep=[]), dict(of='in', own=[10, 10, 20, 20], box=[8, 8, 24, 25], keep=[])])
        moved = LL.move_plan(plan, {(2, 1): (50, 5)})  # the second from the left alone
        self.assertEqual(moved, [dict(n=2, box=[100, 10, 20, 20], by=[50, 5])])
        self.assertEqual(plan['lines'][0]['pieces'], [[150, 15, 20, 20], [10, 10, 20, 20]])
        self.assertEqual(plan['regions'][0]['own'], [150, 15, 20, 20])
        self.assertEqual(plan['regions'][1]['own'], [10, 10, 20, 20])
        self.assertEqual(plan['geometry'][0]['box'], [150, 15, 20, 20])

    def test_a_live_run_needs_its_approval_and_its_cap(self):
        if not os.path.exists(PL.rdir('c1', 'work.jpg')):
            self.skipTest('no case c1 in this scratch (pilot.py case c1)')
        for extra in (['--approve', 'yes', '--cap-usd', '1'], ['--approve', 'FB136'], ['--approve', 'FB136', '--cap-usd', '0'], ['--approve', 'FB136', '--cap-usd', '-1']):
            self.assertIn('nothing was sent', self.refused(['c1', '--renderer', 'gemini'] + extra))
        self.assertIn('the cap of the pilot', self.refused(['c1', '--renderer', 'gemini', '--approve', 'FB136', '--cap-usd', '6']))


if __name__ == '__main__':
    unittest.main(verbosity=1)
