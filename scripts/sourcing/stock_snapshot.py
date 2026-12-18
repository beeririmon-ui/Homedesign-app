#!/usr/bin/env python3
"""MOCK36: the supplier stock refresh, outside every customer request (FB112, FR-J).

The site's verified add (site/api/src/lib/owner-cart.ts) reads a dropship variant's availability only from D1
`supplier_stock`, never from the supplier while a customer waits. This script fills that table's source: it reads the
stock of every sold dropship variant through the official wrappers, under their budgets and rate limits, and writes a
snapshot file. Loading the snapshot into D1 is a separate step (site/api/scripts/stock-load.ts), so a supplier outage
or a budget stop never reaches the site: the old readings simply age out (STOCK_FRESH_HOURS, 24 h) and the lines say
"הזמינות תאושר לפני התשלום".

What is read (from the built catalogs the D1 seed reads, site/.generated/catalog.full.json, catalog.story.full.json and
catalog.tour-rooms.full.json, merged by product id; nothing in data/products is opened; a variant D1 does not have is
dropped at the load):
  - CJ Dropshipping: per variant, GET /product/stock/queryByVid (scripts/sourcing/cj_source.py read_stock, budget
    endpoint "stock"). The variant's vid comes from the cached /product/query payload (data/sources/cj/<pid>.json) by
    its variantSku; a SKU with no cached vid is reported, never guessed.
  - AliExpress: per product, aliexpress.ds.product.get (scripts/ae/ds.py spend + client.call_ok, budget endpoint
    "product"); every SKU's sku_available_stock. No cache or registry write (stock is not sourcing).
  - Zendrop and others: no stock wrapper yet: skipped and listed.
  - an Israeli warehouse variant (il_3pl) keeps its own stock_qty in D1: skipped.
  - a set of distinct SKUs (set_parts / set_skus): the sets the parts allow, × the sale's pieces.
  A variant whose reading failed is left out of the snapshot (D1 keeps its last reading until it ages out).

Rate limits: CJ calls are spaced CJ_INTERVAL_S (1.1 s: CJ limits each account's calls per second; one a second is
the safe pace); AliExpress calls are spaced by scripts/ae/client.py itself (0.5 s) and retried once on flow control.
Budgets: the shared daily caps (scripts/sourcing/budget.py: CJ 50,000 points and 1,000 calls per endpoint a day) plus
this run's own --max-calls / --max-points (450 / 4,500: two runs a day stay under the budget's 1,000). A budget stop ends the
run with the rows read so far (exit code 3). The catalog has more CJ variants than one day's calls (`plan`), so the
reading is ordered (the rooms' options first, then never read, then the oldest) and each run goes on where the last
one stopped; a variant not read within 24 h is simply "to confirm" in the cart, never wrongly "in stock".

Usage (from the repo root):
  python3.12 scripts/sourcing/stock_snapshot.py plan                         # no call: what would be read, and its cost
  python3.12 scripts/sourcing/stock_snapshot.py read --dry-run               # the same through the wrappers' dry run
  python3.12 scripts/sourcing/stock_snapshot.py read [--only cj|aliexpress] [--max-calls 450] [--max-points 4500]
        [--out site/.generated/stock/stock-snapshot.json]
Then: cd site && npm run stock:load -- --env preview   (docs/suppliers/stock-refresh.md)
Exit codes: 0 done, 3 budget stop (a partial snapshot is still written). A supplier that is not configured (no key, no
token) or answers an error is listed under `errors`, and its variants are left out.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import budget  # noqa: E402

SCHEMA = "hd-stock-snapshot/1"
GEN = os.path.join(REPO, "site", ".generated")
# the seed's own union (site/api/scripts/seed.ts): the shop, the story's products, the tour's products the shop lacks
CATALOGS = [os.path.join(GEN, f) for f in ("catalog.full.json", "catalog.story.full.json", "catalog.tour-rooms.full.json")]
OUT = os.path.join(REPO, "site", ".generated", "stock", "stock-snapshot.json")
CJ_CACHE = os.path.join(REPO, "data", "sources", "cj")
CJ_INTERVAL_S = 1.1
SOURCES = {"CJ Dropshipping": "cj", "AliExpress": "aliexpress"}


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


# ----------------------------------------------------------------------------- what to read

def product_ref(source, url):
    """the supplier's product id from the card's URL (CJ: -p-<pid>.html; AliExpress: /item/<id>.html)"""
    pat = r"-p-(\d+)\.html" if source == "cj" else r"/item/(\d+)\.html"
    m = re.search(pat, url or "")
    return m.group(1) if m else None


def parts_of(v, product_sku):
    """the supplier SKUs a variant needs, with their quantities per sale: a set's parts, else its own SKU"""
    if v.get("set_parts"):
        return [{"sku": str(p["supplier_sku"]), "qty": int(p.get("qty") or 1)} for p in v["set_parts"] if p.get("supplier_sku")]
    if v.get("set_skus"):
        return [{"sku": str(s), "qty": 1} for s in v["set_skus"] if s]
    sku = v.get("supplier_sku") or product_sku
    return [{"sku": str(sku), "qty": 1}] if sku else []


