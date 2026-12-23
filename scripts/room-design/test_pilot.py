#!/usr/bin/env python3
"""Tests of the "design your room" pilot (DYR-R1). No network: the one place a call leaves from (pilot.send) is replaced, and any
socket fails the test.

    python3 scripts/room-design/test_pilot.py        about ten minutes; writes only in a temporary folder
"""
import contextlib
import io
import json
import os
import re
import socket
import sys
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image

TMP = tempfile.mkdtemp(prefix='dyr-test-')
os.environ['DYR_WORK'] = os.path.join(TMP, 'work')
os.environ['DYR_LEDGER'] = os.path.join(TMP, 'ledger.json')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import diagnose as D  # noqa: E402
import measure as M  # noqa: E402
import pilot as L  # noqa: E402
import prompt as P  # noqa: E402

ONE = 'c0-warm-modern-one-gemini'
TWO = 'c0-warm-modern-one-seedream'


def no_net(*a, **k):
    raise AssertionError('a test reached for the network')


socket.socket.connect = no_net


def run(*argv):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            code = L.main(list(argv))
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1, out.getvalue() + str(e.code)
    return code, out.getvalue()


def ledger():
    return json.load(open(os.environ['DYR_LEDGER'])) if os.path.exists(os.environ['DYR_LEDGER']) else None


# the six products of c0 these tests were written with (2026-12-23). Fixed here, and let in by name: five of them have no
# warm-modern score on their card, and the page's ranking may change. What is tested is the tool, not the catalog of today
FIXED = ['basket-two-tone-rope-jute-white-ue5kp', 'floor-lamp-pleated-walnut-stem-p2hz3', 'cushions-chenille-check-milky-white-icq08',
         'framed-art-frameless-minimalist-wall-art-lv30f', 'sofa-cover-cotton-muslin-fringe-0iz5d', 'floor-vase-wabi-sabi-floor-vase-zj5tg']
TUBE, WHITE = 'floor-lamp-wenyun-walnut-tripod-tube-jzjwt', 'basket-cotton-rope-white-oz7y4'


def setUpModule():
    assert run('case', 'c0', 'c1', 'c2')[0] == 0
    r = L.load(L.rdir('c0', 'room.json'))
    r.update(only=FIXED, allow=[dict(product_id=i, by='test_pilot.py', why='the fixed products of the tests') for i in FIXED])
    L.save(L.rdir('c0', 'room.json'), r)
    code, out = run('plan', 'c0', 'c1', 'c2')
    assert code == 0, out


class Words(unittest.TestCase):
    """the prompt is the document's"""

    def test_every_phrase_is_still_in_the_document(self):
        flat = re.sub(r'\s+', ' ', P.document()[1])
        for name in ('PLACE', 'EXTRA', 'NUMBERS', 'LIGHT', 'ROOM', 'AGAIN'):
            for k, v in getattr(P, name).items():
                self.assertIn(v, flat, f'{name}.{k}')
        for a, _ in P.ONE_PASS:
            self.assertIn(a, P.document()[0])

    def test_the_text_of_a_job(self):
        q = L.request(ONE)
        self.assertEqual(q['stop'], [])
        t = q['text']
        self.assertEqual(P.problems(t), [])
        n = sum(i['units'] for i in q['plan']['items'])
        self.assertIn(f'Add these {n} things', t)
        self.assertIn(f'exactly {n} new objects', t)
        self.assertIn('no reference image', t)  # the print is not sent
        self.assertNotIn('cyan', t.lower())
        imgs = [int(x) for x in re.findall(r'from image (\d+)', t)]
        self.assertEqual(imgs, list(range(3, len(q['images']) + 1)))

    def test_the_numbers_of_a_row(self):
        """r1-prompt 10.1: each cushion's own width, the foot and the top of what stands on the floor, one decimal, once"""
        q = L.request('c1-nordic-one-gemini')
        its = {i['kind']: i for i in q['plan']['items']}
        rows = {k: next(x for x in q['text'].split('\n') if x.startswith(f"{i['n']}. ")) for k, i in its.items()}
        a, b = sorted((s['box'] for s in its['cushions']['shapes']), key=lambda x: x[0])
        self.assertIn(f"seen. Corner to corner the left one is {100 * a[2] / q['w']:.1f}% of the width of image 1 and the right one {100 * b[2] / q['w']:.1f}%. From its lowest", rows['cushions'])
        self.assertNotEqual(f'{a[2]:.0f}', f'{b[2]:.0f}')  # the farther one is smaller, and the text says so
        lamp = its['floor-lamp']['shapes'][0]
        x, y = P.middle([(p['x'], p['y']) for p in lamp['foot']])[0], lamp['box'][1]
        self.assertIn(f"outline. The middle of its foot is {100 * x / q['w']:.1f}% from the left edge of image 1, and its top is {100 * y / q['h']:.1f}% from the top edge. From", rows['floor-lamp'])
        # the armchair stands before the basket's foot: no x for it
        self.assertTrue(its['basket']['foot_hidden'])
        self.assertFalse(its['floor-lamp']['foot_hidden'])
        self.assertNotIn('middle of its foot', rows['basket'])
        self.assertIn(f"Its top is {100 * its['basket']['shapes'][0]['box'][1] / q['h']:.1f}% from the top edge of image 1.", rows['basket'])
        for r in rows.values():
            self.assertEqual(r.count('from the top edge') + r.count('Corner to corner'), 1)
        # a picture that is sent with a border: the shares are of what is sent
        i = dict(its['floor-lamp'])
        self.assertIn(f'is {100 * (x + 100) / 2248:.1f}% from the left edge', P.numbers(i, dict(w=2248, h=1152, pad=(100, 0))))
        self.assertIn(f'top is {100 * (y + 50) / 1252:.1f}%', P.numbers(i, dict(w=2048, h=1252, pad=(0, 50))))
        self.assertEqual(P.numbers(dict(i, mount='wall', kind='art'), dict(w=2048, h=1152)), '')
        # the foot out of the picture: no x
        out = dict(i, shapes=[dict(lamp, foot=[dict(p, x=p['x'] + 600) for p in lamp['foot']])])
        self.assertNotIn('foot', P.numbers(out, dict(w=2048, h=1152)))

    def test_the_second_try_says_each_thing_once(self):
        d = L.jdir('c1-nordic-one-seedream', 'measure.json')
        row = lambda n, kind, w, h, by=False, g='fail': dict(n=n, kind=kind, found=True, size_gate=g, gate=g, w_ratio=w, h_ratio=h, by_height=by)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        L.save(d, dict(gate='fail', outs=[], pieces=[row('2a', 'cushions', 1.237, 0.6), row('2b', 'cushions', 1.31, 1.0), row('3', 'floor-lamp', 1.5, 1.18, True)]))
        try:
            t = L.request('c1-nordic-one-seedream-a2')['text']
        finally:
            os.remove(d)
        self.assertEqual(re.findall(r'Item \d came out [\d.]+ times', t), ['Item 2 came out 1.31 times', 'Item 3 came out 1.18 times'])

    def test_only_what_leaves(self):
        q = L.request('c2-clean-seedream')
        self.assertEqual(q['stop'], [])
        self.assertEqual(len(q['images']), 2)
        self.assertNotIn('magenta', q['text'].lower())
        for o in q['plan']['outs']:
            self.assertIn(o['name'], q['text'])

    def test_what_must_never_be_sent(self):
        for bad in ('a {w} b', 'hello None', 'שלום', ''):
            self.assertTrue(P.problems(bad), bad)

    def test_a_document_without_its_places_stops(self):
        p = os.path.join(TMP, 'doc.md')
        with open(p, 'w') as f:
            f.write('## 3. x\n```\nImage 1 is a photo.\n```\n')
        with self.assertRaises(SystemExit):
            P.document(p)


