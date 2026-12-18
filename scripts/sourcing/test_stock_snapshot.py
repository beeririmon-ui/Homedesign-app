#!/usr/bin/env python3
"""MOCK36: unit and dry-run tests of the stock refresh (scripts/sourcing/stock_snapshot.py).
No network (every socket is refused), no credentials, no repo writes (the budget state and the snapshot go to a
temporary directory).

Run:  python3.12 -I scripts/sourcing/test_stock_snapshot.py
"""
import io
import json
import os
import socket
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import budget  # noqa: E402
import stock_snapshot as ss  # noqa: E402

CATALOG = {
    "version": "test",
    "products": [
        {"id": "towel", "fulfillment_source": "dropship_cj", "sell_qty": 2,
         "supplier": {"name": "CJ Dropshipping", "url": "https://cjdropshipping.com/product/-p-111.html", "sku": "CJ-A"},
         "variants_full": [{"id": "towel:a", "supplier_sku": "CJ-A", "active": True, "in_room": True},
                           {"id": "towel:b", "supplier_sku": "CJ-B", "active": True},
                           {"id": "towel:gone", "supplier_sku": "CJ-C", "active": False}]},
        {"id": "curtain", "fulfillment_source": "dropship_cj",
         "supplier": {"name": "AliExpress", "url": "https://www.aliexpress.com/item/1005.html", "sku": "9"},
         "variants_full": [{"id": "curtain:x", "supplier_sku": "9", "active": True},
                           {"id": "curtain:set", "set_parts": [{"supplier_sku": "9", "qty": 1}, {"supplier_sku": "10", "qty": 2}], "active": True}]},
        {"id": "rug", "fulfillment_source": "dropship_cj", "supplier": {"name": "Zendrop", "url": "https://x/1", "sku": "Z"},
         "variants_full": [{"id": "rug:default", "supplier_sku": "Z", "active": True}]},
        {"id": "lamp", "fulfillment_source": "il_3pl", "supplier": {"name": "CJ Dropshipping", "url": "https://cjdropshipping.com/product/-p-222.html", "sku": "L"},
         "variants_full": [{"id": "lamp:default", "supplier_sku": "L", "active": True}]},
    ],
}


def args(**kw):
    return SimpleNamespace(dry_run=kw.get("dry_run", False), run_id="test", max_calls=50, max_points=500, by="test", no_cache=True)