def targets(catalog):
    """-> (targets, skipped): every active dropship variant of a sold product, with what to read for it"""
    out, skipped = [], []
    for p in catalog.get("products") or []:
        sup = p.get("supplier") or {}
        src = SOURCES.get(sup.get("name"))
        variants = p.get("variants_full") or [dict(v, supplier_sku=None, active=True) for v in p.get("variants") or []]
        for v in variants:
            vid = v.get("id")
            if not vid or v.get("active") is False or v.get("set_part"):
                continue
            if p.get("fulfillment_source") == "il_3pl":
                skipped.append({"variant_id": vid, "why": "il_3pl: its stock is the warehouse's, in D1"})
                continue
            if not src:
                skipped.append({"variant_id": vid, "why": "no stock wrapper for supplier %s" % (sup.get("name") or "?")})
                continue
            ref = product_ref(src, sup.get("url"))
            parts = parts_of(v, sup.get("sku"))
            if not ref or not parts:
                skipped.append({"variant_id": vid, "why": "no supplier product id or SKU in the catalog"})
                continue
            sell = int(v.get("sell_qty") or p.get("sell_qty") or 1)
            out.append({"variant_id": vid, "source": src, "product": ref, "parts": parts, "sell_qty": sell, "in_room": bool(v.get("in_room"))})
    return out, skipped


def ordered(ts, previous=None):
    """the order of the reading, so a capped run refreshes what matters and the next run goes on where it stopped: the
    options the rooms show first, then the variants never read, then the oldest reading (the previous snapshot)"""
    last = {r["variant_id"]: r.get("checked_at") or "" for r in (previous or {}).get("rows") or []}
    return sorted(ts, key=lambda t: (not t.get("in_room"), t["variant_id"] in last, last.get(t["variant_id"], "")))


def stock_of(t, read):
    """the variant's stock in pieces (what D1 `supplier_stock.stock_qty` holds: the cart divides by sell_qty), from the
    parts' readings (`read(sku)` -> int or None). A set: the sets its scarcest part allows, × the sale's pieces."""
    if len(t["parts"]) == 1 and t["parts"][0]["qty"] == 1:
        return read(t["parts"][0]["sku"])
    sets = None
    for part in t["parts"]:
        n = read(part["sku"])
        if n is None:
            return None
        k = n // part["qty"]
        sets = k if sets is None else min(sets, k)
    return None if sets is None else sets * t["sell_qty"]


# ----------------------------------------------------------------------------- the readers