class Pictures(unittest.TestCase):
    def test_a_phones_photo_leaves_its_metadata_behind(self):
        p = os.path.join(TMP, 'IMG_1.jpg')
        ex = Image.Exif()
        ex[0x0112] = 6  # held upright
        ex[0x010F] = 'SecretPhone'
        ex.get_ifd(0x8769)[0xA405] = 24
        ex.get_ifd(0x8825)[1] = 'N'
        Image.fromarray(np.random.default_rng(1).integers(0, 255, (1200, 1600, 3), np.uint8)).save(p, exif=ex)
        im, mm = L.open_photo(p)
        self.assertEqual(im.shape[:2], (1600, 1200))
        self.assertEqual(mm, 24)
        b = L.jpeg_bytes(im)
        self.assertTrue(L.jpeg_is_bare(b))
        self.assertNotIn(b'SecretPhone', b)
        self.assertFalse(L.jpeg_is_bare(open(p, 'rb').read()))
        self.assertFalse(L.jpeg_is_bare(b + b'more'))

    def test_an_error_does_not_name_the_file(self):
        p = os.path.join(TMP, 'the-cohens-living-room.heic')
        with open(p, 'wb') as f:
            f.write(b'not a picture')
        with self.assertRaises(SystemExit) as e:
            L.open_photo(p)
        self.assertNotIn('cohens', str(e.exception))

    def test_rooms_have_codes_and_never_the_repo(self):
        for bad in ('cohen', '../r1', 'r10', 'R1'):
            with self.assertRaises(SystemExit):
                L.rdir(bad)
        old = os.environ['DYR_WORK']
        os.environ['DYR_WORK'] = os.path.join(REPO, 'x')
        try:
            with self.assertRaises(SystemExit):
                L.work()
        finally:
            os.environ['DYR_WORK'] = old

    def test_what_a_provider_can_draw(self):
        for w, h, ratio, padded in ((2048, 1536, '4:3', False), (1536, 2048, '3:4', False), (2048, 1152, '16:9', False), (1152, 2048, '9:16', False), (922, 2048, '9:16', True), (2048, 1365, '3:2', False)):
            f = L.frame_for(w, h)
            self.assertEqual(f['ratio'], ratio)
            self.assertEqual(any(f['pad']), padded, (w, h))
            a, b = (int(v) for v in f['seedream'].split('x'))
            self.assertTrue(2_610_000 < a * b <= 4_624_220, f['seedream'])
            self.assertAlmostEqual((a / b) / ((w + 2 * f['pad'][0]) / (h + 2 * f['pad'][1])), 1, delta=0.01)


class Style(unittest.TestCase):
    """design check 2026-12-23, error 3: the style of a product is its card's own (style_scores), 7 or more for the chosen style"""

    def test_the_card_decides_and_not_the_folder_of_the_still(self):
        # the tube lamp's still lies in a japandi folder, and the page offers it as "near nordic": its card says nordic 6
        self.assertEqual(L.style_score(TUBE, 'nordic'), 6.0)
        self.assertNotIn(TUBE, L.styled('nordic'))
        self.assertIn(TUBE, L.styled('japandi'))
        self.assertIn(WHITE, L.styled('nordic'))
        # a card with no score for a style: not offered for it
        self.assertIsNone(L.style_score(WHITE, 'warm-modern'))
        self.assertNotIn(WHITE, L.styled('warm-modern'))
        self.assertEqual(L.styled('nordic', only=[WHITE, TUBE]), [WHITE])
        self.assertEqual(L.styled('nordic', [TUBE], [WHITE, TUBE]), sorted([WHITE, TUBE]))

    def test_a_plan_says_which_product_is_in_under_the_score(self):
        pl = L.plans('c1')['nordic']
        self.assertEqual([(i['kind'], i['style_score']) for i in pl['items'] if i.get('under')], [('floor-lamp', 6.0)])
        self.assertTrue(any('under 7' in n and 'master-designer' in n for n in pl['notes']))
        for i in pl['items']:
            self.assertTrue(i['style_score'] >= L.STYLE_MIN or i.get('under'), i['product_id'])
        self.assertIn('NOTE floor-lamp: nordic 6, under 7', run('plan', 'c1')[1])

    def test_without_a_name_and_a_reason_it_does_not_come_in(self):
        R = L.Room('c1')
        R.r = dict(R.r, allow=[], only=None)
        pl = L.plan_room(R, 'nordic')
        self.assertNotIn(TUBE, [i['product_id'] for i in pl['items']])
        for i in pl['items']:
            self.assertGreaterEqual(i['style_score'], L.STYLE_MIN, i['product_id'])
        # and a name without who and why is no name
        R = L.Room('c1')
        R.r = dict(R.r, allow=[dict(product_id=TUBE)])
        self.assertTrue(any('under 7' in x for x in L.plan_room(R, 'nordic')['stop']))


