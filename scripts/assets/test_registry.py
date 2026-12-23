#!/usr/bin/env python3
"""Short tests of the registry (REG1): the port against the tour's own pins, every file once, the pointers, the plans, the D1 schema.

    python3 scripts/assets/test_registry.py        (no network, no writes; about 15 seconds after a build)
"""
import collections
import contextlib
import io
import json
import os
import re
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry as G  # noqa: E402
import tourfiles as T  # noqa: E402


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = G.main(list(argv))
    return code, out.getvalue()


class Port(unittest.TestCase):
    """tourfiles.py reads what the site reads"""

    @classmethod
    def setUpClass(cls):
        cls.frames = T.frames()

    def test_pins(self):
        n = 0
        for f in self.frames:
            if f['pin']:
                n += 1
                self.assertEqual(set(T.pin_files(f['pin'])), set(f['files']), f['cfg'])
        self.assertGreaterEqual(n, 12)

    def test_every_file_exists(self):
        self.assertEqual([p for f in self.frames for p in f['files'] if not T.exists(p)], [])

    def test_against_the_built_tour(self):
        """the options of every slot are the options of the site's last build (skipped when site/.generated is not there or is older)"""
        gen = 'site/.generated/tour.living-room.warm-modern.json'
        if not T.exists(gen):
            self.skipTest('no site/.generated')
        bad = []
        for f in self.frames:
            n = os.path.basename(f['cfg']).replace('living-room-m0w', 'living-room')
            g = f'site/.generated/tour.{n}'
            if not T.exists(g) or os.path.getmtime(T.R(g)) < os.path.getmtime(T.R(f['cfg'])):
                continue
            slots = {s['id']: s for s in T.fresh(g)['slots']}
            for tid, s in f['slots'].items():
                a = [o['product'] for o in s['options']]
                b = [o.get('variant') for o in slots.get(tid, {}).get('options', [])]
                if b and b != [None] and not a[0].startswith('print:') and a != b:
                    bad.append((n, tid, a, b))
        self.assertEqual(bad, [])


class Written(unittest.TestCase):
    """data/registry as it is on the disk"""

    @classmethod
    def setUpClass(cls):
        cls.a = G.read_assets()
        cls.files, _ = G.scan_disk()
        cls.idx = T.fresh(f'{G.OUT}/index.json')

    def test_every_file_once(self):
        self.assertEqual(sum(x['n'] for x in self.a.values()), len(self.files))
        self.assertEqual(sum(x['bytes'] for x in self.a.values()), sum(self.files.values()))
        rows = [f'{d}/{r[0]}' for d, rs in T.fresh(f'{G.OUT}/assets.json')['dirs'].items() for r in rs]
        self.assertEqual(len(rows), len(set(rows)))
        self.assertEqual(sum(v['files'] for v in self.idx['status'].values()), len(self.files))

    def test_status_and_evidence(self):
        for p, x in self.a.items():
            self.assertIn(x['s'], G.STATUSES, p)
            self.assertTrue(x['ev'], p)
            if x['s'] == 'live':
                self.assertTrue(x['role'], p)
            if x['by'] and x['s'] == 'superseded':
                self.assertTrue(T.exists(x['by']), (p, x['by']))
                b = self.a.get(x['by']) or {}
                self.assertTrue(b.get('s') != 'rejected' or ' hide: ' in b['ev'] or 'studio-exclude' in b['ev'], (p, x['by']))  # hidden by the site until a retake

    def test_all_that_the_tour_names_is_live(self):
        bad = []
        ex = {x['file'] for x in T.excludes() if x.get('file')}
        for n in sorted(os.listdir(T.R(T.TOUR))):
            if not n.endswith('.json'):
                continue
            o = T.fresh(f'{T.TOUR}/{n}')
            if isinstance(o, dict):
                o.pop('note', None)
            for p in set(re.findall(r'assets/[\w./@+-]+\.\w+', json.dumps(o))):
                if p in self.a and self.a[p]['s'] != 'live' and p not in ex:
                    bad.append((n, p, self.a[p]['s']))
        self.assertEqual(bad, [])

    def test_cleanup_is_safe(self):
        c = T.fresh(f'{G.OUT}/cleanup-candidates.json')
        for r in c['safe']['rows']:
            self.assertIn(self.a[r['path']]['s'], ('superseded', 'rejected'))
        for r in c['after_manifests']['rows']:
            self.assertIn(self.a[r[0]]['s'], ('superseded', 'rejected'))
        self.assertEqual(c['safe']['files'], len(c['safe']['rows']))
        man = {x['path'] for x in T.fresh('assets/manifest.json')['assets']}
        self.assertFalse(man & {r['path'] for r in c['safe']['rows']})

    def test_size(self):
        n = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(T.R(G.OUT)) for f in fs)
        self.assertLess(n, 10e6)

    def test_seed_loads_into_the_schema(self):
        db = sqlite3.connect(':memory:')
        db.execute('PRAGMA foreign_keys = ON')
        db.executescript('CREATE TABLE rooms (id TEXT PRIMARY KEY); CREATE TABLE products (id TEXT PRIMARY KEY);')
        db.executescript(G.text('docs/ops/registry-d1-schema.sql'))
        s = T.fresh(f'{G.OUT}/d1-seed.json')['tables']
        for t in ('asset_status', 'frames', 'layers', 'stills', 'fixtures'):
            c = s[t]['columns']
            db.executemany(f"INSERT INTO {t} ({', '.join(c)}) VALUES ({', '.join('?' * len(c))})", s[t]['rows'])
            self.assertEqual(db.execute(f'SELECT count(*) FROM {t}').fetchone()[0], self.idx['d1_seed_rows'][t])
        self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
        self.assertGreater(db.execute("SELECT count(*) FROM v_slot_progress WHERE state = 'full'").fetchone()[0], 0)


