"""ledger_m0med_fix5.py: the FB41 ledger for M0-MED fix5 (render-agent, 2026-12-09). FB60: the owner approved +350 for one more set A
cushion still (the quarter fold that passed for set C); M0-MED's cap 7,110. The same commands as ledger_m0med_fix4.py (init, job, upd,
sum); refused over 7,110."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger_m0med as LG  # noqa: E402

STYLE, CAP = "mediterranean", 7110


def main():
    d = json.load(open(LG.P))
    cmd = sys.argv[1]
    if cmd == "init":
        d["caps_by_style"][STYLE] = CAP
        if not any(r.get("style") == STYLE and "FB60" in r.get("who", "") for r in d["run_allowances"]):
            d["run_allowances"].append(dict(
                date="2026-12-09", style=STYLE, who="the coordinator (FB60: +350 for the set A cushion still; the cap 7,110)",
                allowance="fix5: one still for set A, one attempt, the set C method (covers folded into quarters, only items sold with an "
                          "insert stuffed; no SKU photo as input or reference); a unit-gate failure stops and is reported, no retry; "
                          "hard stop at 7,110 (360 over the 6,750 spent)"))
    elif cmd == "job":
        j = json.loads(sys.argv[2])
        assert j["key"] not in [x.get("key") for x in d["jobs"]], "duplicate key"
        j.setdefault("style", STYLE)
        j.setdefault("tokens", 0)
        spent = sum(x.get("tokens", 0) for x in d["jobs"] if x.get("style") == STYLE)
        open_ = sum(x.get("priced_tokens", 0) for x in d["jobs"] if x.get("style") == STYLE and x.get("state") == "sending")
        assert spent + open_ + j.get("priced_tokens", 0) <= CAP, f"over the cap: {spent} + {open_} + {j.get('priced_tokens')} > {CAP}"
        d["jobs"].append(j)
    elif cmd == "upd":
        j = next(x for x in d["jobs"] if x.get("key") == sys.argv[2])
        j.update(json.loads(sys.argv[3]))
    elif cmd != "sum":
        raise SystemExit(__doc__)
    LG.recompute(d)
    if cmd != "sum":
        LG.save(d)
    print(json.dumps(dict(total=d["tokens_total"], mediterranean=d["by_style"].get(STYLE, 0),
                          left_mediterranean=d["left_by_style_cap"].get(STYLE), left_of_cap=d["left_of_cap"])))


if __name__ == "__main__":
    main()