class Stills(unittest.TestCase):
    """2026-12-02 and REG1: only our own studio still, live or ready"""

    def test_a_still_that_may_not_go_stops_the_run(self):
        seen = {}
        for p, r in L.registry().items():
            if r['kind'] == 'still':
                seen.setdefault(r['status'], p)
        self.assertIsNone(L.still_problem(seen['live']))
        for s in ('rejected', 'superseded'):
            self.assertIn(s, L.still_problem(seen[s]))
        self.assertTrue(L.still_problem('site/web/public/media/products/x.webp'))
        self.assertTrue(L.still_problem('assets/renders/no-such.webp'))
        self.assertTrue(L.still_problem('assets/renders/living-room/warm-modern/fb13-2026-11-25/plate-PW.png'))

    def test_the_plan_stops_on_it(self):
        R = L.Room('c0')
        real = L.still_problem
        L.still_problem = lambda p: 'the registry says rejected (test)' if 'floor-lamp' in p else real(p)
        try:
            pl = L.plan_room(R, 'warm-modern')
        finally:
            L.still_problem = real
        self.assertTrue(any('rejected' in x for x in pl['stop']))


class Money(unittest.TestCase):
    """one ledger, one payment, one stop"""

    def setUp(self):
        for f in (os.environ['DYR_LEDGER'],):
            if os.path.exists(f):
                os.remove(f)
        self.sent = []
        self.real = L.send
        for j in (ONE, TWO):
            L.save(L.jdir(j, 'ok.json'), dict(look=L.request(j)['look'], by='test'))

    def tearDown(self):
        L.send = self.real

    def answer(self, what=None):
        raw = cv2.imencode('.png', L.fake(L.request(ONE)))[1].tobytes()

        def send(q):
            led = ledger()['jobs'][q['id']]
            self.assertEqual(led['state'], 'sending')  # written, with its cost, before the call
            self.assertGreater(led['cost_usd'], 0.09)
            self.sent.append(q['id'])
            if isinstance(what, Exception) and (what.__dict__.get('only') in (None, q['by'])):
                raise what
            return raw, {}, None
        L.send = send

    def go(self, jobs, cap='1', approve='FB136'):
        return run('run', '--jobs', jobs, '--approve', approve, '--cap-usd', cap)

    def test_off_by_default(self):
        self.answer()
        code, out = run('run', '--jobs', ONE)
        self.assertEqual((code, self.sent), (0, []))
        self.assertIn('no call was made', out)
        self.assertIsNone(ledger())

    def test_the_owners_word_and_a_cap(self):
        self.answer()
        for args in (dict(approve='FB137'), dict(cap='0'), dict(cap='5.01')):
            self.assertNotEqual(self.go(ONE, **args)[0], 0)
        self.assertEqual(self.sent, [])

    def test_not_before_the_designer(self):
        self.answer()
        os.remove(L.jdir(ONE, 'ok.json'))
        code, out = self.go(ONE)
        self.assertIn('master-designer', out)
        L.save(L.jdir(ONE, 'ok.json'), dict(look='of another guide', by='test'))
        self.assertIn('changed since', self.go(ONE)[1])
        self.assertEqual((code, self.sent), (1, []))

    def test_paid_once(self):
        self.answer()
        self.assertEqual(self.go(ONE)[0], 0)
        self.assertIn('paid already', self.go(ONE)[1])
        self.assertEqual(self.sent, [ONE])
        d = ledger()
        self.assertEqual(d['jobs'][ONE]['state'], 'generated')
        self.assertAlmostEqual(d['spent_usd'], d['jobs'][ONE]['est_usd'])
        self.assertTrue(os.path.exists(L.jdir(ONE, 'sheet.jpg')))

    def test_the_stop(self):
        self.answer()
        led = L.Ledger()
        led.set('c1-see-flash38', state='generated', cost_usd=4.62, account='google')
        code, out = self.go(ONE, cap='5')
        self.assertEqual((code, self.sent), (4, []))
        self.assertIn('4.70', out)
        led.set('c1-see-flash38', cost_usd=0.5)
        self.assertEqual(self.go(ONE, cap='0.55')[0], 4)  # the cap of this run is lower
        self.assertEqual(self.sent, [])

    def test_a_crash_is_not_sent_again(self):
        def send(q):
            self.sent.append(q['id'])
            raise KeyboardInterrupt
        L.send = send
        with self.assertRaises(KeyboardInterrupt):
            self.go(ONE)
        self.answer()
        self.assertIn('settle it first', self.go(ONE)[1])
        self.assertEqual(self.sent, [ONE])
        self.assertGreater(ledger()['spent_usd'], 0.09)
        run('settle', ONE, '--billed', 'no')
        self.assertEqual(ledger()['spent_usd'], 0)
        self.assertEqual(self.go(ONE)[0], 0)

    def test_no_credit_stops_that_provider_only(self):
        for code, msg in ((429, 'Your prepayment credits are depleted.'), (400, 'AccountOverdueError: balance'), (402, 'x')):
            self.setUp()
            e = L.judge(code, msg)
            self.assertTrue(e.stop, msg)
            e.only = 'gemini'
            self.answer(e)
            out = self.go(f'{ONE},{TWO}')[1]
            self.assertEqual(self.sent, [ONE, TWO])  # once each: nothing is tried again
            d = ledger()
            self.assertEqual(list(d['stopped']), ['google'])
            self.assertEqual(d['jobs'][ONE]['cost_usd'], 0)
            self.assertEqual(d['jobs'][TWO]['state'], 'generated')
            self.assertIn('credit or quota', out)
            self.assertIn('is stopped', self.go(ONE)[1])
            self.assertEqual(self.sent, [ONE, TWO])
            run('resume', 'google')
            self.assertEqual(ledger()['stopped'], {})

    def test_an_end_nobody_saw_counts(self):
        self.answer(L.judge(503, 'try later'))
        self.go(ONE)
        d = ledger()
        self.assertEqual(d['jobs'][ONE]['state'], 'unknown')
        self.assertGreater(d['spent_usd'], 0.09)
        self.assertIn('settle', self.go(ONE)[1])
        self.assertEqual(self.sent, [ONE])

    def test_two_passes(self):
        first, second = 'c1-clean-gemini', 'c1-nordic-place-gemini'
        text = L.request('c1-nordic-one-gemini')['text']
        self.assertIn('cyan stripes', text)
        self.assertNotIn(P.ONE_PASS[1][0], text)
        for j in (first, second):
            q = L.request(j)
            L.save(L.jdir(j, 'ok.json'), dict(look=q['look'], by='test'))

        def send(q):
            self.sent.append(q['id'])
            return cv2.imencode('.png', L.fake(q, ghost=0.3 if q['mode'] == 'clean' else 0))[1].tobytes(), {}, None
        L.send = send
        self.assertIn('waits for ' + first, self.go(second)[1])
        self.go(f'{first},{second}')
        self.assertEqual(self.sent, [first])  # a third of the old things is left: nothing is built on it
        self.assertEqual(ledger()['jobs'][first]['result']['gate'], 'fail')
        self.assertIn('its gate failed', self.go(second)[1])
        run('accept', first, '--by', 'test')
        self.go(second)
        self.assertEqual(self.sent, [first, second])
        r = json.load(open(L.jdir(second, 'measure.json')))
        self.assertEqual((r['against'], r['outside_px_changed']), ('clean pass', 0))

    def test_the_sizes_of_the_plan(self):
        for room, style in (('c0', 'warm-modern'), ('c1', 'nordic')):  # by the marks alone, against the true camera
            pl = L.plans(room)[style]
            for i in pl['items']:
                for a, b in zip(i['shapes'], i['true_shapes']):
                    self.assertAlmostEqual(a['box'][3] / b['box'][3], 1, delta=0.02, msg=i['kind'])
            self.assertEqual(sorted(x for i in pl['items'] for x in i['replaces']), [o['id'] for o in pl['outs'] if o['action'] == 'replace'])

    def test_two_runs_at_once(self):
        self.answer()
        with L.locked(os.environ['DYR_LEDGER']):
            self.assertIn('another run', self.go(ONE)[1])
        self.assertEqual(self.sent, [])

    def test_the_ledger_says_nothing_of_the_home(self):
        self.answer()
        self.go(ONE)
        s = open(os.environ['DYR_LEDGER']).read()
        for x in (TMP, 'work.jpg', 'armchair', 'Image 1', 'image-1'):
            self.assertNotIn(x, s)

    def test_errors_hide_keys(self):
        os.environ['GEMINI_API_KEY'], old = 'k' * 39, os.environ.get('GEMINI_API_KEY')
        try:
            s = L.hide('bad key ' + 'k' * 39 + ' of account 1234567890 ' + 'A' * 300)
        finally:
            os.environ.pop('GEMINI_API_KEY') if old is None else os.environ.__setitem__('GEMINI_API_KEY', old)
        self.assertNotIn('kkk', s)
        self.assertNotIn('1234567890', s)
        self.assertNotIn('AAAA', s)

    def test_what_google_gets(self):
        b = L.gemini_body(L.request(ONE))
        self.assertIs(b['store'], False)  # the default keeps a request 55 days
        self.assertEqual(b['response_format'], dict(type='image', aspect_ratio='16:9', image_size='2K'))
        self.assertEqual(len(b['input']), 1 + len(L.request(ONE)['images']))
        s = L.gemini_body(L.request('c0-see-flash38'))
        self.assertIs(s['store'], False)
        sent = s['response_format']['schema']
        self.assertEqual(sent, D.sent_schema())
        # no bounded list inside a bounded list, and no range of numbers: Google refused that schema (HTTP 400, too many states)
        flat = json.dumps(sent)
        self.assertNotIn('minimum', flat)
        self.assertNotIn('maximum', flat)
        self.assertEqual(sorted(set(re.findall(r'"maxItems": (\d+)', flat))), ['2', '4'])
        self.assertEqual(sent['properties']['objects']['items']['properties']['kind']['enum'], D.KINDS)
        self.assertEqual(sent['required'], D.SCHEMA['required'])
        self.assertIn('maxItems', json.dumps(D.SCHEMA['properties']['objects']))  # the whole contract stays written down

    def test_only_the_owners_rooms_are_purged(self):
        self.assertNotEqual(run('purge', 'c0', '--yes')[0], 0)
        self.assertTrue(os.path.exists(L.rdir('c0', 'room.json')))