class CJReader:
    """CJ: the variant's vid from the cached product payload by its variantSku, then cj_source.read_stock (budget)"""

    def __init__(self, a, stock_fn=None, sleep=time.sleep):
        self.a, self.sleep, self._last = a, sleep, 0.0
        self._stock = stock_fn
        self._vids, self._seen = {}, {}

    def vid_for(self, pid, sku):
        if pid not in self._vids:
            m = {}
            try:
                with open(os.path.join(CJ_CACHE, "%s.json" % re.sub(r"[^0-9]", "", pid))) as f:
                    d = json.load(f)
                for v in ((d.get("sections") or {}).get("product") or {}).get("payload", {}).get("variants") or []:
                    if v.get("variantSku") and v.get("vid"):
                        m[str(v["variantSku"])] = v["vid"]
            except (OSError, ValueError):
                pass
            self._vids[pid] = m
        return self._vids[pid].get(sku)

    def stock_fn(self):
        if self._stock is None:
            import cj_source  # the official wrapper (budget; scripts/cj.py holds the token)
            self._stock = lambda vid: cj_source.read_stock(self.a, vid)
        return self._stock

    def reader(self, t, errors):
        def read(sku):
            vid = self.vid_for(t["product"], sku)
            if not vid:
                errors.append({"variant_id": t["variant_id"], "why": "cj: no vid for SKU %s in data/sources/cj/%s.json (run cj_source.py product %s)" % (sku, t["product"], t["product"])})
                return None
            if vid in self._seen:
                return self._seen[vid]
            wait = CJ_INTERVAL_S - (time.monotonic() - self._last)
            if wait > 0 and not self.a.dry_run:
                self.sleep(wait)
            self._last = time.monotonic()
            r = self.stock_fn()(vid)
            n = r.get("total") if isinstance(r, dict) else None
            if isinstance(r, dict) and not r.get("dry_run") and not r.get("ok", True):
                errors.append({"variant_id": t["variant_id"], "why": "cj: %s %s" % (r.get("code"), (r.get("message") or "")[:120])})
                n = None
            self._seen[vid] = n
            return n
        return read


class AEReader:
    """AliExpress: one product.get per product (ds.spend + client.call_ok), every SKU's sku_available_stock"""

    def __init__(self, a, product_fn=None):
        self.a = a
        self._product = product_fn
        self._skus = {}

    def product_fn(self):
        if self._product is None:
            sys.path.insert(0, os.path.join(REPO, "scripts", "ae"))
            import ds  # the official wrapper (budget, signing, throttle and flow-control retry in client.py)

            def fetch(item_id):
                if self.a.dry_run:
                    return {"dry_run": True, "budget": ds.spend(self.a, "product")}
                ds.spend(self.a, "product")
                params = {"ship_to_country": "IL", "product_id": item_id, "target_currency": "USD", "target_language": "en"}
                return ds.client.call_ok(ds.M_PRODUCT, params)
            self._product = fetch
        return self._product

    def skus(self, item_id, errors, vid):
        if item_id not in self._skus:
            m = {}
            try:
                d = self.product_fn()(item_id)
                r = (d or {}).get("result") or {}
                skus = r.get("ae_item_sku_info_dtos") or []
                if isinstance(skus, dict):
                    skus = next(iter(skus.values()), [])
                for s in skus:
                    n = s.get("sku_available_stock", s.get("ipm_sku_stock"))
                    if s.get("sku_id") is not None and isinstance(n, (int, float)):
                        m[str(s["sku_id"])] = int(n)
            except budget.BudgetExceeded:
                raise
            except Exception as e:  # an API error is this product's, not the run's
                errors.append({"variant_id": vid, "why": "aliexpress %s: %s" % (item_id, str(e)[:160])})
            self._skus[item_id] = m
        return self._skus[item_id]

    def reader(self, t, errors):
        return lambda sku: self.skus(t["product"], errors, t["variant_id"]).get(sku)


# ----------------------------------------------------------------------------- the snapshot

