"""ledger.py: append / update the FB41 ledger (assets/prompts/styles-hero-2026-12-03/jobs.json).
  python3.12 -I -B ledger.py job '<json>'          append a paid job (state 'sending' before it is sent)
  python3.12 -I -B ledger.py upd <key> '<json>'    merge fields into the job <key>; tokens counted when state is 'completed'
  python3.12 -I -B ledger.py free '<json>'         append a free call"""
import json
import sys

P = "/home/user/homedesign-app/assets/prompts/styles-hero-2026-12-03/jobs.json"
d = json.load(open(P))
cmd = sys.argv[1]
if cmd == "job":
    j = json.loads(sys.argv[2])
    assert j["key"] not in [x.get("key") for x in d["jobs"]]
    j.setdefault("tokens", 0)
    d["jobs"].append(j)
elif cmd == "upd":
    j = next(x for x in d["jobs"] if x.get("key") == sys.argv[2])
    j.update(json.loads(sys.argv[3]))
elif cmd == "free":
    d["free_calls"].append(json.loads(sys.argv[2]))
# totals from the jobs
tot = sum(x.get("tokens", 0) for x in d["jobs"])
d["tokens_total"] = tot
bys = {}
for x in d["jobs"]:
    bys[x.get("style", "?")] = bys.get(x.get("style", "?"), 0) + x.get("tokens", 0)
for k in d["by_style"]:
    d["by_style"][k] = bys.get(k, 0)
st = {}
for x in d["jobs"]:
    if x.get("style") == "japandi" and x.get("tokens", 0):
        st[x["stage"]] = st.get(x["stage"], 0) + x["tokens"]
d["by_style_stage"]["japandi"] = st
d["left_of_cap"] = d["cap"] - tot
d["left_by_style_cap"]["japandi"] = d["caps_by_style"]["japandi"] - d["by_style"]["japandi"]
json.dump(d, open(P, "w"), indent=1, ensure_ascii=False)
print(dict(total=tot, japandi=d["by_style"]["japandi"], left_japandi=d["left_by_style_cap"]["japandi"]))
