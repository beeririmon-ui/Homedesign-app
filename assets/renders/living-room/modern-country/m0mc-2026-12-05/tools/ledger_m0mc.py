"""ledger_m0mc.py: the FB41 ledger (assets/prompts/styles-hero-2026-12-03/jobs.json) for M0-MC, the modern-country hero (render-agent, 2026-12-09).
  python3.12 -I -B ledger_m0mc.py init               the modern-country cap 6,110, estimate 4,260, the brief and the run allowance (once)
  python3.12 -I -B ledger_m0mc.py job '<json>'       append a paid job, state 'sending', before the send (refused over 6,110)
  python3.12 -I -B ledger_m0mc.py upd <key> '<json>' merge fields into the job <key> (the pid right after the send)
  python3.12 -I -B ledger_m0mc.py free '<json>'      append a free call (estimate, upload)
  python3.12 -I -B ledger_m0mc.py sum                the totals
The file is shared with other render agents: it is read fresh on every call and written through a temp file and os.replace
(ledger_m0med.save); nothing of another style's rows is changed. The totals are recomputed by ledger_m0med.recompute."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'mediterranean', 'm0med-2026-12-05', 'tools'))
import ledger_m0med as LG  # noqa: E402

STYLE, CAP, EST = "modern-country", 6110, 4260


def main():
    d = json.load(open(LG.P))
    cmd = sys.argv[1]
    if cmd == "init":
        d["caps_by_style"][STYLE] = CAP
        d["estimate_by_style"][STYLE] = EST
        d["briefs"][STYLE] = "briefs/scene-modern-country-living-room-2026-12-05.md (ch. 11: estimate 4,260, cap 6,110; ch. 13 addendum 2026-12-09)"
        if not any(r.get("style") == STYLE for r in d["run_allowances"]):
            d["run_allowances"].append(dict(
                date="2026-12-09", style=STYLE, who="the coordinator (FB41, FB53; the designer's addendum ch. 13 of 2026-12-09 after step 0)",
                allowance="M0-MC clay, plate, hero, up to 3 group edits, the cushions sample slot (sets B and C, B only with a non-losing blanket "
                          "price by step 4) and 3 cushion studio stills, up to approval 3; estimate 4,260, hard stop at 6,110; every call priced "
                          "first and logged as 'sending' before the send, its pid right after; no SKU photo as input or reference in any call"))
    elif cmd == "job":
        j = json.loads(sys.argv[2])
        assert j["key"] not in [x.get("key") for x in d["jobs"]], "duplicate key"
        j.setdefault("style", STYLE)
        j.setdefault("tokens", 0)
        j.setdefault("state", "sending")
        spent = sum(x.get("tokens", 0) for x in d["jobs"] if x.get("style") == STYLE)
        open_ = sum(x.get("priced_tokens", 0) for x in d["jobs"] if x.get("style") == STYLE and x.get("state") == "sending")
        assert spent + open_ + j.get("priced_tokens", 0) <= CAP, f"over the cap: {spent} + {open_} + {j.get('priced_tokens')} > {CAP}"
        d["jobs"].append(j)
    elif cmd == "upd":
        j = next(x for x in d["jobs"] if x.get("key") == sys.argv[2])
        j.update(json.loads(sys.argv[3]))
    elif cmd == "free":
        f = json.loads(sys.argv[2]); f.setdefault("style", STYLE); f.setdefault("tokens", 0)
        d["free_calls"].append(f)
    elif cmd != "sum":
        raise SystemExit(__doc__)
    LG.recompute(d)
    if cmd != "sum":
        LG.save(d)
    print(json.dumps(dict(total=d["tokens_total"], modern_country=d["by_style"].get(STYLE, 0),
                          left_modern_country=d["left_by_style_cap"].get(STYLE), left_of_cap=d["left_of_cap"])))


if __name__ == "__main__":
    main()
