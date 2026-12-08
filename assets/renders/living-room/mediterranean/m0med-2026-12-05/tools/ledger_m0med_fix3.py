"""ledger_m0med_fix3.py: the FB41 ledger (assets/prompts/styles-hero-2026-12-03/jobs.json) for M0-MED fix3 (render-agent, 2026-12-08).
FB57: the owner raised M0-MED's cap from 5,710 to 6,060 (set A to Earthy Orange and an olive lumbar, plus the three cushion stills).
  python3.12 -I -B ledger_m0med_fix3.py init               the Mediterranean cap 6,060 and the FB57 run allowance (once)
  python3.12 -I -B ledger_m0med_fix3.py job '<json>'       append a paid job, state 'sending', before the send (refused over 6,060)
  python3.12 -I -B ledger_m0med_fix3.py upd <key> '<json>' merge fields into the job <key> (the pid right after the send)
  python3.12 -I -B ledger_m0med_fix3.py sum                the totals
The same file and totals as ledger_m0med.py (recompute, save are imported from it); nothing of another style's rows is changed."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger_m0med as LG  # noqa: E402

STYLE, CAP = "mediterranean", 6060


def main():
    d = json.load(open(LG.P))
    cmd = sys.argv[1]
    if cmd == "init":
        d["caps_by_style"][STYLE] = CAP
        if not any(r.get("style") == STYLE and "FB57" in r.get("who", "") for r in d["run_allowances"]):
            d["run_allowances"].append(dict(
                date="2026-12-08", style=STYLE, who="the coordinator (FB57: approval 3 given; set A changed, the cap raised to 6,060)",
                allowance="fix3: one nano-banana-2 2K in-room edit of set A (Earthy Orange and the olive lumbar) and the three cushion studio "
                          "stills (sets A, B, C), at most one retry per still; hard stop at 6,060 (1,360 over the 4,700 spent)"))
        d["estimate_tool"] = d.get("estimate_tool", "") + ("; (2026-12-08 fix3): nano-banana-2 2K i2i 400, nano-banana-2 1K t2i / i2i 350, "
                                                           "flux-2 1K t2i 250, remove-background 50")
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