class Reading(unittest.TestCase):
    """the numbers, on made-up results whose errors are known"""

    def test_sizes_the_room_and_the_photo_back(self):
        for size in (1.0, 1.2):
            q = L.request(TWO)
            r = L.read_result(TWO, L.fake(q, size), os.path.join(TMP, f'r{size}'))
            got = {p['kind']: p for p in r['pieces']}
            for k in ('basket', 'floor-lamp'):
                self.assertAlmostEqual(got[k]['h_ratio'], size, delta=0.05, msg=k)
                self.assertAlmostEqual(got[k]['w_ratio'], size, delta=0.09, msg=k)
                self.assertEqual(got[k]['gate'], 'pass' if size == 1 else 'fail')
            self.assertEqual(r['align']['gate'], 'pass')
            self.assertLess(r['room']['dE_median'], 1)
            self.assertEqual(r['outside_px_changed'], 0)  # spec 7.4
            if size == 1.2:  # and the code brings it back to its size
                f = next(x for x in r['finish'] if x.get('n') == got['floor-lamp']['n'])
                self.assertAlmostEqual(f['after']['h_ratio'], 1, delta=0.05)

    def test_a_moved_picture_and_a_changed_room(self):
        q = L.request(TWO)
        R = L.Room('c0')
        im = cv2.resize(L.fake(q), (R.w, R.h), interpolation=cv2.INTER_AREA)
        ps = L.pieces_of(q['plan'])
        moved = cv2.warpAffine(im, np.float32([[1.03, 0, -20], [0, 1.03, -14]]), (R.w, R.h), borderMode=cv2.BORDER_REFLECT)
        self.assertEqual(M.measure(R.photo, moved, ps, [], 'left')[0]['align']['gate'], 'fail')
        cv2.rectangle(im, (1750, 200), (1880, 330), (40, 60, 160), -1)
        rec, _ = M.measure(R.photo, im, ps, [], 'left')
        self.assertTrue(any(abs(b['box'][0] - 1750) < 12 for b in rec['room']['changed']))
        cv2.rectangle(im, (1500, 100), (1600, 104), (168, 0, 255), -1)
        self.assertEqual(M.measure(R.photo, im, ps, [], 'left')[0]['magenta']['gate'], 'fail')

    def test_what_had_to_leave(self):
        q = L.request('c2-clean-gemini')
        for ghost, gate in ((0.0, 'pass'), (0.3, 'fail')):
            r = L.read_result('c2-clean-gemini', L.fake(q, ghost=ghost), os.path.join(TMP, f'g{ghost}'))
            self.assertEqual(r['gate'], gate)
            for o in r['outs']:
                self.assertAlmostEqual(o['ghost'], ghost, delta=0.05)
            self.assertEqual(r['outside_px_changed'], 0)

    def test_de00(self):  # Sharma, Wu and Dalal 2005, pairs 1, 7, 13, 17, 25
        for p, q, d in (((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 0, 0), (50, -1, 2), 2.3669), ((50, -0.001, 2.49), (50, 0.0011, -2.49), 4.7461), ((50, 2.5, 0), (73, 25, -18), 27.1492),
                        ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644)):
            self.assertAlmostEqual(float(M.de00(np.array([p]), np.array([q]))[0]), d, places=3)