class NoNetwork(unittest.TestCase):
    """every test: no socket opens, and the budget state lives in a temporary directory"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._dir, budget.DIR = budget.DIR, self.tmp.name
        self._socket = socket.socket

        def refuse(*a, **k):
            raise AssertionError("a network call in a test")
        socket.socket = refuse

    def tearDown(self):
        socket.socket = self._socket
        budget.DIR = self._dir
        self.tmp.cleanup()


class Targets(NoNetwork):
    def test_what_is_read(self):
        ts, skipped = ss.targets(CATALOG)
        self.assertEqual([t["variant_id"] for t in ts], ["towel:a", "towel:b", "curtain:x", "curtain:set"])
        self.assertEqual([t["in_room"] for t in ts], [True, False, False, False])
        self.assertEqual(ts[0]["product"], "111")
        self.assertEqual(ts[2]["product"], "1005")
        self.assertEqual(ts[3]["parts"], [{"sku": "9", "qty": 1}, {"sku": "10", "qty": 2}])
        why = {s["variant_id"]: s["why"] for s in skipped}
        self.assertIn("Zendrop", why["rug:default"])
        self.assertIn("il_3pl", why["lamp:default"])
        self.assertNotIn("towel:gone", why)

    def test_stock_in_pieces_and_sets(self):
        reads = {"9": 7, "10": 5}
        one = {"parts": [{"sku": "9", "qty": 1}], "sell_qty": 2}
        self.assertEqual(ss.stock_of(one, reads.get), 7)
        # a set of one "9" and two "10": the scarcest part allows 2 sets; × 1 piece per sale
        s = {"parts": [{"sku": "9", "qty": 1}, {"sku": "10", "qty": 2}], "sell_qty": 1}
        self.assertEqual(ss.stock_of(s, reads.get), 2)
        self.assertIsNone(ss.stock_of(s, {"9": 7}.get), "a part with no reading: no reading")


class Order(NoNetwork):
    def test_rooms_first_then_never_read_then_oldest(self):
        ts = [{"variant_id": v, "in_room": r} for v, r in (("a", False), ("b", False), ("c", True), ("d", False))]
        prev = {"rows": [{"variant_id": "a", "checked_at": "2026-12-17T10:00:00Z"}, {"variant_id": "b", "checked_at": "2026-12-16T10:00:00Z"}]}
        self.assertEqual([t["variant_id"] for t in ss.ordered(ts, prev)], ["c", "d", "b", "a"])


class Snapshot(NoNetwork):
    def readers(self, a, cj_calls, ae_calls, cj_answer=None):
        cj = ss.CJReader(a, stock_fn=lambda vid: (cj_calls.append(vid), cj_answer(vid) if cj_answer else {"ok": True, "total": {"v-a": 12, "v-b": 0}[vid]})[1],
                         sleep=lambda s: None)
        cj._vids["111"] = {"CJ-A": "v-a", "CJ-B": "v-b"}
        ae = ss.AEReader(a, product_fn=lambda item: (ae_calls.append(item), {"result": {"ae_item_sku_info_dtos": {"x": [
            {"sku_id": 9, "sku_available_stock": 30}, {"sku_id": 10, "sku_available_stock": 3}]}}})[1])
        return {"cj": cj, "aliexpress": ae}

    def test_rows(self):
        cj_calls, ae_calls = [], []
        snap = ss.snapshot(CATALOG, self.readers(args(), cj_calls, ae_calls))
        self.assertEqual(snap["schema"], ss.SCHEMA)
        got = {r["variant_id"]: (r["stock_qty"], r["source"]) for r in snap["rows"]}
        self.assertEqual(got, {"towel:a": (12, "cj"), "towel:b": (0, "cj"), "curtain:x": (30, "aliexpress"), "curtain:set": (1, "aliexpress")})
        self.assertEqual(ae_calls, ["1005"], "one product call for every SKU of the product")
        self.assertEqual(cj_calls, ["v-a", "v-b"])
        self.assertTrue(all(r["checked_at"].endswith("Z") for r in snap["rows"]))

    def test_errors_leave_the_variant_out(self):
        cj_calls, ae_calls = [], []
        rd = self.readers(args(), cj_calls, ae_calls, cj_answer=lambda vid: {"ok": False, "code": 1600200, "message": "Too Many Requests", "total": None})
        rd["cj"]._vids["111"] = {"CJ-A": "v-a"}  # CJ-B has no vid in the cache
        snap = ss.snapshot(CATALOG, rd, only="cj")
        self.assertEqual(snap["rows"], [])
        whys = " ".join(e["why"] for e in snap["errors"])
        self.assertIn("Too Many Requests", whys)
        self.assertIn("no vid for SKU CJ-B", whys)

    def test_budget_stop_keeps_what_was_read(self):
        def cj_answer(vid):
            if vid == "v-b":
                raise budget.BudgetExceeded("cap")
            return {"ok": True, "total": 4}
        snap = ss.snapshot(CATALOG, self.readers(args(), [], [], cj_answer=cj_answer))
        self.assertEqual([r["variant_id"] for r in snap["rows"]], ["towel:a"])
        self.assertEqual(snap["budget_stop"], "cap")


class DryRun(NoNetwork):
    def test_plan_and_dry_run_through_the_wrappers(self):
        with tempfile.TemporaryDirectory() as d:
            cat = os.path.join(d, "catalog.json")
            out = os.path.join(d, "snap.json")
            with open(cat, "w") as f:
                json.dump(CATALOG, f)
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(ss.main(["plan", "--catalog", cat]), 0)
            p = json.loads(buf.getvalue())
            self.assertEqual((p["variants"], p["cj_calls"], p["aliexpress_calls"]), (4, 2, 1))
            # the real wrappers (cj_source.read_stock, ds.spend), in their dry run: the budget is asked, nothing called,
            # nothing charged, nothing written
            real = ss.CJReader.vid_for
            ss.CJReader.vid_for = lambda self, pid, sku: {"CJ-A": "v-a", "CJ-B": "v-b"}.get(sku)
            try:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(ss.main(["read", "--dry-run", "--catalog", cat, "--out", out]), 0)
            finally:
                ss.CJReader.vid_for = real
            r = json.loads(buf.getvalue())
            self.assertTrue(r["dry_run"])
            self.assertEqual(r["read"], 0)
            self.assertFalse(os.path.exists(out))
            self.assertFalse(os.path.exists(budget.path()), "a dry run charges nothing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
