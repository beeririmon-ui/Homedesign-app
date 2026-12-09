"""ledger_m0med_fix4.py: the FB41 ledger for M0-MED fix4 (render-agent, 2026-12-09). FB58: the owner approved +700 for the cushion
stills of sets A and C; M0-MED's cap 6,760. The same commands as ledger_m0med_fix3.py (init, job, upd, sum); refused over 6,760."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger_m0med as LG  # noqa: E402

STYLE, CAP = "mediterranean", 6760


def main():
    d = json.load(open(LG.P))
    cmd = sys.argv[1]
    if cmd == "init":
        d["caps_by_style"][STYLE] = CAP
        if not any(r.get("style") == STYLE and "FB58" in r.get("who", "") for r in d["run_allowances"]):
            d["run_allowances"].append(dict(
                date="2026-12-09", style=STYLE, who="the coordinator (FB58: +700 for the cushion stills; the cap 6,760)",
                allowance="fix4: one still for set A and one for set C, one attempt each (no retry: a unit-gate failure stops and is "
                          "reported); hard stop at 6,760 (710 over the 6,050 spent)"))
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