def drawn(size=1.0, tone=False, hard=False, cord=False, warm=False, seed=5):
    """A made-up one-pass result of c1 whose every size is known, as a model that obeys would give it: the truth where the 8 old
    things stood, and the plan's 4 pieces drawn as plain shapes `size` times their outlines, each standing where it was asked
    for. The cushions are pale checked squares on the pale sofa, the basket a pale ribbed body, the lamp a lit white tube on
    three dark legs, and it lights the wall around it. tone: the whole picture darker, with more contrast, a little warmer
    (Seedream's). hard: a dark shadow of the lamp with a sharp rim on the wall. cord: a thin black line from the lamp to the
    floor. warm: the whole wall made warm, far past the lamp."""
    R, pl = L.Room('c1'), L.request('c1-nordic-one-seedream')['plan']
    old = np.any([R.mask(o) for o in pl['outs']], 0)
    a = M.blur(M.near(old, 14).astype(np.float32), 4)[..., None]
    im = R.photo * (1 - a) + R.truth * a
    yy, xx = np.mgrid[:R.h, :R.w].astype(np.float32)
    put = lambda im, m, col: im * (1 - m[..., None]) + col * m[..., None]
    if warm:
        g = M.blur(((xx > 700) & (yy < 620)).astype(np.float32), 25)[..., None]
        im = im * (1 + g * np.float32([-0.10, 0.02, 0.12]))
    for p in L.pieces_of(pl):
        x, y, w, h = p['box']
        w2, h2 = w * size, h * size
        if p.get('lamp'):  # it stands on the floor: its foot stays, its top moves
            cx, y1 = x + w / 2, y + h
            y0, tw, th = y1 - h2, 0.6 * w2, 0.72 * h2
            g = np.exp(-(((xx - cx) / (1.1 * w2)) ** 2 + ((yy - (y0 + th / 2)) / (0.55 * h2)) ** 2))
            im = im * (1 + g[..., None] * np.float32([0.08, 0.16, 0.24]))
            if hard:
                sh = np.zeros((R.h, R.w), np.float32)
                cv2.fillPoly(sh, [np.int32([[cx + 0.9 * w2, y0 + 0.1 * h2], [cx + 2.0 * w2, y0 + 0.18 * h2], [cx + 2.0 * w2, y0 + 0.8 * h2], [cx + 0.9 * w2, y0 + 0.75 * h2]])], 1)
                im = im * (1 - 0.5 * M.blur(sh, 1.2)[..., None])
            legs, t = np.zeros((R.h, R.w), np.float32), max(5, int(round(0.09 * w2)))
            for fx in (-0.46, 0.0, 0.46):  # three legs from under the shade, each from its own point
                cv2.line(legs, (int(round(cx + 0.45 * fx * w2)), int(round(y0 + th - 2))), (int(round(cx + fx * w2)), int(round(y1 - t / 2))), 1, t, cv2.LINE_AA)
            im = put(im, legs, np.float32([28, 40, 62]))
            if cord:
                line = np.zeros((R.h, R.w), np.float32)
                pts = [[cx + 0.12 * w2, y0 + th + 0.1 * (h2 - th)], [cx + 0.3 * w2, y1 - 0.35 * (h2 - th)], [cx + 0.62 * w2, y1 - 0.06 * (h2 - th)]]
                cv2.polylines(line, [np.int32(np.round(pts))], False, 1, 2, cv2.LINE_AA)
                im = put(im, line * (legs < 0.5), np.float32([12, 12, 12]))
            tube = np.zeros((R.h, R.w), np.float32)
            cv2.rectangle(tube, (int(round(cx - tw / 2)), int(round(y0))), (int(round(cx + tw / 2)), int(round(y0 + th))), 1, -1)
            im = put(im, M.blur(tube, 0.7), np.float32([238, 248, 254]) - 22 * np.clip((yy - (y0 + 0.6 * th)) / (0.4 * th), 0, 1)[..., None])  # dim at its foot
            continue
        cx, cy = x + w / 2, (y + h - h2 / 2) if p['mount'] == 'floor' else y + h / 2
        m = (np.abs((xx - cx) / (w2 / 2)) ** 5 + np.abs((yy - cy) / (h2 / 2)) ** 5 <= 1).astype(np.float32)
        sh = M.blur(np.roll(m, (int(0.05 * h2), int(0.04 * w2)), (0, 1)), 0.06 * h2)[..., None]
        im = im * (1 - 0.22 * sh)
        if p['kind'] == 'cushions':
            col = np.float32([214, 226, 236]) + 6 * (((xx // 7 + yy // 7) % 2) - 0.5)[..., None] - 16 * ((xx - cx) / w2)[..., None]
        else:
            col = np.float32([196, 214, 228]) + 5 * np.sin(yy / 2.5)[..., None] - 14 * ((xx - cx) / w2)[..., None]
        im = put(im, M.blur(m, 0.7), col)
    if tone:
        l = M.lab(np.clip(im, 0, 255))
        l[..., 0] = l[..., 0] - 7 + 0.09 * (l[..., 0] - 50)
        l[..., 2] += 1.5
        im = cv2.cvtColor(l, cv2.COLOR_Lab2BGR) * 255
    return np.clip(im + np.random.default_rng(seed).normal(0, 1.2, im.shape), 0, 255).astype(np.uint8)


class Fixes(unittest.TestCase):
    """DYR-R1 after the first paid run (2026-12-23): one tone for the whole result, a paste that follows the change, sizes read in
    one pass, the guide's leftovers as a hard gate, and what nobody asked for as a remark. On made-up results of c1 whose
    errors are known; the truth is not given where a visitor's room would have none"""

    @classmethod
    def setUpClass(cls):
        cls.R = R = L.Room('c1')
        pl = L.request('c1-nordic-one-seedream')['plan']
        cls.ps, cls.outs = L.pieces_of(pl), [dict(o, mask=R.mask(o)) for o in pl['outs']]
        read = lambda im, truth=None: M.measure(R.photo, im, cls.ps, cls.outs, R.r['light'], truth=truth)
        cls.plain, cls.big = read(drawn())[0], read(drawn(1.25))[0]
        cls.rec, cls.st = read(drawn(tone=True, hard=True, cord=True), R.truth)
        cls.final, _ = M.finish(R.photo, cls.st, cls.ps, cls.rec['pieces'], cls.outs)

    def test_one_curve_brings_the_tone_home(self):
        r = self.rec
        self.assertGreater(r['room']['dE_median_as_it_came'], 2.5)  # as Seedream's came: 2.8
        self.assertLess(r['room']['dE_median'], 1.0)
        self.assertEqual((r['tone']['gate'], r['room']['gate']), ('pass', 'pass'))
        self.assertGreater(r['tone']['dark_dL'], 5)  # it came darker, most of all in the dark
        # one curve of colour, nothing of place: a thing gets the room's correction and none of its own
        self.assertTrue(np.array_equal(self.st['toned'], M.toned_by(self.st['warped'], r['tone']['curve'])))
        flat = M.toned_by(np.full((40, 60, 3), (150, 160, 170), np.uint8), r['tone']['curve'])
        self.assertLess(float(flat.reshape(-1, 3).std(0).max()), 0.05)
        # and what was read under it is still right
        for p in r['pieces']:
            self.assertAlmostEqual(p['h_ratio'], 1.0, delta=0.08, msg=p['n'])
        # a result too far in tone to be this photo fails
        dark = (drawn().astype(np.float32) * 0.55).astype(np.uint8)
        self.assertEqual(M.tone_of(self.R.photo, dark, np.ones(dark.shape[:2], bool))[1]['gate'], 'fail')

    def test_sizes_in_one_pass(self):
        self.assertEqual(self.plain['against'], 'the photo alone')
        for rec, size in ((self.plain, 1.0), (self.big, 1.25)):
            for p in rec['pieces']:
                self.assertTrue(p['found'] and p['sure'], (size, p['n'], p.get('why')))
                if p['kind'] != 'floor-lamp':  # a tall lamp is held to its height: thin legs and its own light make its width the least sure
                    self.assertAlmostEqual(p['w_ratio'], size, delta=0.08, msg=(size, p['n']))
                self.assertAlmostEqual(p['h_ratio'], size, delta=0.08, msg=(size, p['n']))
                self.assertEqual(p['gate'], 'pass' if size == 1.0 else 'fail', (size, p['n']))
        # the lamp is read by its light, and its light on the wall is not the lamp
        lamp = next(p for p in self.plain['pieces'] if p['kind'] == 'floor-lamp')
        self.assertEqual(lamp['by'], 'its light')
        self.assertEqual([f for f in self.plain['fails'] if f.startswith('size')], [])
        self.assertEqual(sorted(f for f in self.big['fails'] if f.startswith('size')), ['size 1', 'size 2a', 'size 2b', 'size 3'])

    def test_a_piece_beside_its_place_is_said(self):
        def left(p, d):  # asked for so many px to the left of where it is drawn
            return dict(p, box=[p['box'][0] - d] + list(p['box'][1:]), **{k: [[x - d, y] for x, y in p[k]] for k in ('face', 'foot')}) if p.get('lamp') else p
        read = lambda d: M.measure(self.R.photo, drawn(), [left(p, d * p['box'][2]) for p in self.ps], self.outs, self.R.r['light'])[0]
        far = read(0.9)  # 27 cm, over 25: it fails for its place, and not for its size
        self.assertEqual([f for f in far['fails'] if f[:4] in ('size', 'plac')], ['place 3'])
        rec = read(0.5)
        lamp = next(p for p in rec['pieces'] if p['kind'] == 'floor-lamp')
        self.assertEqual((lamp['gate'], lamp['size_gate'], lamp['place']['gate']), ('eye', 'pass', 'eye'))  # 15 cm: a remark
        self.assertNotIn('place 3', rec['fails'])
        self.assertAlmostEqual(lamp['moved_px'][0], 0.5 * lamp['box'][2], delta=10)
        self.assertAlmostEqual(lamp['h_ratio'], 1.0, delta=0.08)
        self.assertTrue(any('to the right of its place' in e for e in rec['eye']))

    def test_what_nobody_asked_for(self):
        self.assertEqual(self.plain['unasked'], [])
        what = [u['what'] for u in self.rec['unasked']]
        self.assertTrue(any('hard' in w for w in what), what)
        self.assertTrue(any('cord' in w for w in what), what)
        self.assertEqual(sum('not asked for' in e for e in self.rec['eye']), len(what))  # a remark for the eye
        self.assertFalse(any('unasked' in f or 'asked' in f for f in self.rec['fails']))  # never a gate

    def test_the_paste_follows_the_change(self):
        R, st, final = self.R, self.st, self.final
        self.assertEqual(M.outside_same(R.photo, final, st), 0)  # spec 7.4
        self.assertEqual(M.straight_seams(R.photo, st['toned'], final), 0)
        # the check has teeth: the result pasted inside rectangles, as the tool did before, is cut in straight lines
        box = np.any([M.box_mask(R.photo.shape, (t['box'][0] - 12, t['box'][1] - 12, t['box'][2] + 24, t['box'][3] + 24)) for t in self.ps + self.outs], 0)
        rect = np.where(box[..., None], np.clip(st['toned'], 0, 255), R.photo).astype(np.uint8)
        self.assertGreater(M.straight_seams(R.photo, st['toned'], rect), 400)
        toned = np.clip(np.round(st['toned']), 0, 255).astype(np.uint8)
        # no piece is cut, not by a step and not at all: inside it the picture is the result's
        for m in st['masks']:
            self.assertLess(float(np.abs(final.astype(int) - toned.astype(int)).max(2)[m].mean()), 0.6)
        # nothing of an old thing is left beside its place: there the picture is the result's too, shadow and all
        old = M.near(np.any([o['mask'] for o in self.outs], 0), 9)
        self.assertLess(float(np.percentile(M.change(final, toned)[old], 99)), 2.0)
        # and the lamp's hard shadow, a real change beside what was planned, came whole
        hard = next(u for u in self.rec['unasked'] if 'hard' in u['what'])['box']
        x, y, w, h = hard
        self.assertLess(float(np.percentile(M.change(final, toned)[y:y + h, x:x + w], 99)), 2.0)

    def test_a_change_that_runs_on_fails(self):
        rec, st = M.measure(self.R.photo, drawn(warm=True), self.ps, self.outs, self.R.r['light'])
        self.assertEqual(rec['reach']['gate'], 'fail')
        self.assertIn('reach', rec['fails'])
        self.assertGreater(rec['reach']['past_of_picture'], 0.05)
        self.assertEqual(self.rec['reach']['gate'], 'pass')  # a lamp's own light and shadow are its neighbourhood

    def test_the_guide_left_behind(self):
        R = self.R
        clean = drawn()
        self.assertEqual(M.magenta(R.photo, clean), dict(px=0, marks=[], gate='pass'))
        x, y, w, h = (int(v) for v in self.ps[1]['box'])
        for name, colour, draw in (('the outline of a piece, thin and pale', L.IN, lambda g: cv2.rectangle(g, (x, y), (x + w, y + h), 1, 3)),
                                   ('the stripes over a thing that left', L.OUT, lambda g: [cv2.line(g, (120 + 12 * k, 700), (160 + 12 * k, 760), 1, 4) for k in range(6)])):
            g = np.zeros(clean.shape[:2], np.float32)
            draw(g)
            left = (clean * (1 - 0.6 * g[..., None]) + np.float32(colour) * 0.6 * g[..., None]).astype(np.uint8)  # at 60% over the picture
            r = M.magenta(R.photo, left)
            self.assertEqual(r['gate'], 'fail', name)
            self.assertGreater(r['px'], 300, name)
            # the photo's own pink or turquoise thing, still where it was, is not a mark of ours
            own = (R.photo * (1 - 0.6 * g[..., None]) + np.float32(colour) * 0.6 * g[..., None]).astype(np.uint8)
            self.assertEqual(M.magenta(own, left)['gate'], 'pass', name)
        rec, _ = M.measure(R.photo, left, self.ps, self.outs, R.r['light'])
        self.assertIn('magenta', rec['fails'])  # a hard gate of the whole reading


class Places(unittest.TestCase):
    """r1-prompt 10.2 and 10.3 (master-designer, 2026-12-23): how far beside its place, in cm, and what may not be covered"""

    def piece(self, mount, kind, box, k, **o):
        x, y, w, h = box
        return dict(n='1', mount=mount, kind=kind, box=box, px_cm=k, face=[[x, y + h], [x + w, y + h], [x + w, y], [x, y]], foot=None, **o)

    def at(self, p, dx=0, dy=0):
        x, y, w, h = p['box']
        b = [int(x + dx), int(y + dy), int(w), int(h)]
        return M.place_of(M.box_mask((1152, 2048), b), b, p, 1152)

    def test_the_thresholds(self):
        k = 4.0
        for mount, kind, cms in (('floor', 'basket', (9, 11, 24, 26)), ('textile', 'cushions', (7, 9, 14, 16)), ('surface', 'vase', (4, 6, 9, 11)), ('wall', 'art', (2, 4, 7, 9))):
            p = self.piece(mount, kind, [800, 500, 160, 160], k)
            for sign in (1, -1):
                self.assertEqual([self.at(p, dx=sign * c * k)['gate'] for c in cms], ['pass', 'eye', 'eye', 'fail'], kind)
                if mount != 'floor':
                    self.assertEqual([self.at(p, dy=sign * c * k)['gate'] for c in cms], ['pass', 'eye', 'eye', 'fail'], kind)
        p = self.piece('floor', 'basket', [800, 500, 160, 160], k)
        self.assertEqual([self.at(p, dy=d)['gate'] for d in (11, -11, 13, -22, 25, -25)], ['pass', 'pass', 'eye', 'eye', 'fail', 'fail'])  # 1% is 11.5 px
        self.assertEqual(self.at(p, dx=-60)['cm'][0], -15)
        self.assertIn('15 cm to the left of its place', self.at(p, dx=-60)['why'])
        # what is read from its seen part only is never failed for its place
        self.assertEqual(self.at(dict(p, hidden=True), dx=200)['gate'], 'eye')

    def test_the_foot_is_the_place(self):
        p = self.piece('floor', 'basket', [800, 500, 160, 160], 4.0)
        p['foot'] = [[800, 660], [960, 660], [1040, 640], [880, 640]]  # its depth runs to the right
        mid = P.middle(p['foot'])[0]
        self.assertGreater(mid, 890)
        self.assertAlmostEqual(self.at(p, dx=mid - 880)['cm'][0], 0, delta=0.3)  # (whole px)
        self.assertEqual([self.at(dict(p, foot_hidden=True), dx=d)['cm'][0] for d in (0, mid - 880)], [0, 0])

    def test_a_tilted_cushion_is_as_wide_as_its_edge(self):
        for deg in (0, 12, -20):
            m = np.zeros((400, 400), np.uint8)
            cv2.fillPoly(m, [np.int32(np.round(cv2.boxPoints(((200, 200), (180, 170), deg))))], 1)
            w, tilt = M.corners(m > 0, M.extent(m > 0))
            self.assertAlmostEqual(w, 181, delta=3, msg=deg)
            self.assertAlmostEqual(tilt, abs(deg), delta=1.5)

    def test_a_piece_over_a_thing_that_stays(self):
        a = np.full((600, 800, 3), 200, np.uint8)
        cv2.rectangle(a, (400, 300), (500, 450), (60, 90, 40), -1)  # a planter that stays
        stay = lambda **o: [dict(dict(id=9, kind='planter', mask=M.box_mask(a.shape, [400, 300, 101, 151]), exact=True), **o)]
        none = np.zeros(a.shape[:2], bool)
        p = self.piece('floor', 'floor-lamp', [250, 100, 100, 380], 4.0)
        def over(x, stays, mount='floor', behind=False):
            b, m = a.copy(), M.box_mask(a.shape, [x, 100, 100, 380])
            b[m] = (240, 245, 250)
            if behind:
                b[stays[0]['mask']] = a[stays[0]['mask']]
            return [c['gate'] for c in M.hides(a, b, m, dict(p, mount=mount), stays, none)]
        self.assertEqual(over(280, stay()), [])
        self.assertEqual(over(330, stay()), ['fail'])  # 20 cm aside alone would be a remark
        self.assertEqual(over(330, stay(), behind=True), [])  # the thing that stays stands in front, as it should
        self.assertEqual(over(330, stay(exact=False)), ['eye'])
        self.assertEqual(over(330, stay(kind='rug')), [])
        self.assertEqual(over(330, stay(kind='sofa')), ['fail'])
        self.assertEqual(over(330, stay(kind='sofa'), 'textile'), [])


class Finding(unittest.TestCase):
    """the diagnosis, on an answer made of the truth"""

    def answer(self, miss=0):
        R = L.Room('c2')
        objs = []
        for o in R.objects:
            x, y, w, h = o['box']
            cs, _ = cv2.findContours(R.mask(o).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            c = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 4, True)[:, 0]
            objs.append(dict(kind=o['kind'], name=o['name'], box=[round(1000 * v) for v in (y, x, y + h, x + w)], mask=[[round(1000 * p[1] / R.h), round(1000 * p[0] / R.w)] for p in c], hidden=False, sure=90))
        return R, dict(photo='ok', room='work', objects=objs[miss:], reference=None, wall=None, light='left', windows=[], floor='wood', free=[], anchors=[])

    def test_the_score(self):
        R, a = self.answer()
        self.assertEqual(D.check(a), [])
        s = D.score(a, R.photo, R.r, R.masks)
        self.assertEqual((s['recall'], s['kind_right'], s['gate']), (1.0, 1.0, 'pass'))
        self.assertGreater(s['box_iou'], 0.9)
        self.assertGreater(s['mask_iou'], 0.8)
        json.dumps(s)  # a record that cannot be written is a paid answer nobody reads
        R, a = self.answer(miss=6)
        self.assertEqual(D.score(a, R.photo, R.r, R.masks)['gate'], 'fail')

    def test_a_broken_answer(self):
        for bad in ({}, dict(objects=[dict(kind='sofa')]), []):
            self.assertTrue(D.check(bad))

    def test_the_marks_come_ready(self):
        R, a = self.answer()
        objs, masks = D.objects_of(a, R.photo)
        act = {o['kind']: o['action'] for o in objs}
        self.assertEqual((act['table'], act['small'], act['vase'], act['rug'], act['planter']), ('keep', 'remove', 'replace', 'keep', 'keep'))
        self.assertEqual(set(masks), {o['id'] for o in objs})

    def test_the_kinds_are_the_pages(self):
        t = open(os.path.join(REPO, 'site', 'shared', 'src', 'room-design', 'types.ts')).read()
        m = re.search(r'OBJECT_KINDS = \[(.*?)\]', t, re.S)
        if not m:
            self.skipTest('the page does not name its kinds yet')
        self.assertEqual(sorted(re.findall(r"'([\w-]+)'", m.group(1))), sorted(D.KINDS))


if __name__ == '__main__':
    unittest.main(verbosity=1, warnings='ignore')
