#!/usr/bin/env python3
"""Tests of the "design your room" pilot (DYR-R1). No network: the one place a call leaves from (pilot.send) is replaced, and any
socket fails the test.

    python3 scripts/room-design/test_pilot.py        about four minutes; writes only in a temporary folder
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
        for name in ('PLACE', 'EXTRA', 'LIGHT', 'ROOM', 'AGAIN'):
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