def snapshot(catalog, readers, only=None, previous=None):
    """-> the snapshot dict. `readers`: {"cj": CJReader, "aliexpress": AEReader}. A budget stop keeps the rows read;
    `previous` (the last snapshot) orders the reading (ordered)."""
    ts, skipped = targets(catalog)
    ts = ordered(ts, previous)
    rows, errors, stopped = [], [], None
    for t in ts:
        if only and t["source"] != only:
            continue
        try:
            n = stock_of(t, readers[t["source"]].reader(t, errors))
        except budget.BudgetExceeded as e:
            stopped = str(e)
            break
        if n is None:
            continue
        rows.append({"variant_id": t["variant_id"], "stock_qty": max(0, int(n)), "source": t["source"], "checked_at": now()})
    return {"schema": SCHEMA, "taken_at": now(), "catalog_version": catalog.get("version"), "rows": rows,
            "skipped": skipped, "errors": errors, "budget_stop": stopped,
            "counts": {"targets": len(ts), "read": len(rows), "errors": len(errors), "skipped": len(skipped)}}


def plan(catalog, only=None):
    """no call: the variants, the supplier calls they need and their cost (CJ points, AliExpress calls)"""
    ts, skipped = targets(catalog)
    ts = [t for t in ts if not only or t["source"] == only]
    cj_skus = {(t["product"], p["sku"]) for t in ts if t["source"] == "cj" for p in t["parts"]}
    ae_items = {t["product"] for t in ts if t["source"] == "aliexpress"}
    cost = budget.SOURCES["cj"]["cost"]["stock"]
    return {"variants": len(ts), "cj_calls": len(cj_skus), "cj_points": len(cj_skus) * cost, "aliexpress_calls": len(ae_items),
            "skipped": len(skipped), "minutes_at_rate": round((len(cj_skus) * CJ_INTERVAL_S + len(ae_items) * 0.5) / 60, 1)}


def load_catalogs(paths):
    """the catalogs merged by product id (the first file that has a product wins)"""
    seen, products, versions = set(), [], []
    for path in paths:
        if not os.path.exists(path):
            continue
        with open(path) as f:
            c = json.load(f)
        versions.append(str(c.get("version")))
        for p in c.get("products") or []:
            if p.get("id") not in seen:
                seen.add(p.get("id"))
                products.append(p)
    if not versions:
        raise SystemExit("no catalog: build it first (cd site && npm run prepare:data)")
    return {"version": "+".join(versions), "products": products}


def write(snap, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the supplier stock snapshot (MOCK36)")
    ap.add_argument("cmd", choices=("plan", "read"))
    ap.add_argument("--catalog", action="append", help="a built catalog (repeatable; default: the seed's three)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--only", choices=("cj", "aliexpress"))
    ap.add_argument("--dry-run", action="store_true", help="through the wrappers' dry run: no network, no write")
    ap.add_argument("--max-calls", type=int, default=450, help="this run's cap on supplier calls (each source; the shared budget allows CJ 1,000 a day per endpoint: two runs a day)")
    ap.add_argument("--max-points", type=int, default=4500, help="this run's cap on CJ points")
    ap.add_argument("--run-id", default="stock-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M"))
    ap.add_argument("--by", default="stock-refresh")
    a = ap.parse_args(argv)
    a.no_cache = True
    cat = load_catalogs(a.catalog or CATALOGS)
    if a.cmd == "plan":
        print(json.dumps(plan(cat, a.only), indent=1))
        return 0
    previous = None
    try:
        with open(a.out) as f:
            previous = json.load(f)
    except (OSError, ValueError):
        pass
    snap = snapshot(cat, {"cj": CJReader(a), "aliexpress": AEReader(a)}, a.only, previous)
    if a.dry_run:
        print(json.dumps({"dry_run": True, **snap["counts"], "errors": snap["errors"][:20], "plan": plan(cat, a.only)}, ensure_ascii=False, indent=1))
        return 0
    write(snap, a.out)
    print(json.dumps({"wrote": os.path.relpath(a.out, REPO), **snap["counts"], "budget_stop": snap["budget_stop"]}, ensure_ascii=False, indent=1))
    return 3 if snap["budget_stop"] else 0


if __name__ == "__main__":
    sys.exit(main())