class Commands(unittest.TestCase):
    def test_where_and_plans_write_nothing(self):
        before = {f: os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(T.R(G.OUT)) for f in fs}
        S = G.styles_on_disk()
        h = next(t for t in G.walk_options(S) if t[6]['status'] == 'live' and t[6]['n'] == 1 and t[6]['card'] and not t[6].get('by_code'))
        code, out = run('where', h[6]['card'])
        self.assertEqual(code, 0)
        self.assertIn(f'{h[0]}/{h[1]}/{h[2]}', out)
        code, out = run('swap-plan', h[4], h[6]['card'], 'no-such-card', '--style', h[0])
        self.assertEqual(code, 0)
        self.assertIn('אין כרטיס no-such-card', out)
        self.assertIn('סך הכול בתשלום', out)
        code, out = run('swap-plan', '--fixture', 'nordic/master/bed')
        self.assertIn('MB0', out)
        self.assertIn('MB1', out)
        self.assertEqual(run('where', 'no-such-thing-at-all')[0], 1)
        after = {f: os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(T.R(G.OUT)) for f in fs}
        self.assertEqual(before, after)

    def test_gaps_agree_with_the_run_list(self):
        """every default slot the run list calls missing is a gap here, is off every frame, or is exempt (a print, a hold, a retake)"""
        S = G.styles_on_disk()
        rl = {(x['style'], G.JOB_ROOM[x['room']], x['slot']) for x in T.load(G.RUN_LIST)['blockers']['missing_product']['per_room_slot'] if x['what'].startswith('default')}
        mine, other = set(), collections.defaultdict(set)
        for st, o in S.items():
            for rm, r in o['rooms'].items():
                mine |= {(st, rm, k) for k in r.get('no_product_no_frame') or []}
                for f in r['frames'].values():
                    for k, s in f['slots'].items():
                        if s['state'] == 'exempt' or any(x.get('job') or x['status'] == 'live' for x in s['options']):
                            other[(st, rm, k)].add(s['state'])
                        if s['options'] and 'product' in (s['options'][0].get('miss') or []):
                            mine.add((st, rm, k))
        self.assertEqual([k for k in rl if k not in mine and k not in other], [])

    def test_versions(self):
        self.assertEqual(G.base_product('a/vase-x-r9-h1.png'), 'vase-x')
        self.assertGreater(G.version('a/v-fix1-fb94c-m45b.png'), G.version('a/v-fix1-fb94c.png'))
        self.assertEqual(G.context('assets/renders/hall/nordic/v7/h0-v7-r2.png'), ('nordic', 'entry', 'H0'))
        self.assertEqual(G.kind_of('assets/renders/x/y/plate-a.png')[0], 'plate')


if __name__ == '__main__':
    unittest.main(verbosity=1)
