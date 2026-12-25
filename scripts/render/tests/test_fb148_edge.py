"""FB148: the jagged-edge and missing-contact gates fail a pasted cut and pass its repair (offline, synthetic)."""
import os
import sys
import unittest

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fb148_edge as ED  # noqa: E402


def basket(jagged):
    m = np.zeros((400, 400), np.uint8)
    cv2.ellipse(m, (200, 250), (90, 35), 0, 0, 180, 1, -1)
    m[110:251, 110:291] = 1
    if jagged:
        s = cv2.resize(m, (57, 57), interpolation=cv2.INTER_NEAREST)
        m = cv2.resize(s, (400, 400), interpolation=cv2.INTER_NEAREST)
        a = m.astype(np.float32)
    else:
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
    return np.dstack([np.full((400, 400, 3), 200, np.uint8), (a * 255).astype(np.uint8)])


class Edge(unittest.TestCase):
    def test_jag(self):
        self.assertFalse(ED.jag(basket(True))['ok'])
        self.assertTrue(ED.jag(basket(False))['ok'], ED.jag(basket(False)))
        self.assertTrue(ED.jag(ED.smooth_alpha(basket(True), 6))['soft'] >= ED.JAG_SOFT)

    def test_contact(self):
        L, S = basket(False), np.full((400, 400), 255, np.uint8)
        self.assertFalse(ED.contact(L, S)['ok'])
        self.assertTrue(ED.contact(L, ED.contact_shadow(L, S))['ok'])
        self.assertFalse(ED.gates('basket', L, S)['ok'])
        self.assertTrue(ED.gates('cushions', L, S)['ok'])


class Neighbours(unittest.TestCase):
    """QA 2026-12-25: faults between layers"""
    def test_cut_shadow(self):
        L = np.zeros((300, 300, 4), np.uint8)
        L[100:200, 100:150] = 255
        S = np.full((300, 300), 255, np.uint8)
        self.assertEqual(ED.hard_shadow(L, S)['cut'], 0)
        S[90:210, 150:220] = 180
        self.assertGreater(ED.hard_shadow(L, S)['cut'], 8)
        self.assertFalse(ED.gates('desk-organizer', L, S)['ok'])

    def test_baked_neighbour(self):
        sent = np.random.default_rng(0).integers(60, 200, (300, 300, 3)).astype(np.uint8)
        L = np.zeros((300, 300, 4), np.uint8)
        L[50:150, 50:150] = (20, 30, 220, 255)
        self.assertTrue(ED.baked(L, sent, (0, 0, 300, 300))['ok'])
        L[150:220, 50:150, :3] = sent[150:220, 50:150]
        L[150:220, 50:150, 3] = 255
        self.assertFalse(ED.baked(L, sent, (0, 0, 300, 300))['ok'])

    def test_residue(self):
        rest = np.full((300, 300, 3), 200, np.uint8)
        d = rest.copy()
        d[100:200, 100:200] = (40, 60, 120)
        o = rest.copy()
        o[100:200, 100:200] = (60, 160, 80)
        own = np.zeros((300, 300), bool)
        own[100:200, 100:200] = True
        self.assertTrue(ED.residue(o, d, rest, own)['ok'])
        o[160:200, 100:140] = d[160:200, 100:140]
        self.assertFalse(ED.residue(o, d, rest, own)['ok'])


if __name__ == '__main__':
    unittest.main()
