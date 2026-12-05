"""ledger_m0med.py: append / update the FB41 ledger (assets/prompts/styles-hero-2026-12-03/jobs.json) for the Mediterranean hero.
  python3.12 -I -B ledger_m0med.py init                 register the Mediterranean cap 5,710, estimate 4,260, brief and run allowance
  python3.12 -I -B ledger_m0med.py job '<json>'         append a paid job (state 'sending', before it is sent; tokens 0 until completed)
  python3.12 -I -B ledger_m0med.py upd <key> '<json>'   merge fields into the job <key> (pid right after the send; tokens when completed)
  python3.12 -I -B ledger_m0med.py sum                  print the totals
Totals are recomputed from the jobs for every style; nothing of another style's rows is changed."""
import json
import os
import sys

P = "/home/user/homedesign-app/assets/prompts/styles-hero-2026-12-03/jobs.json"
STYLE = "mediterranean"
CAP, EST = 5710, 4260


def recompute(d):
    tot = sum(x.get("tokens", 0) for x in d["jobs"])
    d["tokens_total"] = tot
    bys = {}
    for x in d["jobs"]:
        bys[x.get("style", "?")] = bys.get(x.get("style", "?"), 0) + x.get("tokens", 0)
    for k in d["by_style"]:
        d["by_style"][k] = bys.get(k, 0)
    for s in d["caps_by_style"]:
        st = {}
        for x in d["jobs"]:
            if x.get("style") == s and x.get("tokens", 0):
                st[x["stage"]] = st.get(x["stage"], 0) + x["tokens"]
        d["by_style_stage"][s] = st
        d["left_by_style_cap"][s] = d["caps_by_style"][s] - d["by_style"].get(s, 0)
    d["left_of_cap"] = d["cap"] - tot
    return d


def save(d):
    tmp = P + ".tmp"
    json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, P)


def main():
    d = json.load(open(P))
    cmd = sys.argv[1]
    if cmd == "init":
        d["caps_by_style"].setdefault(STYLE, CAP)
        d["estimate_by_style"].setdefault(STYLE, EST)
        d["briefs"].setdefault(STYLE, "briefs/scene-mediterranean-living-room-2026-12-05.md (ch. 12: estimate 4,260, cap 5,710)")
        if not any(r.get("style") == STYLE for r in d["run_allowances"]):
            d["run_allowances"].append(dict(
                date="2026-12-05", style=STYLE, who="the coordinator (FB41, FB53: the Mediterranean hero now; FB54 product decisions)",
                allowance="M0-MED clay, plate, hero, up to 3 group edits, the cushions sample slot (2 edits) and 3 studio stills, up to "
                          "approval 3; estimate 4,260, cap 5,710; every call priced first and logged with its pid right after the send"))
        d["estimate_tool"] = d.get("estimate_tool", "") + "; (2026-12-05): seedream-5-pro 2K i2i 650, nano-banana-2 2K i2i 400, flux-2 1K t2i 250"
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
    recompute(d)
    if cmd != "sum":
        save(d)
    print(json.dumps(dict(total=d["tokens_total"], mediterranean=d["by_style"].get(STYLE, 0),
                          left_mediterranean=d["left_by_style_cap"].get(STYLE), left_of_cap=d["left_of_cap"])))


if __name__ == "__main__":
    main()
